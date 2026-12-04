import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Mutation:
    source: str
    kind: str
    description: str


def _offset(source: str, line: int, column: int) -> int:
    lines = source.splitlines(keepends=True)
    return sum(len(item) for item in lines[: line - 1]) + column


def _replace_span(source: str, node: ast.AST, replacement: str) -> str:
    start = _offset(source, node.lineno, node.col_offset)
    end = _offset(source, node.end_lineno, node.end_col_offset)
    return source[:start] + replacement + source[end:]


def mutate_function(source: str) -> Mutation | None:
    """Apply one conservative Python source mutation in memory, preserving the input string."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None

    # Flip one comparison operator. The edit targets only the operator token in its expression.
    inverse = {ast.Eq: "!=", ast.NotEq: "==", ast.Lt: ">=", ast.LtE: ">", ast.Gt: "<=", ast.GtE: "<"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for operator in node.ops:
                replacement = inverse.get(type(operator))
                if replacement:
                    segment = ast.get_source_segment(source, node)
                    if segment:
                        token_map = {"==": "!=", "!=": "==", "<": ">=", "<=": ">", ">": "<=", ">=": "<"}
                        token = next((item for item in ("==", "!=", "<=", ">=", "<", ">") if item in segment), None)
                        if token:
                            mutated = segment.replace(token, token_map[token], 1)
                            return Mutation(
                                source.replace(segment, mutated, 1),
                                "comparison_operator",
                                f"Changed comparison operator `{token}` to `{token_map[token]}`.",
                            )

    # Increase a numeric range bound by one.
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "range" and node.args:
            bound = node.args[-1]
            if isinstance(bound, ast.Constant) and isinstance(bound.value, int) and not isinstance(bound.value, bool):
                return Mutation(
                    _replace_span(source, bound, str(bound.value + 1)),
                    "range_bound",
                    f"Increased a range bound from {bound.value} to {bound.value + 1}.",
                )

    # Swap two positional arguments for a call.
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and len(node.args) >= 2:
            first, second = node.args[:2]
            start_a, end_a = (
                _offset(source, first.lineno, first.col_offset),
                _offset(source, first.end_lineno, first.end_col_offset),
            )
            start_b, end_b = (
                _offset(source, second.lineno, second.col_offset),
                _offset(source, second.end_lineno, second.end_col_offset),
            )
            text_a, text_b = source[start_a:end_a], source[start_b:end_b]
            mutated = source[:start_a] + text_b + source[end_a:start_b] + text_a + source[end_b:]
            return Mutation(mutated, "argument_order", "Swapped the first two positional arguments in a call.")

    # Remove a guard that immediately raises; only the in-memory snippet is changed.
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and any(isinstance(child, ast.Raise) for child in ast.walk(node)):
            lines = source.splitlines(keepends=True)
            mutated = "".join(lines[: node.lineno - 1] + lines[node.end_lineno :])
            return Mutation(mutated, "input_guard", "Removed a conditional guard that raised an exception.")
    return None
