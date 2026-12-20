# InternHub — Autonomous AI Recruitment Matching Service

> **Software Construction Semester Project — Complete 3-Phase Deliverable**  
> **Domain Option:** *Smart Education & Learning* (applied to autonomous student-to-internship matching, adaptive skill-gap routing, policy-driven eligibility evaluation, and concurrent stream processing).

InternHub is a **neuro-symbolic Agentic AI microservice** built with **Python 3.10+, FastAPI, LangGraph, Groq Llama 3.3 70B, ANTLR4, MongoDB Atlas Vector Search, and multi-threaded concurrency primitives**. It ingests student resume telemetry and company internship criteria, enforces strict formal contracts and invariants, parses custom automation policies using an ANTLR4 grammar and AST engine, executes concurrent worker pools safely, and exposes a live REST API.

---

## Table of Contents
1. [Project Overview & Architecture](#1-project-overview--architecture)
2. [Complete Course Topic & Grading Rubric Mapping](#2-complete-course-topic--grading-rubric-mapping)
3. [Phase 1: Foundations, Defensive Design & Recursive Algorithms](#3-phase-1-foundations-defensive-design--recursive-algorithms)
4. [Phase 2: Abstract Data Types (ADTs) & ANTLR4 DSL Parsing](#4-phase-2-abstract-data-types-adts--antlr4-dsl-parsing)
5. [Phase 3: Concurrency, Integration & Git Workflow](#5-phase-3-concurrency-integration--git-workflow)
6. [Unified Repository Structure](#6-unified-repository-structure)
7. [Quick Setup & Running Live](#7-quick-setup--running-live)
8. [Testing & Verification Guide](#8-testing--verification-guide)
9. [REST API Reference](#9-rest-api-reference)
10. [Team Git Workflow & Version Control](#10-team-git-workflow--version-control)

---

## 1. Project Overview & Architecture

InternHub bridges **Student Portals**, **Company Portals**, and **Management Portals** through a three-layer architecture:

1. **Pure-Python Verified Core (`src/internhub/`):** Strictly immutable DTOs, defensive `require()`/`ensure()` contracts, recursive skill-pathway routing, and synchronous agent/command hierarchies.
2. **Data Abstraction & Formal Parsing Layer (`adts/`, `dsl/`):** Formal ADTs with documented Abstraction Functions (AF), Representation Invariants (RI), and `assert self._check_rep()` guards, paired with an **ANTLR4** `.g4` policy grammar, custom error listener, and AST Visitor builder.
3. **Concurrent Agentic Microservice (`main.py`, `recruitment_agent.py`, `concurrency_engine.py`, `zone_worker.py`, `dsl_ast_engine.py`):** Thread-safe shared repository with `RLock` ordering, `ThreadPoolExecutor` stream workers, dynamic AST rule execution, LangGraph 4-node agent loop, and FastAPI REST endpoints backed by MongoDB Atlas.

*(Visual UML diagrams and architecture PDFs are located in `InternHub_Full_Project_UML.pdf`, `InternHub_Phase1_UML.pdf`, and `docs/*.png`.)*

---

## 2. Complete Course Topic & Grading Rubric Mapping

| Phase | Course Topic / Rubric Checkpoint | Weight | Implementation & Evidence |
| :--- | :--- | :---: | :--- |
| **Setup** | Domain selection & idea brainstorming | 10% | *Smart Education & Learning* — InternHub autonomous recruitment & skill-gap guidance |
| **Phase 1** | UML diagrams, architectural specs, Javadoc contracts, immutability & defensive copying | 15% | `src/internhub/contracts.py`, `models.py`, `agents.py`, `commands.py`, `InternHub_Full_Project_UML.pdf`, `docs/phase1_design.md` |
| **Phase 1** | Equivalence partitioning, BVA, test-first, runtime assertions & bug localization | 10% | `tests/test_contracts_blackbox.py`, `test_immutability.py`, `test_routing_whitebox.py`, `src/internhub/baseline_bugs.py`, `docs/bug_fix_log.md` |
| **Phase 1** | Recursive search / routing with termination proofs | — | `src/internhub/routing.py` (`find_career_pathway`, `route_best_internship_chain`, `evaluate_decision_tree`), `docs/termination_proofs.md` |
| **Phase 2** | ADT design with explicit AF, RI, `checkRep()` & zero rep exposure | 15% | `adts/domain_adts.py` (`CandidateProfile`, `InternshipSpec`, `MatchRecord`, `RecruitmentPool`), `tests/test_adts.py` |
| **Phase 2** | ANTLR `.g4` grammar, AST visitor construction & syntax error recovery | 10% | `dsl/PolicyDSL.g4`, `dsl/generated/`, `dsl/ast_nodes.py`, `dsl/parser.py`, `tests/test_dsl.py` |
| **Phase 3** | Concurrency, thread safety, dynamic DSL execution & Git PR workflow | 10% | `concurrency_engine.py`, `dsl_ast_engine.py`, `zone_worker.py`, `/api/v1/stream/simulate`, GitHub PR history |
| **All** | Comprehensive documentation & concept mapping | 10% | Unified `README.md`, `docs/*.md`, `docs/uml_diagrams.md` |
| **All** | Live agentic execution & viva demonstration | 10% | `demo_phase1.py`, `pytest -v`, FastAPI Swagger UI (`http://127.0.0.1:8000/docs`) |

---

## 3. Phase 1: Foundations, Defensive Design & Recursive Algorithms

Located in `src/internhub/` and documented in `docs/`:

- **Defensive Contracts (`contracts.py`):** Every public class and method includes Javadoc-style specifications (`@param`, `@return`, `@throws`, `Preconditions`, `Postconditions`) favoring declarative over operational specs. Public guards use `require()` and `ensure()` raising `ContractViolation` (remaining active even under `python -O`), while internal invariants use `assert`.
- **Immutability & Defensive Copying (`models.py`):** Core DTOs (`TelemetryRecord`, `EventLog`, `ResumeTelemetry`, `InternshipRecord`, `MatchResultRecord`, `SkillGapRecord`) use `@dataclass(frozen=True)`, convert mutable lists/sets to `tuple`/`frozenset`, recursively wrap dicts in `MappingProxyType`, and enforce timezone-aware UTC timestamps.
- **Recursive Search & Routing (`routing.py`):**
  - `find_career_pathway`: Cycle-guarded DFS over an immutable `SkillGraph`.
  - `route_best_internship_chain`: Recursive backtracking over eligible internships.
  - `evaluate_decision_tree`: Recursive traversal over acyclic `DecisionNode` trees.
  - Formal termination proofs are documented in `docs/termination_proofs.md`.
- **Agent & Command Hierarchies (`agents.py`, `commands.py`):** `RecruitmentAgent` (`ResumeIntakeAgent`, `MatchingAgent`, `NotificationCommandAgent`) and immutable `AgentCommand` subclasses executed synchronously by `CommandDispatcher` to emit audit `EventLog` entries.
- **Bug Fix Sprint (`baseline_bugs.py`, `docs/bug_fix_log.md`):** Reproduces, localizes via assertions, and fixes 3 non-trivial bugs (CGPA rounding, score clamping/deduplication, and DFS cycle guard).

---

## 4. Phase 2: Abstract Data Types (ADTs) & ANTLR4 DSL Parsing

Located in `adts/` and `dsl/`:

### Core ADTs (`adts/domain_adts.py`)
Every ADT documents its **Abstraction Function (AF)** and **Representation Invariant (RI)**, blocks representation exposure using private `_` attributes, tuple/deep copies, and invokes `assert self._check_rep()` at the end of `__init__` and entry/exit of public methods:

| ADT | Mutability | Key Representation Invariants (RI) | Rep Exposure Defense |
| :--- | :--- | :--- | :--- |
| `CandidateProfile` | Immutable | Non-empty text, valid email, `0.00 <= cgpa <= 4.00`, `1 <= semester <= 10`, `0 <= experience_months <= 120`, non-empty `skills` | Private `_` fields, `tuple` copies, frozen `__setattr__`/`__delattr__`, fresh dict in `to_dict()` |
| `InternshipSpec` | Immutable | Valid mode (`Onsite`/`Remote`/`Hybrid`), status (`OPEN`/`CLOSED`), `stipend >= 0`, non-empty `required_skills` | Frozen private fields; `with_status()` returns a new instance |
| `MatchRecord` | Immutable | Non-empty IDs/reason, `0 <= match_score <= 100`, immutable skill tuples | Frozen private fields + `tuple` copies |
| `RecruitmentPool` | Mutable | Dict keys match object IDs; every match references an existing candidate and internship (zero dangling refs) | Private dicts never exposed; getters return fresh `list` / `deepcopy(dict)` |

### ANTLR4 Grammar & AST (`dsl/`)
Replaces Phase 1's regex splitter (which lacked operator precedence, broke on nested parens, and split quoted `"AND"`/`"OR"` strings) with a formal context-free grammar:

- **Grammar (`dsl/PolicyDSL.g4`):** Layered rules (`orExpr` → `andExpr` → `notExpr` → `atom`) enforcing correct precedence, `EOF` anchoring, and quoted `STRING` tokens.
- **Generated Parser (`dsl/generated/`):** Built with **ANTLR 4.9.3** (`antlr4-python3-runtime==4.9.3`).
- **AST & Visitor (`dsl/ast_nodes.py`, `dsl/parser.py`):** Immutable dataclass AST nodes (`ComparisonNode`, `SkillsContainsNode`, `NotNode`, `BinaryOpNode`) built via `PolicyASTBuilder` (Visitor pattern) with a custom `PolicyErrorListener` that returns `Line X:Y - message` for graceful syntax error recovery without crashing the server.
- **Integration (`schemas.py`):** Exposes `validate_dsl_syntax()` and `evaluate_dsl_policy()` backed directly by the ANTLR4 engine.

---

## 5. Phase 3: Concurrency, Integration & Git Workflow

Located in the microservice root:

- **Thread-Safe Shared Repository (`concurrency_engine.py`):** Prevents race conditions and deadlocks using strict `RLock` lock ordering (`Repository` → `AtomicCounter`) and enforces duplicate blocking on `(student_id, job_id)` pairs.
- **Dynamic DSL Execution Engine (`dsl_ast_engine.py`):** Recursive-descent AST lexer/parser and evaluator treating policies as code-as-data, supporting `IF ... THEN ... ELSE`, `BOOST`, and `LOG` actions against live incoming telemetry.
- **Concurrent Worker Pool (`zone_worker.py`):** Deploys multi-threaded `ZoneAgentWorker` instances managed by `ThreadPoolExecutor` to drain a thread-safe `queue.Queue` concurrently and evaluate parsed DSL rules simultaneously.
- **Live Agentic Microservice (`main.py`, `recruitment_agent.py`, `tools.py`, `mongodb_schema.py`):**
  - **4-Node LangGraph Loop:** `Perceive/Extract` (Groq Llama 3.3 70B) → `Memory Search` (768-dim MongoDB Atlas `vector_index`) → `Self-Reflect/Critic` (DSL & invariant checks) → `Act` (upsert `applications`, log `agent_traces`, send deduplicated Gmail SMTP alerts).
  - **8 Normalized MongoDB Collections:** `student`, `company`, `management`, `resume`, `internship`, `applications`, `notification_logs`, and `agent_traces`.
- **Cloud & Load Testing Artifacts:** Includes `Dockerfile`, `k8s/ai-matcher.yaml`, and `load-test-ai.js` (k6).

---

## 6. Unified Repository Structure

InternHub-Autonomous-AI-Recruitment-Matching-Service/
├── .github/                        # GitHub workflows / CI configs
├── adts/                           # Phase 2: AF/RI ADTs & _check_rep() guards
│   ├── __init__.py
│   └── domain_adts.py
├── dsl/                            # Phase 2: ANTLR4 grammar, generated parser & AST
│   ├── PolicyDSL.g4
│   ├── __init__.py
│   ├── ast_nodes.py
│   ├── parser.py
│   └── generated/                  # ANTLR4 4.9.3 Python3 lexer, parser & visitor
├── src/internhub/                  # Phase 1: Pure-Python verified core
│   ├── __init__.py
│   ├── agents.py                   # RecruitmentAgent hierarchy
│   ├── baseline_bugs.py            # Pre-fix functions for Bug Fix Sprint
│   ├── commands.py                 # AgentCommand hierarchy & CommandDispatcher
│   ├── contracts.py                # require/ensure, StudentProfile, InternshipCriteria
│   ├── models.py                   # Strictly immutable DTOs & deep defensive copying
│   └── routing.py                  # SkillGraph, DecisionNode & 3 recursive algorithms
├── tests/                          # Unified Phase 1 & Phase 2 test suites
│   ├── __init__.py
│   ├── test_adts.py
│   ├── test_agents_and_commands.py
│   ├── test_bugfixes.py
│   ├── test_contracts_blackbox.py
│   ├── test_dsl.py
│   ├── test_immutability.py
│   └── test_routing_whitebox.py
├── docs/                           # Design specs, proofs, bug logs & UML diagrams
│   ├── bug_fix_log.md
│   ├── full_uml_scope.md
│   ├── phase1_design.md
│   ├── termination_proofs.md
│   ├── test_plan_partitions.md
│   ├── uml_diagrams.md
│   ├── InternHub_Full_Project_UML.pdf  # 5-page complete 3-phase UML PDF
│   ├── InternHub_Phase1_UML.pdf        # 3-page Phase 1 UML PDF
│   └── *.png                           # Architecture & UML class diagrams
├── k8s/
│   └── ai-matcher.yaml             # Kubernetes deployment manifest
├── concurrency_engine.py           # Phase 3: Thread-safe repository (RLock + AtomicCounter)
├── dsl_ast_engine.py               # Phase 3: Dynamic AST execution engine (IF/THEN/ELSE/BOOST/LOG)
├── zone_worker.py                  # Phase 3: Multi-threaded ZoneAgentWorker pool
├── mongodb_schema.py               # MongoDB 8-collection initializer + vector_index
├── schemas.py                      # Unified validators & ANTLR4 DSL bridge
├── tools.py                        # Groq client, MongoDB, 768-dim embeddings & Gmail SMTP
├── recruitment_agent.py            # 4-node LangGraph state machine
├── main.py                         # FastAPI microservice & /api/v1/stream/simulate
├── demo_phase1.py                  # Standalone Phase 1 demo script
├── index.html                      # Local test UI
├── load-test-ai.js                 # k6 load test script
├── pyproject.toml                  # Phase 1 package metadata
├── Dockerfile                      # Container build definition
├── .dockerignore                   # Docker build exclusions
├── .gitignore                      # Excludes .env, .venv/, __pycache__/, *.pyc
├── requirement.txt                 # Python deps (pinned antlr4-python3-runtime==4.9.3)
└── README.md                       # Unified master README (Phases 1, 2 & 3)

---

## 7. Quick Setup & Running Live

### Step 1: Create & Activate Virtual Environment
```powershell
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate
```

### Step 2: Install Dependencies
```powershell
pip install -r requirement.txt
pip install "antlr4-python3-runtime==4.9.3" pytest
```
> **Note:** Pin `antlr4-python3-runtime==4.9.3` to match the ATN version 3 lexer/parser generated in `dsl/generated/`.

### Step 3: Configure `.env`
Create a `.env` file in the repository root (never commit real secrets):
```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
DB_NAME=internhub
VECTOR_INDEX_NAME=vector_index

GROQ_API_KEY=gsk_your_groq_api_key_here

SENDER_EMAIL=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_gmail_app_password
```

### Step 4: Initialize MongoDB Schema (First-Time Setup)
```powershell
python mongodb_schema.py
```

### Step 5: Run the Live Microservice
```powershell
uvicorn main:app --reload
```
- **Health Check:** `http://127.0.0.1:8000/health`
- **Interactive Swagger UI (Demo):** `http://127.0.0.1:8000/docs`

---

## 8. Testing & Verification Guide

```powershell
# Run all Phase 1 & Phase 2 tests with assertions enabled
$env:PYTHONPATH = "src"
python -m pytest -v

# Run standalone Phase 1 demo
$env:PYTHONPATH = "src"
python demo_phase1.py

# Regenerate ANTLR4 parser files after modifying PolicyDSL.g4
antlr4 -v 4.9.3 -Dlanguage=Python3 -visitor -no-listener -o dsl/generated dsl/PolicyDSL.g4
```

---

## 9. REST API Reference

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Verifies active listener status and connected MongoDB collections. |
| `POST` | `/api/v1/student/match-pdf` | Uploads a student resume PDF (`multipart/form-data`), extracts fields via Groq, validates invariants, and returns ranked matches + skill-gap advice (`422` if fields are missing/invalid). |
| `POST` | `/api/v1/student/match-text` | Same matching pipeline accepting raw JSON text (`student_id`, `raw_text`). |
| `POST` | `/api/v1/company/internships` | Publishes an internship with a custom `dsl_policy` and reverse-matches all stored resumes. |
| `POST` | `/api/v1/company/match-internship/{job_id}` | Triggers background matching for an existing internship in MongoDB. |
| `POST` | `/api/v1/stream/simulate` | **Phase 3 Concurrency Demo:** Feeds 6 live simulated events (including 2 intentional duplicates) into `N` parallel `ZoneAgentWorker` threads executing AST DSL rules (`6` ingested, `6` processed, `3` saved, `2` duplicates blocked). |

---

## 10. Team Git Workflow & Version Control

This repository follows a **feature-branch + Pull Request** workflow:
- Feature branches (`phase3`, `ali-branch`, `basit-phase-1`) isolate each phase's development.
- Changes are integrated into `main` via **Pull Requests** with self-review checklists, peer code reviews, and atomic commit messages.
- Conflicts are resolved locally and verified against the running microservice before pushing to `main`.