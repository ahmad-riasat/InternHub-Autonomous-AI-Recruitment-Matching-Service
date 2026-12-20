"""Strictly immutable Data Transfer Objects (DTOs) for InternHub (Phase 1).

All DTOs use ``@dataclass(frozen=True)`` together with deep defensive copying on
construction and immutable return values from getters. Mutable caller-supplied
lists, sets, or dicts can never mutate an already-constructed record.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Tuple

from .contracts import (
    ContractViolation,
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

_ALLOWED_STATUSES: frozenset[str] = frozenset({"OPEN", "CLOSED", "PAUSED"})


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp.

    Preconditions:
        None.
    Postconditions:
        Returned datetime has ``tzinfo == timezone.utc``.

    Args (@param):
        None.
    Returns (@return):
        Current UTC ``datetime``.
    """
    now = datetime.now(timezone.utc)
    ensure(now.tzinfo is timezone.utc, "timestamp must be timezone-aware UTC")
    return now


def _require_aware_datetime(value: object, field_name: str) -> datetime:
    require(isinstance(value, datetime), f"{field_name} must be a datetime instance")
    dt: datetime = value  # type: ignore[assignment]
    require(dt.tzinfo is not None and dt.utcoffset() is not None, f"{field_name} must be timezone-aware")
    return dt


def _freeze_value(value: Any) -> Any:
    """Recursively convert mutable containers into immutable equivalents."""
    if isinstance(value, Mapping):
        return MappingProxyType({str(k): _freeze_value(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze_value(item) for item in value)
    return value


def _copy_embedding(embedding: Iterable[float]) -> Tuple[float, ...]:
    require(
        isinstance(embedding, Iterable) and not isinstance(embedding, (str, bytes)),
        "embedding must be an iterable of finite numbers",
    )
    copied: list[float] = []
    for item in embedding:
        require(
            isinstance(item, (int, float))
            and not isinstance(item, bool)
            and math.isfinite(float(item)),
            "embedding elements must be finite real numbers",
        )
        copied.append(float(item))
    result = tuple(copied)
    ensure(isinstance(result, tuple), "embedding must be stored as an immutable tuple")
    return result


def _copy_strings(values: Iterable[str], field_name: str) -> Tuple[str, ...]:
    require(
        isinstance(values, Iterable) and not isinstance(values, (str, bytes)),
        f"{field_name} must be an iterable of strings",
    )
    return tuple(validate_non_empty_text(item, f"{field_name} item", 300) for item in values)


@dataclass(frozen=True)
class TelemetryRecord:
    """Generic immutable telemetry snapshot captured from any InternHub actor/sensor.

    Demonstrates strict immutability and deep defensive copying for mapping metrics
    and tag collections.
    """

    record_id: str
    source_id: str
    telemetry_type: str
    metrics: Mapping[str, Any]
    tags: Tuple[str, ...]
    recorded_at: datetime

    def __post_init__(self) -> None:
        """Validate and deeply freeze all mutable inputs.

        Preconditions:
            record_id, source_id, and telemetry_type are non-empty strings;
            metrics is a mapping; tags is an iterable of non-empty strings;
            recorded_at is a timezone-aware datetime.
        Postconditions:
            ``metrics`` is stored as a read-only ``MappingProxyType`` with recursively
            frozen values; ``tags`` is stored as an immutable tuple.

        Raises (@throws):
            ContractViolation: If any field fails validation.
        """
        object.__setattr__(self, "record_id", validate_non_empty_text(self.record_id, "record_id", 64))
        object.__setattr__(self, "source_id", validate_non_empty_text(self.source_id, "source_id", 64))
        object.__setattr__(
            self,
            "telemetry_type",
            validate_non_empty_text(self.telemetry_type, "telemetry_type", 64),
        )
        require(isinstance(self.metrics, Mapping), "metrics must be a mapping")
        frozen_metrics = _freeze_value(self.metrics)
        object.__setattr__(self, "metrics", frozen_metrics)
        object.__setattr__(self, "tags", _copy_strings(self.tags, "tags"))
        object.__setattr__(self, "recorded_at", _require_aware_datetime(self.recorded_at, "recorded_at"))
        ensure(isinstance(self.metrics, MappingProxyType), "metrics must be read-only")
        ensure(isinstance(self.tags, tuple), "tags must be immutable tuple")

    def get_metrics(self) -> Mapping[str, Any]:
        """Return a fresh read-only view of the telemetry metrics.

        Postconditions:
            Caller cannot mutate internal state through the returned mapping.

        Returns (@return):
            Read-only mapping copy of metrics.
        """
        return _freeze_value(self.metrics)

    def get_tags(self) -> Tuple[str, ...]:
        """Return an immutable copy of the record tags.

        Returns (@return):
            Tuple of tag strings.
        """
        return tuple(self.tags)


@dataclass(frozen=True)
class EventLog:
    """Immutable audit log entry recording an agent or command action."""

    event_id: str
    event_type: str
    actor_id: str
    description: str
    metadata: Mapping[str, Any]
    created_at: datetime

    def __post_init__(self) -> None:
        """Validate fields and deeply freeze metadata.

        Preconditions:
            event_id, event_type, actor_id, and description are non-empty strings;
            metadata is a mapping; created_at is a timezone-aware datetime.
        Postconditions:
            ``metadata`` is an immutable read-only ``MappingProxyType``.

        Raises (@throws):
            ContractViolation: If any precondition fails.
        """
        object.__setattr__(self, "event_id", validate_non_empty_text(self.event_id, "event_id", 64))
        object.__setattr__(self, "event_type", validate_non_empty_text(self.event_type, "event_type", 64))
        object.__setattr__(self, "actor_id", validate_non_empty_text(self.actor_id, "actor_id", 64))
        object.__setattr__(self, "description", validate_non_empty_text(self.description, "description", 500))
        require(isinstance(self.metadata, Mapping), "metadata must be a mapping")
        object.__setattr__(self, "metadata", _freeze_value(self.metadata))
        object.__setattr__(self, "created_at", _require_aware_datetime(self.created_at, "created_at"))
        ensure(isinstance(self.metadata, MappingProxyType), "metadata must be read-only")

    def get_metadata(self) -> Mapping[str, Any]:
        """Return a fresh read-only view of the event metadata.

        Returns (@return):
            Read-only mapping copy of event metadata.
        """
        return _freeze_value(self.metadata)


@dataclass(frozen=True)
class ResumeTelemetry:
    """Immutable snapshot of a parsed student resume extracted by InternHub."""

    student_id: str
    name: str
    email: str
    phone_number: str
    institute: str
    education: str
    cgpa: float
    semester: int
    experience_months: int
    skills: Tuple[str, ...]
    projects: Tuple[str, ...] = ()
    embedding: Tuple[float, ...] = ()
    captured_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        """Validate all resume attributes and defensively copy collections.

        Preconditions:
            All identity, academic, contact, and skill attributes meet InternHub rules.
        Postconditions:
            ``skills``, ``projects``, and ``embedding`` are stored as immutable tuples.

        Raises (@throws):
            ContractViolation: If any resume constraint is violated.
        """
        object.__setattr__(self, "student_id", validate_non_empty_text(self.student_id, "student_id", 64))
        object.__setattr__(self, "name", validate_non_empty_text(self.name, "name", 80))
        object.__setattr__(self, "email", validate_email(self.email))
        object.__setattr__(self, "phone_number", validate_phone(self.phone_number))
        object.__setattr__(self, "institute", validate_non_empty_text(self.institute, "institute", 120))
        object.__setattr__(self, "education", validate_non_empty_text(self.education, "education", 120))
        object.__setattr__(self, "cgpa", validate_cgpa(self.cgpa))
        object.__setattr__(self, "semester", validate_semester(self.semester))
        object.__setattr__(self, "experience_months", validate_experience_months(self.experience_months))
        object.__setattr__(self, "skills", validate_skill_list(self.skills, "skills", min_count=1))
        object.__setattr__(self, "projects", _copy_strings(self.projects, "projects"))
        object.__setattr__(self, "embedding", _copy_embedding(self.embedding))
        object.__setattr__(self, "captured_at", _require_aware_datetime(self.captured_at, "captured_at"))
        ensure(isinstance(self.skills, tuple) and isinstance(self.embedding, tuple), "collections must be tuples")

    def get_skills(self) -> Tuple[str, ...]:
        """Return an immutable copy of the student's skill tuple.

        Returns (@return):
            Tuple of validated skill names.
        """
        return tuple(self.skills)

    def get_projects(self) -> Tuple[str, ...]:
        """Return an immutable copy of the student's project list.

        Returns (@return):
            Tuple of project descriptions.
        """
        return tuple(self.projects)

    def get_embedding(self) -> Tuple[float, ...]:
        """Return an immutable copy of the feature embedding vector.

        Returns (@return):
            Tuple of finite float components.
        """
        return tuple(self.embedding)


@dataclass(frozen=True)
class InternshipRecord:
    """Immutable snapshot of a published internship listing in InternHub."""

    job_id: str
    company_id: str
    company_name: str
    title: str
    description: str
    duration: str
    internship_mode: str
    required_skills: Tuple[str, ...]
    min_cgpa: float
    target_semester: int
    min_experience_months: int
    stipend: float
    status: str = "OPEN"
    embedding: Tuple[float, ...] = ()
    created_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        """Validate all listing fields and defensively copy mutable collections.

        Preconditions:
            stipend is finite and non-negative; status is OPEN/CLOSED/PAUSED;
            all text, mode, duration, academic thresholds, and skills are valid.
        Postconditions:
            ``required_skills`` and ``embedding`` are immutable tuples; ``status`` is uppercase.

        Raises (@throws):
            ContractViolation: If any listing invariant is violated.
        """
        object.__setattr__(self, "job_id", validate_non_empty_text(self.job_id, "job_id", 64))
        object.__setattr__(self, "company_id", validate_non_empty_text(self.company_id, "company_id", 64))
        object.__setattr__(self, "company_name", validate_non_empty_text(self.company_name, "company_name", 120))
        object.__setattr__(self, "title", validate_non_empty_text(self.title, "title", 120))
        object.__setattr__(self, "description", validate_non_empty_text(self.description, "description", 3000))
        require(len(self.description) >= 5, "description must be at least 5 characters")
        object.__setattr__(self, "duration", validate_duration(self.duration))
        object.__setattr__(self, "internship_mode", validate_mode(self.internship_mode))
        object.__setattr__(
            self,
            "required_skills",
            validate_skill_list(self.required_skills, "required_skills", min_count=1),
        )
        object.__setattr__(self, "min_cgpa", validate_cgpa(self.min_cgpa))
        object.__setattr__(self, "target_semester", validate_semester(self.target_semester))
        object.__setattr__(
            self,
            "min_experience_months",
            validate_experience_months(self.min_experience_months),
        )
        require(
            isinstance(self.stipend, (int, float))
            and not isinstance(self.stipend, bool)
            and math.isfinite(float(self.stipend)),
            "stipend must be a finite number",
        )
        stipend_val = round(float(self.stipend), 2)
        require(stipend_val >= 0.0, "stipend cannot be negative")
        object.__setattr__(self, "stipend", stipend_val)
        status_norm = validate_non_empty_text(self.status, "status", 16).upper()
        require(status_norm in _ALLOWED_STATUSES, f"status must be one of {sorted(_ALLOWED_STATUSES)}")
        object.__setattr__(self, "status", status_norm)
        object.__setattr__(self, "embedding", _copy_embedding(self.embedding))
        object.__setattr__(self, "created_at", _require_aware_datetime(self.created_at, "created_at"))
        ensure(self.status in _ALLOWED_STATUSES, "normalized status must be valid")

    def get_required_skills(self) -> Tuple[str, ...]:
        """Return an immutable copy of the required skills tuple.

        Returns (@return):
            Tuple of validated unique skill names.
        """
        return tuple(self.required_skills)

    def get_embedding(self) -> Tuple[float, ...]:
        """Return an immutable copy of the listing embedding vector.

        Returns (@return):
            Tuple of finite float components.
        """
        return tuple(self.embedding)


@dataclass(frozen=True)
class MatchResultRecord:
    """Immutable outcome of evaluating a student profile against an internship."""

    student_id: str
    job_id: str
    match_score: int
    vector_score: float
    skill_score: float
    matched_skills: Tuple[str, ...]
    missing_skills: Tuple[str, ...]
    eligible: bool
    reason: str
    evaluated_at: datetime

    def __post_init__(self) -> None:
        """Validate score bounds and freeze skill tuples.

        Preconditions:
            match_score is an integer in [0, 100]; vector_score and skill_score are
            finite floats in [0.0, 1.0]; eligible is bool; reason is non-empty.
        Postconditions:
            All skill collections are immutable tuples and numeric bounds hold.

        Raises (@throws):
            ContractViolation: If any score or type constraint fails.
        """
        object.__setattr__(self, "student_id", validate_non_empty_text(self.student_id, "student_id", 64))
        object.__setattr__(self, "job_id", validate_non_empty_text(self.job_id, "job_id", 64))
        require(
            isinstance(self.match_score, int) and not isinstance(self.match_score, bool),
            "match_score must be an integer",
        )
        require(0 <= self.match_score <= 100, "match_score must be in [0, 100]")
        for name, val in (("vector_score", self.vector_score), ("skill_score", self.skill_score)):
            require(
                isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val)),
                f"{name} must be a finite number",
            )
            require(0.0 <= float(val) <= 1.0, f"{name} must be in [0.0, 1.0]")
            object.__setattr__(self, name, round(float(val), 4))
        object.__setattr__(self, "matched_skills", _copy_strings(self.matched_skills, "matched_skills"))
        object.__setattr__(self, "missing_skills", _copy_strings(self.missing_skills, "missing_skills"))
        require(isinstance(self.eligible, bool), "eligible must be a boolean")
        object.__setattr__(self, "reason", validate_non_empty_text(self.reason, "reason", 500))
        object.__setattr__(self, "evaluated_at", _require_aware_datetime(self.evaluated_at, "evaluated_at"))
        ensure(0 <= self.match_score <= 100, "match_score postcondition failed")

    def get_matched_skills(self) -> Tuple[str, ...]:
        """Return an immutable copy of matched skills.

        Postconditions:
            Returned tuple equals ``self.matched_skills`` and cannot mutate internal state.

        Returns (@return):
            Tuple of matched skill strings.
        """
        return tuple(self.matched_skills)

    def get_missing_skills(self) -> Tuple[str, ...]:
        """Return an immutable copy of missing skills.

        Postconditions:
            Returned tuple equals ``self.missing_skills`` and cannot mutate internal state.

        Returns (@return):
            Tuple of missing skill strings.
        """
        return tuple(self.missing_skills)


@dataclass(frozen=True)
class SkillGapRecord:
    """Immutable recommendation describing missing skills and learning path."""

    student_id: str
    job_id: str
    missing_skills: Tuple[str, ...]
    recommended_path: Tuple[str, ...]
    advice: str
    created_at: datetime

    def __post_init__(self) -> None:
        """Validate text fields and freeze all tuple collections."""
        object.__setattr__(self, "student_id", validate_non_empty_text(self.student_id, "student_id", 64))
        object.__setattr__(self, "job_id", validate_non_empty_text(self.job_id, "job_id", 64))
        object.__setattr__(self, "missing_skills", _copy_strings(self.missing_skills, "missing_skills"))
        object.__setattr__(self, "recommended_path", _copy_strings(self.recommended_path, "recommended_path"))
        object.__setattr__(self, "advice", validate_non_empty_text(self.advice, "advice", 600))
        object.__setattr__(self, "created_at", _require_aware_datetime(self.created_at, "created_at"))
        ensure(isinstance(self.recommended_path, tuple), "recommended_path must be immutable tuple")

    def get_recommended_path(self) -> Tuple[str, ...]:
        """Return an immutable copy of the recommended skill-learning sequence.

        Postconditions:
            Returned tuple equals ``self.recommended_path`` and cannot mutate internal state.

        Returns (@return):
            Tuple of ordered skill names.
        """
        return tuple(self.recommended_path)
