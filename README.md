# InternHub — Phase 1 (Python)

Complete **Phase 1 ONLY** deliverable for the **InternHub Autonomous AI Recruitment Matching Service**, engineered in pure **Python 3.10+** (zero third-party runtime dependencies).

> **Scope Notice:** This package intentionally contains **only Phase 1** deliverables (UML & Domain Modeling, Defensive Contracts, Immutability & Defensive Copying, Test-First Equivalence Partitioning & BVA, Recursive Search/Routing with Termination Proofs, and the Bug Fix Sprint). Phase 2 (ADTs with AF/RI/`checkRep`, ANTLR `.g4` grammar, AST visitor) and Phase 3 (concurrency, threading, LangGraph, FastAPI, MongoDB, Docker, `.env`) are **excluded** from this package.

---

## Domain Mapping

- **Course Domain Option:** *Smart Education & Learning* (applied to autonomous student-to-internship career matching and skill-gap guidance).
- **Project:** **InternHub** — ingests validated student resume telemetry, matches candidates against internship criteria, computes recursive prerequisite skill pathways and career progressions, and emits immutable audit `EventLog` entries through synchronous agent commands.

---

## Phase 1 Requirement Checklist

| Phase 1 Requirement | Implementation | Evidence / Docs |
| :--- | :--- | :--- |
| **UML & Domain Modeling** (Phase 1 implemented + Full 3-phase target project UML) | `contracts.py`, `models.py`, `agents.py`, `commands.py`, `routing.py` | `InternHub_Full_Project_UML.pdf` (5-page complete project PDF), `InternHub_Phase1_UML.pdf` (3-page Phase 1 PDF), `docs/*.png`, `docs/full_uml_scope.md`, `docs/uml_diagrams.md` |
| **Defensive Contracts** (declarative pre/postconditions) | `require()`, `ensure()`, `ContractViolation`, validators, `StudentProfile`, `InternshipCriteria` | Javadoc-style docstrings (`Preconditions`, `Postconditions`, `@param`, `@return`, `@throws`) on every public API |
| **Immutability & Defensive Copying** | `TelemetryRecord`, `EventLog`, `ResumeTelemetry`, `InternshipRecord`, `MatchResultRecord`, `SkillGapRecord` | `@dataclass(frozen=True)`, deep `MappingProxyType` / `tuple` freezing, copying getters, `tests/test_immutability.py` |
| **Test-First, Equivalence Partitioning & BVA** | Blackbox & whitebox test suites (unittest/pytest) | `docs/test_plan_partitions.md`, `tests/test_contracts_blackbox.py`, `tests/test_routing_whitebox.py` |
| **Recursive Search / Routing** | `find_career_pathway`, `route_best_internship_chain`, `evaluate_decision_tree` | Base cases, cycle guard, runtime assertions, `docs/termination_proofs.md` |
| **Bug Fix Sprint** (≥2 non-trivial bugs localized with assertions) | 3 real bugs reproduced via `baseline_bugs.py` & fixed | `docs/bug_fix_log.md`, `tests/test_bugfixes.py` |

---

## Quick Start

### Requirements
- Python **3.10 or newer**
- **No third-party packages required** (`unittest` is built in)

### Run All Unit Tests
From the project root (`InternHub_Phase1_Python/`):

**Windows PowerShell:**
```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

**macOS / Linux:**
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

*(If `pytest` is installed, you can also run simply `pytest`.)*

### Run the End-to-End Phase 1 Demo
**Windows PowerShell:**
```powershell
$env:PYTHONPATH = "src"
python demo_phase1.py
```

**macOS / Linux:**
```bash
PYTHONPATH=src python demo_phase1.py
```

---

## Package Layout

```text
InternHub_Phase1_Python/
├── InternHub_Full_Project_UML.pdf              # Complete 3-phase InternHub UML & architecture PDF (5 pages)
├── InternHub_Phase1_UML.pdf                    # Phase 1 implemented UML & architecture PDF (3 pages)
├── README.md                                   # Project overview and usage instructions
├── demo_phase1.py                              # Runnable Phase 1 demonstration script
├── pyproject.toml                              # Zero-dependency package metadata
├── src/
│   └── internhub/
│       ├── __init__.py                         # Public Phase 1 exports
│       ├── contracts.py                        # require/ensure, validators, StudentProfile, InternshipCriteria
│       ├── models.py                           # Strictly immutable DTOs & deep defensive copying
│       ├── routing.py                          # SkillGraph, DecisionNode & 3 recursive algorithms
│       ├── commands.py                         # AgentCommand hierarchy & CommandDispatcher
│       ├── agents.py                           # RecruitmentAgent hierarchy
│       └── baseline_bugs.py                    # Isolated pre-fix functions for Bug Fix Sprint tests
├── tests/
│   ├── test_contracts_blackbox.py              # Equivalence partitioning & boundary value tests
│   ├── test_immutability.py                    # Frozen DTOs & deep defensive copying tests
│   ├── test_routing_whitebox.py                # Whitebox recursion, cycle & decision-tree tests
│   ├── test_agents_and_commands.py             # Agent/command hierarchy & pipeline tests
│   └── test_bugfixes.py                        # Baseline bug reproduction & fix verification
└── docs/
    ├── phase1_design.md                        # Architecture specification & design rationale
    ├── test_plan_partitions.md                 # Equivalence partition, BVA & whitebox coverage tables
    ├── termination_proofs.md                   # Formal termination proofs for recursive algorithms
    ├── bug_fix_log.md                          # Reproduction, assertion localization & fix logs (3 bugs)
    ├── uml_diagrams.md                         # Editable Mermaid source for UML diagrams
    ├── full_uml_scope.md                       # Implemented (Phase 1) vs Planned (Phase 2/3) UML scope
    ├── internhub_full_uml_class_diagram.png    # Complete 3-phase UML class diagram
    ├── internhub_full_architecture.png         # Complete 3-phase system architecture diagram
    ├── internhub_phase1_uml_class_diagram.png
    ├── internhub_phase1_command_agent_hierarchy.png
    └── internhub_phase1_architecture.png
```
