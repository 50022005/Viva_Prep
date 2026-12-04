"""Deterministic checks for report claims against a pinned source tree."""

import ast
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    status: str
    evidence: list[str]
    kind: str


def _symbols(root: Path) -> set[str]:
    result: set[str] = set()
    for current, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {".git", ".venv", "venv", "node_modules", "__pycache__"}]
        for name in names:
            if not name.endswith(".py"):
                continue
            path = Path(current) / name
            try:
                tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            except (SyntaxError, OSError):
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    result.add(node.name)
    return result


def _files(root: Path) -> set[str]:
    return {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and not set(p.relative_to(root).parts).intersection({".git", ".venv", "venv", "node_modules"})
    }


def _dependencies(root: Path) -> set[str]:
    deps: set[str] = set()
    for name in ("requirements.txt", "pyproject.toml", "Pipfile", "package.json"):
        path = root / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        deps.update(re.findall(r"(?im)^\s*([A-Za-z0-9_.-]+)(?:\s*[=<>~!\[]|\s*:)", text))
        if name == "package.json":
            try:
                import json

                data = json.loads(text)
                deps.update(data.get("dependencies", {}))
                deps.update(data.get("devDependencies", {}))
            except (ValueError, AttributeError):
                pass
    return {d.lower().replace("_", "-") for d in deps}


def verify_claims(root: Path, claims: Iterable[dict[str, str]]) -> list[dict[str, object]]:
    """Check typed claims; unsupported absence is unverifiable unless the check is decisive."""
    files, symbols, dependencies = _files(root), _symbols(root), _dependencies(root)
    output: list[dict[str, object]] = []
    for raw in claims:
        claim = str(raw.get("claim", "")).strip()
        kind = str(raw.get("kind", "")).lower()
        value = str(raw.get("value", "")).strip()
        if not claim or not value:
            output.append(asdict(ClaimResult(claim, "unverifiable", [], kind)))
            continue
        if kind == "file":
            found = value in files
            evidence = [value] if found else []
        elif kind == "symbol":
            found = value.rsplit(".", 1)[-1] in symbols
            evidence = [f"symbol:{value}"] if found else []
        elif kind == "dependency":
            found = value.lower().replace("_", "-") in dependencies
            evidence = ["dependency manifest"] if found else []
        elif kind == "endpoint":
            route = value.strip()
            found = False
            evidence = []
            for path in root.rglob("*.py"):
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if route in text and re.search(r"@(app|router)\.(get|post|put|patch|delete)\s*\(", text):
                    found = True
                    evidence.append(path.relative_to(root).as_posix())
        else:
            output.append(asdict(ClaimResult(claim, "unverifiable", [], kind)))
            continue
        output.append(asdict(ClaimResult(claim, "supported" if found else "contradicted", evidence, kind)))
    return output
