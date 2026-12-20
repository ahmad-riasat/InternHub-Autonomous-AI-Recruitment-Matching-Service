# Phase 2: Data Abstraction & ANTLR DSL Parsing (`ali-branch`)

This branch implements **Phase 2** of the Software Construction semester project for **InternHub** in Python so it integrates directly with the Phase 1 FastAPI + LangGraph service.

---

## 1. What Was Added

| Path | Purpose |
| :--- | :--- |
| `adts/domain_adts.py` | Core ADTs (`CandidateProfile`, `InternshipSpec`, `MatchRecord`, `RecruitmentPool`) with AF, RI, rep-exposure protection, and `_check_rep()`. |
| `dsl/PolicyDSL.g4` | ANTLR4 grammar for internship eligibility policies (`CGPA`, `SEMESTER`, `EXPERIENCE`, `SKILLS CONTAINS`, `NOT`, `AND`, `OR`, nested `(...)`). |
| `dsl/generated/` | Generated ANTLR4 Python3 lexer, parser, and visitor (`antlr4 4.9.3`, Java 8 compatible). |
| `dsl/ast_nodes.py` | Immutable dataclass AST nodes (`ComparisonNode`, `SkillsContainsNode`, `NotNode`, `BinaryOpNode`), `format_ast()`, and `evaluate_ast()`. |
| `dsl/parser.py` | Custom `PolicyErrorListener`, `PolicyASTBuilder` (Visitor), and `parse_policy` / `validate_policy` / `evaluate_policy` API. |
| `schemas.py` | Updated `validate_dsl_syntax()` and `evaluate_dsl_policy()` to call the ANTLR4 engine while keeping exact signatures so `recruitment_agent.py` keeps working. |
| `tests/test_adts.py` | Blackbox and whitebox tests covering boundaries, invalid inputs, rep exposure attacks, and `_check_rep()`. |
| `tests/test_dsl.py` | Tests for ANTLR parsing, precedence, nested parens, quoted `"AND"`/`"OR"`, AST evaluation, and graceful syntax error recovery. |

---

## 2. ADT Design Summary (AF, RI & Rep Exposure)

| ADT | Mutability | Key Representation Invariants (RI) | Rep Exposure Defense |
| :--- | :--- | :--- | :--- |
| `CandidateProfile` | Immutable | Non-empty text fields, valid email, `0.00 <= cgpa <= 4.00`, `1 <= semester <= 10`, `0 <= experience_months <= 120`, non-empty `skills` tuple | Private `_` fields, `tuple` copies in `__init__`, frozen `__setattr__`/`__delattr__`, fresh dict in `to_dict()` |
| `InternshipSpec` | Immutable | Valid mode (`Onsite`/`Remote`/`Hybrid`), status (`OPEN`/`CLOSED`), `stipend >= 0`, non-empty `required_skills` tuple | Same as above; `with_status()` returns a new object |
| `MatchRecord` | Immutable | Non-empty IDs/reason, `0 <= match_score <= 100`, skill tuples | Frozen private fields + `tuple` copies |
| `RecruitmentPool` | Mutable | Dict keys match object IDs; every match references an existing candidate and internship (no dangling refs) | Private dicts never returned; elements are immutable ADTs; getters return fresh `list` / `deepcopy(dict)` |

Every ADT calls `assert self._check_rep()` at the end of `__init__` and at the entry/exit of its public methods.
- Note: invalid *caller inputs* raise `ValueError` (preconditions). `assert self._check_rep()` detects internal *invariant corruption*.

---

## 3. Why ANTLR4 Replaced Phase 1's Regex DSL

Phase 1's `re.split` + `_DSL_RE` parser had four structural flaws:
1. **No operator precedence** — `A OR B AND C` ran left-to-right instead of `A OR (B AND C)`.
2. **Broken nested parentheses** — splitting inside `(A AND B) OR C` broke the expression.
3. **Unsafe string splitting** — skills like `"Data AND AI"` were split in the middle.
4. **Weak error reporting** — no line/column info or structured recovery.

Our ANTLR4 grammar (`dsl/PolicyDSL.g4`) fixes all four using:
- Layered context-free rules for precedence: `orExpr` → `andExpr` → `notExpr` → `atom`.
- Proper `STRING` lexer rule so quoted spaces/`AND`/`OR` stay one token.
- `EOF` at the end of `policy` so trailing garbage is rejected.
- Custom `PolicyErrorListener` attached to both lexer and parser to return `Line X:Y - message` without crashing.
- **Visitor pattern** (`PolicyASTBuilder`) to convert the Parse Tree (CST) into a clean immutable AST (ready for safe multi-threaded evaluation in Phase 3).

---

## 4. Useful Commands

```powershell
# Install dependencies (including ANTLR runtime matching Java 8)
pip install -r requirement.txt
pip install antlr4-tools pytest

# Regenerate ANTLR4 parser files after editing PolicyDSL.g4
antlr4 -v 4.9.3 -Dlanguage=Python3 -visitor -no-listener -o dsl/generated dsl/PolicyDSL.g4

# Run Phase 2 test suite (assertions enabled by default)
python -m pytest -v
```
