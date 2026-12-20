# Complete InternHub UML Scope (All 3 Phases)

The **Full-Project UML** (`../InternHub_Full_Project_UML.pdf`, `internhub_full_uml_class_diagram.png`, and `internhub_full_architecture.png`) depicts the **entire target architecture** of **InternHub** across all three semester project phases, while strictly distinguishing what is **implemented in this Phase 1 Python source package** versus what is **planned for later phases**.

| Phase | Components / Classes in Full UML | Status in This Package |
| :--- | :--- | :--- |
| **Phase 1: Core Design & Verification** | `StudentProfile`, `InternshipCriteria`, `ResumeTelemetry`, `InternshipRecord`, `TelemetryRecord`, `MatchResultRecord`, `SkillGapRecord`, `EventLog`, `SkillGraph`, `DecisionNode`, `RecruitmentAgent` hierarchy, `AgentCommand` hierarchy, `CommandDispatcher`, recursive routing (`find_career_pathway`, `route_best_internship_chain`, `evaluate_decision_tree`), EP/BVA/Whitebox test suites (38 tests), 3 Bug Fix Sprint cases | **Implemented & verified (`src/internhub/`, `tests/`)** |
| **Phase 2: ADTs & DSL Parsing** | `CandidateState`, `InternshipPool`, `PolicyRegistry`, `MatchEventQueue` (with documented AF, RI, `checkRep()`), `InternHubPolicy.g4` ANTLR grammar, `PolicyParserFacade`, `PolicyAST` / `Expression` hierarchy (`ComparisonExpr`, `SkillsContainsExpr`, `AndExpr`, `OrExpr`), `PolicyVisitor`, syntax error recovery, rep-exposure audit tests | **Planned architecture only (dashed borders in UML)** |
| **Phase 3: Concurrency, Microservice & Workflow** | `InternHubLangGraph` (4-node `Perceive -> Memory -> Reflect -> Act` loop with Groq Llama 3.3), `FastAPIService` REST endpoints, `MatchingWorker` / `NotificationWorker`, `SharedRepoManager` locking/atomics, `MongoVectorStore` (8 collections + 768-dim `vector_index`), `SMTPNotifier`, `InvariantValidator`, Docker/Kubernetes deployment, Git feature-branch/PR workflow | **Planned architecture only (dashed borders in UML)** |

> **Important:** The Python source code inside this zip implements **ONLY Phase 1**. Including the Full-Project UML documents the complete 3-phase design roadmap without claiming that Phase 2 or Phase 3 code is included here.
