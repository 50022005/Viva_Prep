import ast
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set

logger = logging.getLogger("vivaprep.ingest.parser")


@dataclass
class ParsedUnit:
    file_path: str
    name: str
    qualified_name: str
    kind: str  # function, method, class, module
    start_line: int
    end_line: int
    source: str
    docstring: Optional[str] = None
    calls: Set[str] = field(default_factory=set)
    imports: Set[str] = field(default_factory=set)
    has_branching: bool = False

    @property
    def signature(self) -> str:
        lines = self.source.strip().splitlines()
        return lines[0] if lines else f"{self.kind} {self.name}"


def _get_call_name(node: ast.Call) -> Optional[str]:
    """Extract string identifier from an ast.Call node."""
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    elif isinstance(func, ast.Attribute):
        # e.g., self.method or obj.method or math.sqrt
        val = func.value
        prefix = ""
        if isinstance(val, ast.Name):
            prefix = val.id + "."
        elif isinstance(val, ast.Attribute):
            sub = val.value
            if isinstance(sub, ast.Name):
                prefix = f"{sub.id}.{val.attr}."
        return f"{prefix}{func.attr}"
    return None


class CallAndBranchVisitor(ast.NodeVisitor):
    """Walk an AST subtree to collect called functions and check for control branching."""

    def __init__(self):
        self.calls: Set[str] = set()
        self.has_branching = False

    def visit_Call(self, node: ast.Call):
        name = _get_call_name(node)
        if name:
            self.calls.add(name)
        self.generic_visit(node)

    def visit_If(self, node: ast.If):
        self.has_branching = True
        self.generic_visit(node)

    def visit_While(self, node: ast.While):
        self.has_branching = True
        self.generic_visit(node)

    def visit_For(self, node: ast.For):
        self.has_branching = True
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor):
        self.has_branching = True
        self.generic_visit(node)

    def visit_Try(self, node: ast.Try):
        self.has_branching = True
        self.generic_visit(node)

    def visit_Match(self, node):
        self.has_branching = True
        self.generic_visit(node)


def parse_python_file(file_path: Path, repo_root: Path) -> List[ParsedUnit]:
    """
    Parses a single Python file into code units: module, classes, functions, and methods.
    """
    try:
        source_text = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        logger.warning(f"Failed to read file {file_path}: {e}")
        return []

    try:
        tree = ast.parse(source_text, filename=str(file_path))
    except SyntaxError as e:
        logger.warning(f"Syntax error in {file_path}: {e}")
        return []

    lines = source_text.splitlines()
    total_lines = len(lines) if lines else 1
    rel_path = file_path.relative_to(repo_root).as_posix()

    # Dotted module path e.g. "app/main.py" -> "app.main"
    module_parts = list(Path(rel_path).with_suffix("").parts)
    if module_parts and module_parts[-1] == "__init__":
        module_parts.pop()
    module_dotted = ".".join(module_parts) or Path(rel_path).stem

    units: List[ParsedUnit] = []

    # 1. Module-level unit
    module_doc = ast.get_docstring(tree)
    file_visitor = CallAndBranchVisitor()
    file_visitor.visit(tree)

    # Module imports
    module_imports: Set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for alias in node.names:
                module_imports.add(f"{mod}.{alias.name}" if mod else alias.name)

    units.append(
        ParsedUnit(
            file_path=rel_path,
            name=Path(rel_path).stem,
            qualified_name=module_dotted,
            kind="module",
            start_line=1,
            end_line=total_lines,
            source=source_text,
            docstring=module_doc,
            calls=file_visitor.calls,
            imports=module_imports,
            has_branching=file_visitor.has_branching,
        )
    )

    # 2. Extract classes, functions, and methods
    def extract_slice(start: int, end: int) -> str:
        # 1-indexed to 0-indexed
        return "\n".join(lines[start - 1 : end])

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            visitor = CallAndBranchVisitor()
            visitor.visit(node)
            start_l = node.lineno
            end_l = getattr(node, "end_lineno", node.lineno)
            units.append(
                ParsedUnit(
                    file_path=rel_path,
                    name=node.name,
                    qualified_name=f"{module_dotted}.{node.name}",
                    kind="function",
                    start_line=start_l,
                    end_line=end_l,
                    source=extract_slice(start_l, end_l),
                    docstring=ast.get_docstring(node),
                    calls=visitor.calls,
                    imports=module_imports,
                    has_branching=visitor.has_branching,
                )
            )

        elif isinstance(node, ast.ClassDef):
            c_visitor = CallAndBranchVisitor()
            c_visitor.visit(node)
            c_start = node.lineno
            c_end = getattr(node, "end_lineno", node.lineno)
            class_qual = f"{module_dotted}.{node.name}"

            units.append(
                ParsedUnit(
                    file_path=rel_path,
                    name=node.name,
                    qualified_name=class_qual,
                    kind="class",
                    start_line=c_start,
                    end_line=c_end,
                    source=extract_slice(c_start, c_end),
                    docstring=ast.get_docstring(node),
                    calls=c_visitor.calls,
                    imports=module_imports,
                    has_branching=c_visitor.has_branching,
                )
            )

            # Class methods
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    m_visitor = CallAndBranchVisitor()
                    m_visitor.visit(item)
                    m_start = item.lineno
                    m_end = getattr(item, "end_lineno", item.lineno)
                    units.append(
                        ParsedUnit(
                            file_path=rel_path,
                            name=item.name,
                            qualified_name=f"{class_qual}.{item.name}",
                            kind="method",
                            start_line=m_start,
                            end_line=m_end,
                            source=extract_slice(m_start, m_end),
                            docstring=ast.get_docstring(item),
                            calls=m_visitor.calls,
                            imports=module_imports,
                            has_branching=m_visitor.has_branching,
                        )
                    )

    return units
