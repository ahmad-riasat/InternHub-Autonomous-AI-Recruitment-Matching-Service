"""InternHub Phase 1: Defensive Design, Immutability, Recursive Routing & Agent Architecture.

This package contains ONLY Phase 1 deliverables implemented in pure Python
(zero third-party runtime dependencies).
"""

from .contracts import (
    ContractViolation,
    REGEX_PATTERNS,
    InternshipCriteria,
    StudentProfile,
    ensure,
    require,
    validate_cgpa,
    validate_duration,
    validate_email,
    validate_experience_months,
    validate_mode,
    validate_non_empty_text,
    validate_phone,
    validate_semester,
    validate_skill_list,
)
from .models import (
    EventLog,
    InternshipRecord,
    MatchResultRecord,
    ResumeTelemetry,
    SkillGapRecord,
    TelemetryRecord,
    utc_now,
)
from .routing import (
    DecisionNode,
    SkillGraph,
    evaluate_decision_tree,
    find_career_pathway,
    route_best_internship_chain,
)
from .commands import (
    AgentCommand,
    CommandDispatcher,
    EvaluateMatchCommand,
    LogInterventionCommand,
    RouteSkillPathCommand,
    ValidateResumeCommand,
)
from .agents import (
    MatchingAgent,
    NotificationCommandAgent,
    RecruitmentAgent,
    ResumeIntakeAgent,
)

__all__ = [
    "ContractViolation",
    "REGEX_PATTERNS",
    "require",
    "ensure",
    "validate_non_empty_text",
    "validate_email",
    "validate_phone",
    "validate_cgpa",
    "validate_semester",
    "validate_experience_months",
    "validate_duration",
    "validate_mode",
    "validate_skill_list",
    "StudentProfile",
    "InternshipCriteria",
    "TelemetryRecord",
    "EventLog",
    "ResumeTelemetry",
    "InternshipRecord",
    "MatchResultRecord",
    "SkillGapRecord",
    "utc_now",
    "SkillGraph",
    "DecisionNode",
    "find_career_pathway",
    "route_best_internship_chain",
    "evaluate_decision_tree",
    "AgentCommand",
    "ValidateResumeCommand",
    "EvaluateMatchCommand",
    "RouteSkillPathCommand",
    "LogInterventionCommand",
    "CommandDispatcher",
    "RecruitmentAgent",
    "ResumeIntakeAgent",
    "MatchingAgent",
    "NotificationCommandAgent",
]
