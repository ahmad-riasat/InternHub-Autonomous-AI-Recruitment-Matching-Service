# Bug Fix Sprint Log — InternHub Phase 1

This log documents **three non-trivial baseline bugs** discovered in the original InternHub codebase and Phase 1 routing logic, including reproduction steps, localization using runtime assertions, root-cause analysis, minimal fixes, and regression test verification (`tests/test_bugfixes.py`).

---

## Bug #1: CGPA Upper-Bound Validation Bypass via Premature Rounding

- **Origin:** Original `schemas.py` → `ExtractedResumeSchema.v_cgpa`
- **Severity:** High (allows invalid GPAs like `4.001` or `4.004` to be persisted as valid `4.00`)

### Reproduction
Using `baseline_bugs.buggy_validate_cgpa(4.001)`:
```python
result = buggy_validate_cgpa(4.001)
assert 0.0 <= 4.001 <= 4.0, f"Out-of-range CGPA accepted: input=4.001 -> returned={result}"
# AssertionError: Out-of-range CGPA accepted: input=4.001 -> returned=4.0
```
Additionally, passing `True` (a `bool`, which subclasses `int` in Python) bypassed numeric type checks.

### Localization
Runtime assertion placed immediately after formatting `raw = f"{float(value):.2f}"` showed:
- `value = 4.001` (invalid!)
- `raw = "4.00"` (masked!)
- `re.match(_BASELINE_CGPA_RX, "4.00")` returned a match!

### Root Cause
Numeric formatting/rounding happened **before** checking the domain range `[0.0, 4.0]`, and neither `bool` nor `NaN`/`Inf` was rejected.

### Fix (`src/internhub/contracts.py` → `validate_cgpa`)
1. Reject booleans, non-numeric types, `NaN`, and `±Inf` via `_is_finite_number(value)`.
2. Enforce `require(0.0 <= numeric <= 4.0, ...)` **before** calling `round(numeric, 2)`.
3. Verify `ensure(0.0 <= result <= 4.0, ...)` as a postcondition.

### Verification
`BugFixSprintTests.test_bug1_cgpa_rounding_bypass_reproduced_and_fixed` confirms `buggy_validate_cgpa(4.001) == 4.0` while `validate_cgpa(4.001)` raises `ContractViolation`.

---

## Bug #2: Negative Match Score & Duplicate Skill Score Inflation

- **Origin:** Original `recruitment_agent.py` line 122 (`node_self_reflect`)
- **Severity:** High (breaks the `[0, 100]` score invariant and skews candidate ranking)

### Reproduction
Using `baseline_bugs.buggy_compute_match_score`:
```python
# Defect 2a: Negative cosine similarity produces negative percentage
s_neg = buggy_compute_match_score(["Java"], ["Python"], vector_score=-0.8)
assert 0 <= s_neg <= 100, f"Score out of bounds: {s_neg}"
# AssertionError: Score out of bounds: -44

# Defect 2b: Duplicate required skill distorts coverage ratio
s_dup = buggy_compute_match_score(["Python"], ["Python", "python", "Docker"], vector_score=0.5)
# Returns 58% (2/3 match) instead of 50% (1/2 unique skills match)
```

### Localization
Adding runtime assertions on `score` and `len(set(s.lower() for s in required_skills))` pinpointed two missing invariants on line 122:
1. `min(100, ...)` clamped only the upper bound, leaving negative values unclamped.
2. `matched` counted duplicate case-variants from `required_skills` separately.

### Root Cause
Missing lower-bound clamp, missing input validation on `vector_score`, and missing case-insensitive deduplication of `required_skills`.

### Fix (`src/internhub/contracts.py` → `StudentProfile.compute_match_score` & `skill_coverage`)
1. Validate `vector_score` is finite and within `[-1.0, 1.0]`, then clamp to `[0.0, 1.0]` for percentage mapping.
2. Pass `required_skills` through `validate_skill_list(..., min_count=0)` to deduplicate case-insensitively before calculating coverage.
3. Clamp final integer score with `max(0, min(100, int(raw_score)))` and enforce `ensure(0 <= score <= 100, ...)`.

### Verification
`BugFixSprintTests.test_bug2_match_score_negative_and_duplicate_inflation_reproduced_and_fixed` verifies both defects are reproduced in baseline and eliminated in `StudentProfile.compute_match_score`.

---

## Bug #3: Unbounded Infinite Recursion on Cyclic Skill Prerequisite Graphs

- **Origin:** Initial recursive DFS prototype (`baseline_bugs.buggy_find_skill_path_no_cycle_guard`)
- **Severity:** Critical (crashes the matching pipeline with `RecursionError` on mutual skill prerequisites such as `docker <-> kubernetes`)

### Reproduction
```python
cyclic = {"docker": ("kubernetes",), "kubernetes": ("docker",)}
buggy_find_skill_path_no_cycle_guard(cyclic, "docker", "rust")
# RecursionError: maximum recursion depth exceeded
```

### Localization
Runtime assertion `assert current not in active_path` tripped immediately on the second visit to `"docker"` (`docker -> kubernetes -> docker`), proving the lack of a cycle guard.

### Root Cause
The recursive search carried neither a `visited` set nor a strictly decreasing depth bound, violating termination requirements on directed cycles.

### Fix (`src/internhub/routing.py` → `_dfs_shortest_skill_path` & `find_career_pathway`)
1. Track visited nodes with an immutable `frozenset` and skip any neighbor already in `visited`.
2. Pass `remaining_depth - 1` on each recursive call with base case `remaining_depth == 0`.
3. Enforce runtime assertions `assert remaining_depth >= 0` and `assert current in visited`.

### Verification
`BugFixSprintTests.test_bug3_recursive_cycle_infinite_recursion_reproduced_and_fixed` reproduces `RecursionError` on the baseline function and confirms `find_career_pathway` terminates cleanly returning `()`.
