# InternHub Phase 1 — Architectural Design & Specification

## 1. Objective & Scope Boundary

This document specifies **Phase 1 (Foundations, Defensive Design, and Recursive Algorithms)** for **InternHub**, an autonomous AI recruitment matching platform under the *Smart Education & Learning* domain.

### Included in Phase 1
- Domain modeling and UML diagrams covering **core entities**, **agent structures**, and **command hierarchies**
- Declarative contracts (`Preconditions`, `Postconditions`, `@param`, `@return`, `@throws`) enforced via `require()`, `ensure()`, and `ContractViolation`
- Strictly immutable Data Transfer Objects (DTOs) with deep defensive copying on constructors and getters
- Test-first equivalence partitioning, boundary value analysis (BVA), and whitebox testing
- Three domain-meaningful recursive algorithms with explicit base cases and proven termination guarantees
- Bug Fix Sprint documenting reproduction, localization via runtime assertions, and fixes for three real baseline bugs

### Intentionally Deferred (NOT in this Phase 1 package)
- **Phase 2:** ADT Abstraction Functions (AF), Representation Invariants (RI), `checkRep()`, rep-exposure ADT audits, ANTLR `.g4` policy grammar, and AST visitor execution
- **Phase 3:** Concurrent multi-threaded workers, locks/synchronization, LangGraph orchestration, FastAPI REST API, MongoDB Atlas persistence, Docker/Kubernetes deployment, and Git PR workflow

---

## 2. Module Responsibilities

| Module | Role | Key Classes / Functions |
| :--- | :--- | :--- |
| `contracts.py` | Defensive contract kernel & core domain entities | `ContractViolation`, `require`, `ensure`, `REGEX_PATTERNS`, `validate_*`, `StudentProfile`, `InternshipCriteria` |
| `models.py` | Strictly immutable DTOs with deep defensive copying | `TelemetryRecord`, `EventLog`, `ResumeTelemetry`, `InternshipRecord`, `MatchResultRecord`, `SkillGapRecord`, `utc_now` |
| `routing.py` | Immutable graph/tree structures & recursive algorithms | `SkillGraph`, `DecisionNode`, `find_career_pathway`, `route_best_internship_chain`, `evaluate_decision_tree` |
| `commands.py` | Immutable command hierarchy & synchronous executor | `AgentCommand`, `ValidateResumeCommand`, `EvaluateMatchCommand`, `RouteSkillPathCommand`, `LogInterventionCommand`, `CommandDispatcher` |
| `agents.py` | Concrete synchronous domain agents | `RecruitmentAgent`, `ResumeIntakeAgent`, `MatchingAgent`, `NotificationCommandAgent` |
| `baseline_bugs.py` | Isolated pre-fix routines for reproducible regression tests | `buggy_validate_cgpa`, `buggy_compute_match_score`, `buggy_find_skill_path_no_cycle_guard` |

---

## 3. Declarative Specification Convention

Every public class, function, and method follows a Python adaptation of Javadoc contracts favoring **declarative** specifications (stating *what* must hold, not *how* loops or branches execute):

- **`Preconditions:`** Caller obligations enforced at entry via `require(...)`.
- **`Postconditions:`** Guarantees enforced before return via `ensure(...)`.
- **`Args (@param):`** Meaning and domain constraints of each parameter.
- **`Returns (@return):`** Properties of the returned value.
- **`Raises (@throws):`** Exception contract when preconditions fail.

Why `require`/`ensure` instead of bare `assert` for public contracts? Python's `-O` flag strips `assert` statements. Using `require`/`ensure` (raising `ContractViolation`, a subclass of `ValueError`) guarantees public defensive contracts remain active in production, while internal recursive invariants (`remaining_depth >= 0`, `current in visited`) use runtime `assert` statements for debugging and bug localization.

---

## 4. Immutability & Defensive Copying Strategy

All DTOs use `@dataclass(frozen=True)` to forbid attribute reassignment. Because Python's `frozen=True` only prevents rebinding attribute names (not mutating a `list` or `dict` held inside an attribute), `models.py` applies:

1. **Sequence freezing:** `skills`, `projects`, `required_skills`, `matched_skills`, `missing_skills`, `tags`, `recommended_path`, and `embedding` are copied into immutable `tuple` objects during `__post_init__`.
2. **Recursive mapping freezing:** `_freeze_value()` recursively converts nested `dict`/`list`/`set` values inside `TelemetryRecord.metrics` and `EventLog.metadata` into `MappingProxyType`, `tuple`, and `frozenset`.
3. **Defensive getters:** `get_skills()`, `get_metadata()`, `get_metrics()`, `get_embedding()`, etc. return immutable copies/views so external callers cannot corrupt stored state.
4. **Timezone-aware timestamps:** `_require_aware_datetime()` forbids naive `datetime` objects, preventing ambiguous temporal comparisons.

---

## 5. End-to-End Synchronous Phase 1 Workflow

1. External resume data arrives as an immutable `ResumeTelemetry` snapshot.
2. `ResumeIntakeAgent` validates it into a `StudentProfile` and creates a `ValidateResumeCommand`.
3. `MatchingAgent` checks hard cutoffs (`meets_thresholds`), computes bounded match scores (`compute_match_score`), emits a `MatchResultRecord`, and calls `find_career_pathway` to construct a `SkillGapRecord`.
4. `NotificationCommandAgent` builds an immutable tuple of `EvaluateMatchCommand`, `RouteSkillPathCommand`, and `LogInterventionCommand`.
5. `CommandDispatcher.dispatch_all()` runs commands synchronously and returns an immutable tuple of audit `EventLog` entries.
