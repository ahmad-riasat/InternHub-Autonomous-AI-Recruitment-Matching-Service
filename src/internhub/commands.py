"""Immutable Command Hierarchy and synchronous dispatcher for InternHub (Phase 1).

Models agent operations as first-class immutable command objects that produce
audit ``EventLog`` records upon execution. Concurrency/async dispatch is
intentionally deferred to Phase 3.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Tuple

from .contracts import (
    ContractViolation,
    InternshipCriteria,
    StudentProfile,
    ensure,
    require,
    validate_non_empty_text,
)
from .models import EventLog, MatchResultRecord, ResumeTelemetry, SkillGapRecord, utc_now
from .routing import SkillGraph, find_career_pathway


class AgentCommand(ABC):
    """Abstract base class for immutable Phase 1 agent commands."""

    @property
    @abstractmethod
    def command_id(self) -> str:
        """Return the unique non-empty identifier for this command.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Command identifier string.
        """

    @property
    @abstractmethod
    def issued_at(self) -> datetime:
        """Return the timezone-aware timestamp when the command was constructed.

        Postconditions:
            Returned datetime is timezone-aware.

        Returns (@return):
            Command creation timestamp.
        """

    @abstractmethod
    def describe(self) -> str:
        """Return a concise declarative summary of this command.

        Postconditions:
            Returned string is non-empty.
        """

    @abstractmethod
    def execute(self) -> EventLog:
        """Execute the command synchronously and emit an immutable audit ``EventLog``.

        Postconditions:
            Returns a validated ``EventLog`` instance referencing ``self.command_id``.
        """


@dataclass(frozen=True)
class ValidateResumeCommand(AgentCommand):
    """Command validating extracted resume telemetry into a ``StudentProfile``."""

    _command_id: str
    telemetry: ResumeTelemetry
    _issued_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        """Validate command invariants.

        Preconditions:
            _command_id is non-empty; telemetry is a valid ``ResumeTelemetry``.
        Raises (@throws):
            ContractViolation: If any precondition fails.
        """
        object.__setattr__(self, "_command_id", validate_non_empty_text(self._command_id, "command_id", 64))
        require(isinstance(self.telemetry, ResumeTelemetry), "telemetry must be a ResumeTelemetry")
        require(isinstance(self._issued_at, datetime), "issued_at must be a datetime")

    @property
    def command_id(self) -> str:
        """Return this command's unique identifier.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Command identifier string.
        """
        return self._command_id

    @property
    def issued_at(self) -> datetime:
        """Return the timezone-aware creation timestamp of this command.

        Postconditions:
            Returned datetime is timezone-aware.

        Returns (@return):
            Creation timestamp.
        """
        return self._issued_at

    def describe(self) -> str:
        """Return a human-readable description of this validation command.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Summary string.
        """
        return f"Validate resume telemetry for student {self.telemetry.student_id}"

    def execute(self) -> EventLog:
        """Build a validated ``StudentProfile`` and emit a validation ``EventLog``.

        Postconditions:
            Returns an ``EventLog`` with ``event_type == 'RESUME_VALIDATED'``.
        """
        profile = StudentProfile(
            student_id=self.telemetry.student_id,
            full_name=self.telemetry.name,
            email=self.telemetry.email,
            cgpa=self.telemetry.cgpa,
            semester=self.telemetry.semester,
            experience_months=self.telemetry.experience_months,
            skills=self.telemetry.get_skills(),
        )
        log = EventLog(
            event_id=f"EVT-{self.command_id}",
            event_type="RESUME_VALIDATED",
            actor_id=profile.student_id,
            description=f"Validated profile for {profile.full_name} (readiness={profile.readiness_index()})",
            metadata={
                "command_id": self.command_id,
                "cgpa": profile.cgpa,
                "semester": profile.semester,
                "skill_count": len(profile.skills),
            },
            created_at=utc_now(),
        )
        ensure(log.event_type == "RESUME_VALIDATED", "event_type must be RESUME_VALIDATED")
        return log


@dataclass(frozen=True)
class EvaluateMatchCommand(AgentCommand):
    """Command recording the evaluation outcome of a student-internship match."""

    _command_id: str
    result: MatchResultRecord
    _issued_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        """Validate command invariants."""
        object.__setattr__(self, "_command_id", validate_non_empty_text(self._command_id, "command_id", 64))
        require(isinstance(self.result, MatchResultRecord), "result must be a MatchResultRecord")
        require(isinstance(self._issued_at, datetime), "issued_at must be a datetime")

    @property
    def command_id(self) -> str:
        """Return this command's unique identifier.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Command identifier string.
        """
        return self._command_id

    @property
    def issued_at(self) -> datetime:
        """Return the timezone-aware creation timestamp of this command.

        Postconditions:
            Returned datetime is timezone-aware.

        Returns (@return):
            Creation timestamp.
        """
        return self._issued_at

    def describe(self) -> str:
        """Return a summary of the match evaluation command.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Summary string.
        """
        return f"Evaluate match {self.result.student_id} <-> {self.result.job_id}"

    def execute(self) -> EventLog:
        """Emit an audit ``EventLog`` capturing the match verdict and score.

        Postconditions:
            Returns an ``EventLog`` with ``event_type`` in ``{'MATCH_ACCEPTED', 'MATCH_REJECTED'}``.

        Returns (@return):
            Immutable audit ``EventLog``.
        """
        event_type = "MATCH_ACCEPTED" if self.result.eligible else "MATCH_REJECTED"
        log = EventLog(
            event_id=f"EVT-{self.command_id}",
            event_type=event_type,
            actor_id=self.result.student_id,
            description=self.result.reason,
            metadata={
                "command_id": self.command_id,
                "job_id": self.result.job_id,
                "match_score": self.result.match_score,
                "eligible": self.result.eligible,
            },
            created_at=utc_now(),
        )
        ensure(log.event_type in {"MATCH_ACCEPTED", "MATCH_REJECTED"}, "unexpected match event type")
        return log


@dataclass(frozen=True)
class RouteSkillPathCommand(AgentCommand):
    """Command computing a recursive skill-acquisition path toward a target role."""

    _command_id: str
    profile: StudentProfile
    criteria: InternshipCriteria
    graph: SkillGraph
    max_depth: int = 6
    _issued_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        """Validate command invariants."""
        object.__setattr__(self, "_command_id", validate_non_empty_text(self._command_id, "command_id", 64))
        require(isinstance(self.profile, StudentProfile), "profile must be a StudentProfile")
        require(isinstance(self.criteria, InternshipCriteria), "criteria must be an InternshipCriteria")
        require(isinstance(self.graph, SkillGraph), "graph must be a SkillGraph")
        require(
            isinstance(self.max_depth, int) and not isinstance(self.max_depth, bool) and self.max_depth >= 0,
            "max_depth must be a non-negative integer",
        )

    @property
    def command_id(self) -> str:
        """Return this command's unique identifier.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Command identifier string.
        """
        return self._command_id

    @property
    def issued_at(self) -> datetime:
        """Return the timezone-aware creation timestamp of this command.

        Postconditions:
            Returned datetime is timezone-aware.

        Returns (@return):
            Creation timestamp.
        """
        return self._issued_at

    def describe(self) -> str:
        """Return a summary of the skill routing command.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Summary string.
        """
        return f"Route skill pathway for {self.profile.student_id} to {self.criteria.job_id}"

    def execute(self) -> EventLog:
        """Execute recursive pathway search and emit an audit ``EventLog``.

        Postconditions:
            Returns an ``EventLog`` with ``event_type == 'SKILL_PATH_ROUTED'``.

        Returns (@return):
            Immutable audit ``EventLog``.
        """
        have = {s.casefold() for s in self.profile.skills}
        missing = [s for s in self.criteria.required_skills if s.casefold() not in have]
        routes: dict[str, Tuple[str, ...]] = {}
        for skill in missing:
            routes[skill] = find_career_pathway(self.graph, self.profile.skills, skill, self.max_depth)

        log = EventLog(
            event_id=f"EVT-{self.command_id}",
            event_type="SKILL_PATH_ROUTED",
            actor_id=self.profile.student_id,
            description=f"Computed pathways for {len(missing)} missing skill(s) for {self.criteria.title}",
            metadata={
                "command_id": self.command_id,
                "job_id": self.criteria.job_id,
                "missing_skills": tuple(missing),
                "routes": routes,
            },
            created_at=utc_now(),
        )
        ensure(log.event_type == "SKILL_PATH_ROUTED", "event_type must be SKILL_PATH_ROUTED")
        return log


@dataclass(frozen=True)
class LogInterventionCommand(AgentCommand):
    """Command recording an immutable skill-gap advisory intervention."""

    _command_id: str
    gap: SkillGapRecord
    _issued_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        """Validate command invariants."""
        object.__setattr__(self, "_command_id", validate_non_empty_text(self._command_id, "command_id", 64))
        require(isinstance(self.gap, SkillGapRecord), "gap must be a SkillGapRecord")

    @property
    def command_id(self) -> str:
        """Return this command's unique identifier.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Command identifier string.
        """
        return self._command_id

    @property
    def issued_at(self) -> datetime:
        """Return the timezone-aware creation timestamp of this command.

        Postconditions:
            Returned datetime is timezone-aware.

        Returns (@return):
            Creation timestamp.
        """
        return self._issued_at

    def describe(self) -> str:
        """Return a summary of the intervention logging command.

        Postconditions:
            Returned string is non-empty.

        Returns (@return):
            Summary string.
        """
        return f"Log skill-gap advice for {self.gap.student_id} on {self.gap.job_id}"

    def execute(self) -> EventLog:
        """Emit an audit ``EventLog`` capturing the advisory intervention.

        Postconditions:
            Returns an ``EventLog`` with ``event_type == 'INTERVENTION_LOGGED'``.

        Returns (@return):
            Immutable audit ``EventLog``.
        """
        log = EventLog(
            event_id=f"EVT-{self.command_id}",
            event_type="INTERVENTION_LOGGED",
            actor_id=self.gap.student_id,
            description=self.gap.advice,
            metadata={
                "command_id": self.command_id,
                "job_id": self.gap.job_id,
                "missing_skills": self.gap.missing_skills,
                "recommended_path": self.gap.recommended_path,
            },
            created_at=utc_now(),
        )
        ensure(log.event_type == "INTERVENTION_LOGGED", "event_type must be INTERVENTION_LOGGED")
        return log


class CommandDispatcher:
    """Synchronous Phase 1 dispatcher executing ``AgentCommand`` batches in order."""

    def dispatch_all(self, commands: Iterable[AgentCommand]) -> Tuple[EventLog, ...]:
        """Execute every command in order and return immutable audit logs.

        Preconditions:
            commands is a non-string iterable containing only ``AgentCommand`` instances.
        Postconditions:
            Returned tuple has exact length equal to the number of input commands and
            contains validated ``EventLog`` records in execution order.

        Args (@param):
            commands: Ordered iterable of agent commands to execute.
        Returns (@return):
            Immutable tuple of emitted ``EventLog`` entries.
        Raises (@throws):
            ContractViolation: If any element is not an ``AgentCommand``.
        """
        require(
            isinstance(commands, Iterable) and not isinstance(commands, (str, bytes)),
            "commands must be an iterable of AgentCommand instances",
        )
        cmd_tuple = tuple(commands)
        for cmd in cmd_tuple:
            require(isinstance(cmd, AgentCommand), "all elements must implement AgentCommand")

        logs = tuple(cmd.execute() for cmd in cmd_tuple)
        ensure(len(logs) == len(cmd_tuple), "each executed command must yield exactly one EventLog")
        return logs
