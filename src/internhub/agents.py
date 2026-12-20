"""Phase 1 Agent structural hierarchy for InternHub.

Defines the abstract ``RecruitmentAgent`` contract and three concrete synchronous
agents mirroring the InternHub architecture:
- ``ResumeIntakeAgent``: validates telemetry into ``StudentProfile``
- ``MatchingAgent``: evaluates compatibility and builds ``MatchResultRecord`` / ``SkillGapRecord``
- ``NotificationCommandAgent``: translates outcomes into immutable ``AgentCommand`` entries
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Tuple

from .commands import (
    AgentCommand,
    EvaluateMatchCommand,
    LogInterventionCommand,
    RouteSkillPathCommand,
    ValidateResumeCommand,
)
from .contracts import (
    InternshipCriteria,
    StudentProfile,
    ensure,
    require,
    validate_non_empty_text,
)
from .models import (
    InternshipRecord,
    MatchResultRecord,
    ResumeTelemetry,
    SkillGapRecord,
    utc_now,
)
from .routing import SkillGraph, find_career_pathway


class RecruitmentAgent(ABC):
    """Abstract base class representing an InternHub domain agent."""

    def __init__(self, agent_id: str, role: str) -> None:
        """Initialize common validated agent identity attributes.

        Preconditions:
            agent_id and role are non-empty strings.
        Postconditions:
            Immutable read-only identity properties ``agent_id`` and ``role`` are set.
        """
        self._agent_id = validate_non_empty_text(agent_id, "agent_id", 64)
        self._role = validate_non_empty_text(role, "role", 64)

    @property
    def agent_id(self) -> str:
        """Return the unique identifier of this agent.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Agent identifier string.
        """
        return self._agent_id

    @property
    def role(self) -> str:
        """Return the domain role label of this agent.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Agent role name.
        """
        return self._role

    @abstractmethod
    def capability_summary(self) -> str:
        """Return a declarative summary of what this agent guarantees.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Capability summary string.
        """


class ResumeIntakeAgent(RecruitmentAgent):
    """Agent responsible for validating immutable resume telemetry into profiles."""

    def __init__(self, agent_id: str = "agent-intake-1") -> None:
        super().__init__(agent_id, "RESUME_INTAKE")

    def capability_summary(self) -> str:
        """Return a declarative summary of this intake agent's guarantees.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Capability description string.
        """
        return "Transforms ResumeTelemetry into a contract-verified StudentProfile."

    def build_profile(self, telemetry: ResumeTelemetry) -> StudentProfile:
        """Construct a validated ``StudentProfile`` from immutable resume telemetry.

        Preconditions:
            telemetry is a valid ``ResumeTelemetry`` instance.
        Postconditions:
            Returned ``StudentProfile`` satisfies ``is_valid()`` and preserves all skills.

        Args (@param):
            telemetry: Immutable student resume snapshot.
        Returns (@return):
            Validated ``StudentProfile``.
        Raises (@throws):
            ContractViolation: If ``telemetry`` is not a ``ResumeTelemetry`` instance.
        """
        require(isinstance(telemetry, ResumeTelemetry), "telemetry must be a ResumeTelemetry")
        profile = StudentProfile(
            student_id=telemetry.student_id,
            full_name=telemetry.name,
            email=telemetry.email,
            cgpa=telemetry.cgpa,
            semester=telemetry.semester,
            experience_months=telemetry.experience_months,
            skills=telemetry.get_skills(),
        )
        ensure(profile.is_valid(), "built StudentProfile must be valid")
        return profile

    def create_command(self, command_id: str, telemetry: ResumeTelemetry) -> ValidateResumeCommand:
        """Create an immutable ``ValidateResumeCommand`` for the given telemetry.

        Preconditions:
            command_id is non-empty; telemetry is a valid ``ResumeTelemetry``.
        Postconditions:
            Returns a ``ValidateResumeCommand`` bound to ``command_id`` and ``telemetry``.

        Args (@param):
            command_id: Unique command identifier.
            telemetry: Immutable student resume snapshot.
        Returns (@return):
            Immutable ``ValidateResumeCommand``.
        Raises (@throws):
            ContractViolation: If any precondition fails.
        """
        return ValidateResumeCommand(_command_id=command_id, telemetry=telemetry)


class MatchingAgent(RecruitmentAgent):
    """Agent evaluating student-to-internship eligibility, scoring, and skill gaps."""

    def __init__(self, agent_id: str = "agent-matcher-1") -> None:
        super().__init__(agent_id, "MATCHING_CRITIC")

    def capability_summary(self) -> str:
        """Return a declarative summary of this matching agent's guarantees.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Capability description string.
        """
        return "Evaluates eligibility, bounded match scores, and recursive skill-gap pathways."

    def evaluate(
        self,
        profile: StudentProfile,
        internship: InternshipRecord,
        vector_score: float,
        min_match_score: int = 65,
    ) -> MatchResultRecord:
        """Evaluate a student profile against an internship listing.

        Preconditions:
            profile is a valid ``StudentProfile``; internship is an ``InternshipRecord``;
            vector_score is in ``[-1.0, 1.0]``; min_match_score is in ``[0, 100]``.
        Postconditions:
            Returns a validated immutable ``MatchResultRecord`` whose ``match_score``
            lies in ``[0, 100]`` and whose ``eligible`` flag reflects both hard
            thresholds, ``status == 'OPEN'``, and ``match_score >= min_match_score``.

        Args (@param):
            profile: Validated student profile.
            internship: Immutable internship record.
            vector_score: Semantic similarity score in ``[-1.0, 1.0]``.
            min_match_score: Minimum acceptable score for eligibility (default 65).
        Returns (@return):
            Immutable ``MatchResultRecord``.
        Raises (@throws):
            ContractViolation: If any input violates its precondition.
        """
        require(isinstance(profile, StudentProfile), "profile must be a StudentProfile")
        require(isinstance(internship, InternshipRecord), "internship must be an InternshipRecord")
        require(
            isinstance(min_match_score, int) and not isinstance(min_match_score, bool)
            and 0 <= min_match_score <= 100,
            "min_match_score must be an integer in [0, 100]",
        )

        criteria = InternshipCriteria(
            job_id=internship.job_id,
            title=internship.title,
            min_cgpa=internship.min_cgpa,
            target_semester=internship.target_semester,
            min_experience_months=internship.min_experience_months,
            required_skills=internship.get_required_skills(),
            min_match_score=min_match_score,
        )
        hard_ok = profile.meets_thresholds(criteria)
        score = profile.compute_match_score(criteria.required_skills, vector_score)
        skill_ratio = profile.skill_coverage(criteria.required_skills)
        clamped_vec = max(0.0, min(1.0, float(vector_score)))

        have = {s.casefold() for s in profile.skills}
        matched = tuple(s for s in criteria.required_skills if s.casefold() in have)
        missing = tuple(s for s in criteria.required_skills if s.casefold() not in have)
        eligible = (internship.status == "OPEN") and hard_ok and (score >= min_match_score)

        if eligible:
            reason = f"Verified {score}% fit for '{internship.title}'; thresholds passed."
        else:
            gaps: list[str] = []
            if internship.status != "OPEN":
                gaps.append(f"listing status is {internship.status}")
            if not hard_ok:
                gaps.append(
                    f"requires CGPA>={criteria.min_cgpa}, Sem>={criteria.target_semester}, "
                    f"Exp>={criteria.min_experience_months}m"
                )
            if score < min_match_score:
                gaps.append(f"score {score}% below threshold {min_match_score}%")
            if missing:
                gaps.append(f"missing skills: {', '.join(missing)}")
            reason = f"Not eligible for '{internship.title}': " + "; ".join(gaps) + "."

        result = MatchResultRecord(
            student_id=profile.student_id,
            job_id=internship.job_id,
            match_score=score,
            vector_score=clamped_vec,
            skill_score=skill_ratio,
            matched_skills=matched,
            missing_skills=missing,
            eligible=eligible,
            reason=reason,
            evaluated_at=utc_now(),
        )
        ensure(0 <= result.match_score <= 100, "match_score invariant failed")
        return result

    def build_skill_gap(
        self,
        profile: StudentProfile,
        result: MatchResultRecord,
        graph: SkillGraph,
        max_depth: int = 6,
    ) -> SkillGapRecord:
        """Construct a ``SkillGapRecord`` containing a recursive learning pathway.

        Preconditions:
            profile matches ``result.student_id``; graph is a ``SkillGraph``.
        Postconditions:
            Returns an immutable ``SkillGapRecord`` with non-empty advice.
        """
        require(isinstance(profile, StudentProfile), "profile must be a StudentProfile")
        require(isinstance(result, MatchResultRecord), "result must be a MatchResultRecord")
        require(isinstance(graph, SkillGraph), "graph must be a SkillGraph")
        require(profile.student_id == result.student_id, "profile and result student_id must match")

        pathway_parts: list[str] = []
        for missing_skill in result.missing_skills:
            route = find_career_pathway(graph, profile.skills, missing_skill, max_depth=max_depth)
            for step in route:
                if step not in pathway_parts:
                    pathway_parts.append(step)

        if result.missing_skills and pathway_parts:
            advice = (
                f"To qualify for {result.job_id}, study skills along: "
                + " -> ".join(pathway_parts)
                + "."
            )
        elif result.missing_skills:
            advice = f"Acquire missing skills directly: {', '.join(result.missing_skills)}."
        else:
            advice = result.reason

        return SkillGapRecord(
            student_id=result.student_id,
            job_id=result.job_id,
            missing_skills=result.get_missing_skills(),
            recommended_path=tuple(pathway_parts),
            advice=advice,
            created_at=utc_now(),
        )


class NotificationCommandAgent(RecruitmentAgent):
    """Agent packaging match/routing outcomes into immutable ``AgentCommand`` batches."""

    def __init__(self, agent_id: str = "agent-notify-1") -> None:
        super().__init__(agent_id, "COMMAND_PLANNER")

    def capability_summary(self) -> str:
        """Return a declarative summary of this command planner agent's guarantees.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Capability description string.
        """
        return "Produces immutable EvaluateMatch, RouteSkillPath, and LogIntervention commands."

    def plan_commands(
        self,
        command_prefix: str,
        profile: StudentProfile,
        criteria: InternshipCriteria,
        result: MatchResultRecord,
        gap: SkillGapRecord,
        graph: SkillGraph,
    ) -> Tuple[AgentCommand, ...]:
        """Generate an ordered immutable batch of commands for a single evaluation.

        Preconditions:
            command_prefix is non-empty; all domain records belong to the same student/job.
        Postconditions:
            Returns a 3-tuple ``(EvaluateMatchCommand, RouteSkillPathCommand, LogInterventionCommand)``.
        """
        prefix = validate_non_empty_text(command_prefix, "command_prefix", 40)
        require(profile.student_id == result.student_id == gap.student_id, "student_id mismatch")
        require(criteria.job_id == result.job_id == gap.job_id, "job_id mismatch")

        commands: Tuple[AgentCommand, ...] = (
            EvaluateMatchCommand(_command_id=f"{prefix}-EVAL", result=result),
            RouteSkillPathCommand(
                _command_id=f"{prefix}-ROUTE",
                profile=profile,
                criteria=criteria,
                graph=graph,
            ),
            LogInterventionCommand(_command_id=f"{prefix}-LOG", gap=gap),
        )
        ensure(len(commands) == 3, "plan_commands must emit exactly 3 commands")
        return commands
