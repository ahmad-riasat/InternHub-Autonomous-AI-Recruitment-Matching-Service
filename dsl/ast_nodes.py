"""
Immutable Abstract Syntax Tree (AST) nodes and evaluator for InternHub PolicyDSL.

Why AST instead of evaluating the ANTLR Parse Tree directly?
- The Parse Tree keeps syntax noise (parentheses, commas, EOF tokens).
- The AST keeps only meaning, is immutable (frozen dataclasses), and can be
  safely shared across concurrent worker threads in Phase 3.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple, Union

ASTNode = Union["ComparisonNode", "SkillsContainsNode", "NotNode", "BinaryOpNode"]

_ATTR_KEY_MAP = {
    "CGPA": "cgpa",
    "SEMESTER": "semester",
    "EXPERIENCE": "experience_months",
}


@dataclass(frozen=True)
class ComparisonNode:
    attribute: str  # "CGPA" | "SEMESTER" | "EXPERIENCE"
    operator: str   # ">=" | "<=" | "==" | "!=" | ">" | "<"
    value: float


@dataclass(frozen=True)
class SkillsContainsNode:
    skills: Tuple[str, ...]


@dataclass(frozen=True)
class NotNode:
    operand: ASTNode


@dataclass(frozen=True)
class BinaryOpNode:
    operator: str   # "AND" | "OR"
    left: ASTNode
    right: ASTNode


def format_ast(node: ASTNode) -> str:
    """Returns a readable parenthesized string showing exact AST grouping/precedence."""
    if isinstance(node, ComparisonNode):
        val = int(node.value) if node.value.is_integer() else node.value
        return f"{node.attribute} {node.operator} {val}"
    if isinstance(node, SkillsContainsNode):
        quoted = ", ".join(f'"{s}"' for s in node.skills)
        return f"SKILLS CONTAINS ({quoted})"
    if isinstance(node, NotNode):
        return f"(NOT {format_ast(node.operand)})"
    if isinstance(node, BinaryOpNode):
        return f"({format_ast(node.left)} {node.operator} {format_ast(node.right)})"
    raise TypeError(f"Unknown AST node type: {type(node).__name__}")


def _compare(actual: float, op: str, target: float) -> bool:
    if op == ">=":
        return actual >= target
    if op == "<=":
        return actual <= target
    if op == "==":
        return abs(actual - target) < 1e-6
    if op == "!=":
        return abs(actual - target) >= 1e-6
    if op == ">":
        return actual > target
    if op == "<":
        return actual < target
    raise ValueError(f"Unsupported comparison operator: {op}")


def evaluate_ast(node: ASTNode, student: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Evaluates a parsed PolicyDSL AST against a student profile dict
    (or any object providing `.to_dict()`).

    Returns:
        (passed: bool, reasons: list[str])
    """
    data = student.to_dict() if hasattr(student, "to_dict") else student

    if isinstance(node, ComparisonNode):
        key = _ATTR_KEY_MAP[node.attribute]
        actual = float(data.get(key, 0) or 0)
        passed = _compare(actual, node.operator, node.value)
        if not passed:
            return False, [f"Failed {node.attribute} {node.operator} {node.value:g} (has {actual:g})"]
        return True, []

    if isinstance(node, SkillsContainsNode):
        have = {str(s).strip().lower() for s in data.get("skills", [])}
        missing = [s for s in node.skills if s.strip().lower() not in have]
        if missing:
            return False, [f"Missing DSL skills: {', '.join(missing)}"]
        return True, []

    if isinstance(node, NotNode):
        inner_ok, _ = evaluate_ast(node.operand, data)
        if inner_ok:
            return False, [f"Failed NOT ({format_ast(node.operand)})"]
        return True, []

    if isinstance(node, BinaryOpNode):
        left_ok, left_reasons = evaluate_ast(node.left, data)
        right_ok, right_reasons = evaluate_ast(node.right, data)
        if node.operator == "AND":
            if left_ok and right_ok:
                return True, []
            return False, left_reasons + right_reasons
        if node.operator == "OR":
            if left_ok or right_ok:
                return True, []
            return False, left_reasons + right_reasons
        raise ValueError(f"Unsupported binary operator: {node.operator}")

    raise TypeError(f"Unknown AST node type: {type(node).__name__}")
