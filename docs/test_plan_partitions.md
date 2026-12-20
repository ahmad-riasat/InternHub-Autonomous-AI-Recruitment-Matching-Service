# Test-First Plan: Equivalence Partitioning, BVA & Whitebox Matrix

Tests were designed **prior to finalizing business logic** using blackbox equivalence partitioning (EP), boundary value analysis (BVA), and whitebox structural branch coverage.

---

## 1. Blackbox Equivalence Partitions & Boundary Values (`tests/test_contracts_blackbox.py`)

| Target API | Valid Partitions | Invalid Partitions | Key Boundary Values Tested |
| :--- | :--- | :--- | :--- |
| `validate_cgpa(v)` | Finite real in `[0.0, 4.0]` | `< 0.0`, `> 4.0`, `NaN`/`±Inf`, `bool`, `str`, `None` | `-0.01`, `0.0`, `0.01`, `3.456`, `3.99`, `4.0`, `4.001`, `4.01` |
| `validate_semester(v)` | Strict `int` in `[1, 10]` | `<= 0`, `>= 11`, `float`, `bool`, `str` | `0`, `1`, `2`, `5`, `9`, `10`, `11`, `6.0`, `True` |
| `validate_experience_months(v)` | Strict `int` in `[0, 120]` | `< 0`, `> 120`, `float`, `bool`, `str` | `-1`, `0`, `1`, `24`, `119`, `120`, `121` |
| `validate_email(v)` | Trimmed string matching email regex | Empty/whitespace, missing `@`, short TLD | `"  student@uni.edu.pk  "`, `"a@b"`, `"@domain.com"` |
| `validate_phone(v)` | Valid punctuation, `8..15` digits | `< 8` digits, `> 15` digits, alpha chars, empty | 7, 8, 12, 15, 16 digits |
| `validate_duration(v)` | `<1-99> <Week/Month/Year>(s)` | Leading zero `0`, invalid unit | `"0 Months"`, `"3 Months"`, `"8 weeks"`, `"3 Decades"` |
| `validate_mode(v)` | `Onsite`, `Remote`, `Hybrid` (any case) | Any other string | `"remote"`, `"HYBRID"`, `"Virtual"` |
| `validate_skill_list(xs)` | Non-string iterable of valid tokens | Bare `str`/`bytes`, empty list when `min_count>=1`, invalid token | `[]`, `["Python", "python"]`, `"Python"` |
| `StudentProfile.meets_thresholds` | Meets all 3 thresholds | Fails CGPA / semester / experience individually | Exact cutoff `(3.2, 6, 3)` vs `(3.19, 6, 3)`, `(3.2, 5, 3)`, `(3.2, 6, 2)` |
| `StudentProfile.compute_match_score` | `vector_score in [-1.0, 1.0]` | `< -1.0`, `> 1.0`, `NaN` | `-1.01`, `-1.0`, `0.5`, `1.0`, `1.01` |

---

## 2. Immutability & Defensive Copy Audit (`tests/test_immutability.py`)

| DTO | Attack Vector Tested | Expected Outcome |
| :--- | :--- | :--- |
| `TelemetryRecord` | Mutate caller `dict`, nested `list`, nested `dict`, `tags`; mutate via `get_metrics()`; reassign field | Internal state unchanged; `TypeError` on proxy write; `FrozenInstanceError` on field write |
| `EventLog` | Mutate caller `metadata` & nested list; naive `datetime` | Internal state unchanged; `ContractViolation` on naive datetime |
| `ResumeTelemetry` | Mutate caller `skills`, `projects`, `embedding`; `.append()` on getter return | Stored tuples unchanged; `AttributeError` on `.append()` |
| `InternshipRecord` | Mutate caller `required_skills`, `embedding`; lowercase mode/status | Normalized `"Hybrid"`/`"OPEN"`; tuples unaffected |
| `MatchResultRecord` | Clear caller `matched_skills`, append to `missing_skills` | Stored tuples unaffected |
| `SkillGapRecord` | Pop from caller `recommended_path` | Stored tuple unaffected |
| `StudentProfile` | Append to caller `skills`; reassign `cgpa` | Tuple unaffected; `FrozenInstanceError` on field write |

---

## 3. Whitebox Branch & Path Coverage (`tests/test_routing_whitebox.py`)

| Function | Structural Cases Covered |
| :--- | :--- |
| `find_career_pathway` | Empty `current_skills`; target already owned; multi-hop shortest path; cyclic graph (`docker <-> kubernetes`) with unreachable target; `max_depth` boundaries `0`, `1`, `2` |
| `route_best_internship_chain` | `max_steps == 0` base case; eligible starter unlocks mid-level role via skill/experience gain; ineligible senior role pruned; zero duplicate job IDs |
| `evaluate_decision_tree` | Every root-to-leaf path (`FAST_TRACK`, `STANDARD_MATCH`, `NEEDS_UPSKILL`, `WAIT_FOR_SEMESTER_6`, `BELOW_CGPA_CUTOFF`); malformed internal and leaf `DecisionNode` rejection |

---

## 4. Integration & Bug Regression Suites

- **`tests/test_agents_and_commands.py`:** Full pipeline from `ResumeTelemetry` → `StudentProfile` → `MatchResultRecord` → `SkillGapRecord` → `CommandDispatcher` yielding `EventLog` entries, closed listing rejection, invalid command rejection, `describe()` check.
- **`tests/test_bugfixes.py`:** Directly executes `baseline_bugs.py` to reproduce each original bug and verifies the corresponding fix passes all assertions.
