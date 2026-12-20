# InternHub Phase 1 — Editable UML Diagrams (Mermaid Source)

Rendered PNG and combined PDF versions are stored in this folder and at `../InternHub_Phase1_UML.pdf`.

## 1. Core Domain Entities & DTO Class Diagram

```mermaid
classDiagram
    class StudentProfile {
        <<frozen dataclass>>
        +student_id: str
        +full_name: str
        +email: str
        +cgpa: float
        +semester: int
        +experience_months: int
        +skills: Tuple[str, ...]
        +is_valid() bool
        +get_skills() Tuple[str, ...]
        +meets_thresholds(criteria) bool
        +skill_coverage(required_skills) float
        +compute_match_score(required_skills, vector_score) int
        +readiness_index() float
    }

    class InternshipCriteria {
        <<frozen dataclass>>
        +job_id: str
        +title: str
        +min_cgpa: float
        +target_semester: int
        +min_experience_months: int
        +required_skills: Tuple[str, ...]
        +min_match_score: int
        +get_required_skills() Tuple[str, ...]
    }

    class TelemetryRecord {
        <<frozen dataclass>>
        +record_id: str
        +source_id: str
        +telemetry_type: str
        +metrics: MappingProxyType
        +tags: Tuple[str, ...]
        +recorded_at: datetime
        +get_metrics() Mapping
        +get_tags() Tuple[str, ...]
    }

    class ResumeTelemetry {
        <<frozen dataclass>>
        +student_id: str
        +name: str
        +email: str
        +phone_number: str
        +institute: str
        +education: str
        +cgpa: float
        +semester: int
        +experience_months: int
        +skills: Tuple[str, ...]
        +projects: Tuple[str, ...]
        +embedding: Tuple[float, ...]
        +captured_at: datetime
    }

    class InternshipRecord {
        <<frozen dataclass>>
        +job_id: str
        +company_id: str
        +company_name: str
        +title: str
        +duration: str
        +internship_mode: str
        +required_skills: Tuple[str, ...]
        +min_cgpa: float
        +target_semester: int
        +min_experience_months: int
        +stipend: float
        +status: str
        +embedding: Tuple[float, ...]
    }

    class MatchResultRecord {
        <<frozen dataclass>>
        +student_id: str
        +job_id: str
        +match_score: int
        +vector_score: float
        +skill_score: float
        +matched_skills: Tuple[str, ...]
        +missing_skills: Tuple[str, ...]
        +eligible: bool
        +reason: str
        +evaluated_at: datetime
    }

    class SkillGapRecord {
        <<frozen dataclass>>
        +student_id: str
        +job_id: str
        +missing_skills: Tuple[str, ...]
        +recommended_path: Tuple[str, ...]
        +advice: str
        +created_at: datetime
    }

    class EventLog {
        <<frozen dataclass>>
        +event_id: str
        +event_type: str
        +actor_id: str
        +description: str
        +metadata: MappingProxyType
        +created_at: datetime
        +get_metadata() Mapping
    }

    class SkillGraph {
        <<frozen dataclass>>
        +adjacency: MappingProxyType
        +neighbors_of(skill) Tuple[str, ...]
        +all_nodes() frozenset[str]
    }

    class DecisionNode {
        <<frozen dataclass>>
        +node_id: str
        +metric: Optional[str]
        +threshold: Optional[float]
        +true_branch: Optional[DecisionNode]
        +false_branch: Optional[DecisionNode]
        +verdict: Optional[str]
        +is_leaf() bool
    }

    ResumeTelemetry --> StudentProfile : validated into
    StudentProfile --> InternshipCriteria : meets_thresholds()
    InternshipRecord --> InternshipCriteria : supplies rules
    StudentProfile --> MatchResultRecord : evaluated into
    InternshipRecord --> MatchResultRecord : compared with
    MatchResultRecord --> SkillGapRecord : may generate
    SkillGraph --> SkillGapRecord : routes path for
    DecisionNode --> DecisionNode : true/false branches
```

## 2. Agent & Command Hierarchies

```mermaid
classDiagram
    class RecruitmentAgent {
        <<abstract>>
        +agent_id: str
        +role: str
        +capability_summary()* str
    }

    class ResumeIntakeAgent {
        +build_profile(telemetry) StudentProfile
        +create_command(id, telemetry) ValidateResumeCommand
    }

    class MatchingAgent {
        +evaluate(profile, internship, vec_score) MatchResultRecord
        +build_skill_gap(profile, result, graph) SkillGapRecord
    }

    class NotificationCommandAgent {
        +plan_commands(...) Tuple[AgentCommand, ...]
    }

    class AgentCommand {
        <<abstract>>
        +command_id: str
        +issued_at: datetime
        +describe()* str
        +execute()* EventLog
    }

    class ValidateResumeCommand {
        +telemetry: ResumeTelemetry
        +execute() EventLog
    }

    class EvaluateMatchCommand {
        +result: MatchResultRecord
        +execute() EventLog
    }

    class RouteSkillPathCommand {
        +profile: StudentProfile
        +criteria: InternshipCriteria
        +graph: SkillGraph
        +execute() EventLog
    }

    class LogInterventionCommand {
        +gap: SkillGapRecord
        +execute() EventLog
    }

    class CommandDispatcher {
        +dispatch_all(commands) Tuple[EventLog, ...]
    }

    RecruitmentAgent <|-- ResumeIntakeAgent
    RecruitmentAgent <|-- MatchingAgent
    RecruitmentAgent <|-- NotificationCommandAgent

    AgentCommand <|-- ValidateResumeCommand
    AgentCommand <|-- EvaluateMatchCommand
    AgentCommand <|-- RouteSkillPathCommand
    AgentCommand <|-- LogInterventionCommand

    CommandDispatcher --> AgentCommand : executes
    AgentCommand --> EventLog : emits
    ResumeIntakeAgent --> ValidateResumeCommand : creates
    NotificationCommandAgent --> AgentCommand : plans batch
```
