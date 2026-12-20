"""
Tests for Phase 2 ANTLR4 PolicyDSL grammar, AST builder (Visitor),
evaluator, graceful syntax error handling, and schemas.py integration.
"""

import pytest

from adts import CandidateProfile
from dsl import (
    BinaryOpNode,
    ComparisonNode,
    NotNode,
    SkillsContainsNode,
    evaluate_policy,
    format_ast,
    parse_policy,
    validate_policy,
)
from schemas import evaluate_dsl_policy, validate_dsl_syntax


def _student(**overrides) -> dict:
    data = {
        "cgpa": 3.4,
        "semester": 6,
        "experience_months": 6,
        "skills": ["Python", "FastAPI", "Docker"],
    }
    data.update(overrides)
    return data


def test_empty_policy_is_valid_and_passes():
    ast, errs = parse_policy("   ")
    assert ast is None and errs == []
    assert validate_policy("") == (True, [])
    assert evaluate_policy("", _student()) == (True, [])


def test_ast_structure_and_operator_precedence():
    # AND must bind tighter than OR:
    #   A OR B AND C  ==>  (A OR (B AND C))
    policy = "CGPA >= 3.8 OR SEMESTER >= 6 AND EXPERIENCE >= 12"
    ast, errs = parse_policy(policy)
    assert errs == []
    assert isinstance(ast, BinaryOpNode) and ast.operator == "OR"
    assert isinstance(ast.left, ComparisonNode) and ast.left.attribute == "CGPA"
    assert isinstance(ast.right, BinaryOpNode) and ast.right.operator == "AND"
    assert format_ast(ast) == "(CGPA >= 3.8 OR (SEMESTER >= 6 AND EXPERIENCE >= 12))"


def test_precedence_changes_evaluation_result():
    # Student has CGPA=3.9 (True), SEMESTER=3 (False), EXPERIENCE=0 (False)
    # Correct precedence: T OR (F AND F) = True
    # Broken left-to-right regex would do: (T OR F) AND F = False
    stu = _student(cgpa=3.9, semester=3, experience_months=0)
    ok, reasons = evaluate_policy("CGPA >= 3.5 OR SEMESTER >= 6 AND EXPERIENCE >= 12", stu)
    assert ok is True
    assert reasons == []


def test_nested_parentheses_and_not():
    policy = "(CGPA >= 3.5 AND SEMESTER >= 6) OR (NOT EXPERIENCE < 6 AND SKILLS CONTAINS (\"Python\", \"Docker\"))"
    ast, errs = parse_policy(policy)
    assert errs == []
    assert isinstance(ast, BinaryOpNode) and ast.operator == "OR"
    assert isinstance(ast.right.left, NotNode)

    ok, _ = evaluate_policy(policy, _student(cgpa=3.1, semester=5, experience_months=6))
    assert ok is True

    ok2, reasons2 = evaluate_policy(policy, _student(cgpa=3.1, semester=5, experience_months=2))
    assert ok2 is False
    assert len(reasons2) > 0


def test_case_insensitive_keywords_and_quoted_and_or():
    # Quoted skill containing "AND" must NOT be split like naive regex does
    policy = 'cgpa >= 3.0 and skills contains ("Data AND AI", "Python")'
    ast, errs = parse_policy(policy)
    assert errs == []
    assert isinstance(ast.right, SkillsContainsNode)
    assert ast.right.skills == ("Data AND AI", "Python")

    ok, _ = evaluate_policy(policy, _student(skills=["Data AND AI", "Python"]))
    assert ok is True


def test_comparison_operators_neq_and_eq():
    assert evaluate_policy("SEMESTER == 6 AND EXPERIENCE != 0", _student())[0] is True
    assert evaluate_policy("SEMESTER != 6", _student())[0] is False


def test_evaluate_accepts_candidate_profile_adt():
    profile = CandidateProfile(
        student_id="stu_42",
        name="Ali Jafari",
        email="ali@seecs.edu.pk",
        phone_number="+923001234567",
        institute="NUST SEECS",
        education="BSSE",
        cgpa=3.6,
        semester=7,
        experience_months=4,
        skills=["Python", "Docker"],
    )
    ok, reasons = evaluate_policy('CGPA >= 3.5 AND SKILLS CONTAINS ("Python")', profile)
    assert ok is True and reasons == []


@pytest.mark.parametrize("bad_policy", [
    "CGPA >= 3.5 AND",
    "(CGPA >= 3.5 AND SEMESTER >= 6",
    "CGPA = 3.5",
    "SALARY >= 50000",
    "CGPA >= 3.5 GARBAGE",
    'SKILLS CONTAINS ()',
    'SKILLS CONTAINS ("Python"',
    "CGPA >= 3.0 OR AND SEMESTER >= 5",
])
def test_syntax_errors_recover_gracefully(bad_policy):
    ast, errs = parse_policy(bad_policy)
    assert ast is None
    assert len(errs) >= 1
    assert "Line " in errs[0]

    ok, v_errs = validate_policy(bad_policy)
    assert ok is False and len(v_errs) >= 1

    passed, e_errs = evaluate_policy(bad_policy, _student())
    assert passed is False and len(e_errs) >= 1


def test_schemas_integration_delegates_to_antlr():
    # Confirms Ahmad's schemas.py entry points work with the new ANTLR engine
    ok, errs = validate_dsl_syntax('(CGPA >= 3.0 OR EXPERIENCE >= 6) AND SKILLS CONTAINS ("Python")')
    assert ok is True and errs == []

    passed, reasons = evaluate_dsl_policy('CGPA >= 3.0 OR SEMESTER >= 8 AND EXPERIENCE >= 12', _student(cgpa=3.4, semester=5, experience_months=0))
    assert passed is True and reasons == []

    bad_ok, bad_errs = validate_dsl_syntax("CGPA >= 3.0 EXTRA")
    assert bad_ok is False and len(bad_errs) >= 1
