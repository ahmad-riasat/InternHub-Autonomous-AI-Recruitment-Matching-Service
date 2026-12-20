"""Defensive programming contracts and domain validators for InternHub (Phase 1).

Provides explicit precondition/postcondition enforcement helpers, regex-backed
validators adapted from the InternHub domain schema, and validated core entities
(`StudentProfile` and `InternshipCriteria`).

All public functions and methods document declarative specifications using
Preconditions, Postconditions, Args (@param), Returns (@return), and Raises (@throws).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable, Tuple


REGEX_PATTERNS: dict[str, str] = {
    "name": r"^[A-Za-z][A-Za-z .'-]{1,79}$",
    "email": r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
    "phone": r"^\+?[0-9][0-9\s\-()]{7,19}$",
    "text": r"^[A-Za-z0-9][A-Za-z0-9 .,&'()/_-]{1,119}$",
    "skill": r"^[A-Za-z0-9+#._/\s-]{1,50}$",
    "duration": r"^[1-9][0-9]?\s+(?:Week|Weeks|Month|Months|Year|Years)$",
    "mode": r"^(?:Onsite|Remote|Hybrid)$",
    "object_id": r"^[0-9a-fA-F]{24}$",
}

_VALID_MODES: frozenset[str] = frozenset({"Onsite", "Remote", "Hybrid"})


class ContractViolation(ValueError):
    """Raised when a precondition, postcondition, or domain invariant fails."""


def require(condition: bool, message: str) -> None:
    """Enforce a precondition at runtime.

    Preconditions:
        condition is evaluated as a boolean predicate describing caller obligations.
    Postconditions:
        Returns normally if and only if ``bool(condition)`` is True.

    Args (@param):
        condition: Predicate that must hold prior to or during an operation.
        message: Human-readable explanation of the violated contract.
    Returns (@return):
        None.
    Raises (@throws):
        ContractViolation: If ``condition`` evaluates to False.
    """
    if not condition:
        raise ContractViolation(f"Precondition failed: {message}")


def ensure(condition: bool, message: str) -> None:
    """Enforce a postcondition at runtime.

    Preconditions:
        condition is evaluated as a boolean predicate describing guaranteed outcomes.
    Postconditions:
        Returns normally if and only if ``bool(condition)`` is True.

    Args (@param):
        condition: Predicate that must hold upon completion of an operation.
        message: Human-readable explanation of the violated contract.
    Returns (@return):
        None.
    Raises (@throws):
        ContractViolation: If ``condition`` evaluates to False.
    """
    if not condition:
        raise ContractViolation(f"Postcondition failed: {message}")


def _is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def validate_non_empty_text(value: object, field_name: str, max_length: int = 120) -> str:
    """Validate and strip a non-empty string within length bounds.

    Preconditions:
        max_length is a strict positive integer.
    Postconditions:
        Returned string is stripped, non-empty, and has length <= max_length.

    Args (@param):
        value: Candidate text value.
        field_name: Logical field name for diagnostic messages.
        max_length: Maximum permitted character count (default 120).
    Returns (@return):
        The trimmed non-empty string.
    Raises (@throws):
        ContractViolation: If preconditions or text constraints are violated.
    """
    require(_is_strict_int(max_length) and max_length > 0, "max_length must be a positive int")
    require(isinstance(value, str), f"{field_name} must be a string")
    cleaned = value.strip()
    require(bool(cleaned), f"{field_name} cannot be empty or whitespace")
    require(len(cleaned) <= max_length, f"{field_name} exceeds max length {max_length}")
    ensure(bool(cleaned) and cleaned == cleaned.strip(), "returned text must be trimmed and non-empty")
    return cleaned


def validate_email(value: object) -> str:
    """Validate an email address string.

    Preconditions:
        value is a string matching the canonical email format.
    Postconditions:
        Returned string is trimmed and matches ``REGEX_PATTERNS['email']``.

    Args (@param):
        value: Candidate email address.
    Returns (@return):
        Validated, trimmed email address.
    Raises (@throws):
        ContractViolation: If value is not a syntactically valid email string.
    """
    cleaned = validate_non_empty_text(value, "email", max_length=254)
    require(re.fullmatch(REGEX_PATTERNS["email"], cleaned) is not None, f"Invalid email '{cleaned}'")
    ensure("@" in cleaned, "validated email must contain '@'")
    return cleaned


def validate_phone(value: object) -> str:
    """Validate an international or local telephone number.

    Preconditions:
        value is a string with allowed phone punctuation and 8..15 total digits.
    Postconditions:
        Returned string is trimmed and contains between 8 and 15 ASCII digits inclusive.

    Args (@param):
        value: Candidate phone number string.
    Returns (@return):
        Validated, trimmed phone number string.
    Raises (@throws):
        ContractViolation: If formatting or digit-count constraints fail.
    """
    cleaned = validate_non_empty_text(value, "phone_number", max_length=24)
    require(re.fullmatch(REGEX_PATTERNS["phone"], cleaned) is not None, f"Invalid phone '{cleaned}'")
    digit_count = len(re.sub(r"\D", "", cleaned))
    require(8 <= digit_count <= 15, f"Phone '{cleaned}' must contain 8-15 digits (got {digit_count})")
    ensure(8 <= len(re.sub(r"\D", "", cleaned)) <= 15, "validated phone must have 8-15 digits")
    return cleaned


def validate_cgpa(value: object) -> float:
    """Validate a CGPA value on the 4.00 academic scale without pre-check rounding.

    Note:
        Fixes baseline Bug #1 where values like 4.001 rounded to '4.00' before
        range validation and bypassed the upper bound.

    Preconditions:
        value is a finite real number (not bool, NaN, or Inf) in [0.0, 4.0].
    Postconditions:
        Returned float satisfies ``0.0 <= result <= 4.0`` rounded to 2 decimal places.

    Args (@param):
        value: Candidate CGPA value.
    Returns (@return):
        CGPA rounded to 2 decimal places.
    Raises (@throws):
        ContractViolation: If value is non-numeric, boolean, non-finite, or outside [0.0, 4.0].
    """
    require(_is_finite_number(value), "cgpa must be a finite number (not bool, NaN, or Inf)")
    numeric = float(value)  # type: ignore[arg-type]
    require(0.0 <= numeric <= 4.0, f"cgpa must be within [0.0, 4.0] (got {numeric})")
    result = round(numeric, 2)
    ensure(0.0 <= result <= 4.0, "validated cgpa must lie within [0.0, 4.0]")
    return result


def validate_semester(value: object) -> int:
    """Validate a university semester index.

    Preconditions:
        value is a strict integer (not bool) in [1, 10].
    Postconditions:
        Returned integer satisfies ``1 <= result <= 10``.

    Args (@param):
        value: Candidate semester number.
    Returns (@return):
        Validated semester integer.
    Raises (@throws):
        ContractViolation: If value is not a strict integer or outside [1, 10].
    """
    require(_is_strict_int(value), "semester must be an integer (not bool)")
    sem = int(value)  # type: ignore[arg-type]
    require(1 <= sem <= 10, f"semester must be within [1, 10] (got {sem})")
    ensure(1 <= sem <= 10, "validated semester must lie within [1, 10]")
    return sem


def validate_experience_months(value: object) -> int:
    """Validate prior internship/work experience duration in months.

    Preconditions:
        value is a strict integer (not bool) in [0, 120].
    Postconditions:
        Returned integer satisfies ``0 <= result <= 120``.

    Args (@param):
        value: Candidate experience duration in months.
    Returns (@return):
        Validated experience months.
    Raises (@throws):
        ContractViolation: If value is not a strict integer or outside [0, 120].
    """
    require(_is_strict_int(value), "experience_months must be an integer (not bool)")
    months = int(value)  # type: ignore[arg-type]
    require(0 <= months <= 120, f"experience_months must be within [0, 120] (got {months})")
    ensure(0 <= months <= 120, "validated experience_months must lie within [0, 120]")
    return months


def validate_duration(value: object) -> str:
    """Validate an internship duration descriptor (e.g., '3 Months', '8 Weeks').

    Preconditions:
        value is a non-empty string matching '<positive-int> <Week|Month|Year>(s)'.
    Postconditions:
        Returned string is trimmed and matches ``REGEX_PATTERNS['duration']``.

    Args (@param):
        value: Candidate duration string.
    Returns (@return):
        Validated, trimmed duration string.
    Raises (@throws):
        ContractViolation: If value does not conform to the duration pattern.
    """
    cleaned = validate_non_empty_text(value, "duration", max_length=32)
    require(
        re.fullmatch(REGEX_PATTERNS["duration"], cleaned, flags=re.IGNORECASE) is not None,
        f"Invalid duration '{cleaned}' (expected e.g. '3 Months' or '8 Weeks')",
    )
    ensure(len(cleaned.split()) == 2, "duration must contain quantity and unit")
    return cleaned


def validate_mode(value: object) -> str:
    """Validate and normalize internship work mode.

    Preconditions:
        value is a string matching 'Onsite', 'Remote', or 'Hybrid' (case-insensitive).
    Postconditions:
        Returned string is capitalized and belongs to ``{'Onsite', 'Remote', 'Hybrid'}``.

    Args (@param):
        value: Candidate work mode.
    Returns (@return):
        Canonical capitalized work mode string.
    Raises (@throws):
        ContractViolation: If value is not one of the permitted modes.
    """
    cleaned = validate_non_empty_text(value, "internship_mode", max_length=16)
    require(
        re.fullmatch(REGEX_PATTERNS["mode"], cleaned, flags=re.IGNORECASE) is not None,
        f"internship_mode must be Onsite, Remote, or Hybrid (got '{cleaned}')",
    )
    normalized = cleaned.capitalize()
    ensure(normalized in _VALID_MODES, "normalized mode must be in permitted mode set")
    return normalized


def validate_skill_list(
    skills: object,
    field_name: str = "skills",
    min_count: int = 1,
) -> Tuple[str, ...]:
    """Validate, defensively copy, and case-insensitively deduplicate a sequence of skills.

    Preconditions:
        skills is an iterable of valid skill strings (not a bare str/bytes).
        min_count is a strict non-negative integer.
    Postconditions:
        Returned value is an immutable tuple of unique (case-insensitively) non-empty
        skill strings preserving first-seen order, with length >= min_count.

    Args (@param):
        skills: Iterable of candidate skill names.
        field_name: Logical field name for error reporting.
        min_count: Minimum required number of unique skills (default 1).
    Returns (@return):
        Immutable deduplicated tuple of validated skill strings.
    Raises (@throws):
        ContractViolation: If input is not a proper iterable, contains invalid skills,
            or has fewer than ``min_count`` unique entries.
    """
    require(_is_strict_int(min_count) and min_count >= 0, "min_count must be a non-negative int")
    require(
        isinstance(skills, Iterable) and not isinstance(skills, (str, bytes)),
        f"{field_name} must be a collection of strings, not str/bytes",
    )
    seen: set[str] = set()
    unique: list[str] = []
    for raw in skills:
        cleaned = validate_non_empty_text(raw, f"{field_name} entry", max_length=50)
        require(
            re.fullmatch(REGEX_PATTERNS["skill"], cleaned) is not None,
            f"Invalid skill token '{cleaned}'",
        )
        key = cleaned.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(cleaned)
    require(len(unique) >= min_count, f"{field_name} requires at least {min_count} unique item(s)")
    result = tuple(unique)
    ensure(isinstance(result, tuple) and len(result) >= min_count, "skill list postcondition failed")
    return result


@dataclass(frozen=True)
class StudentProfile:
    """Validated, immutable student eligibility profile for InternHub matching.

    Guarantees that all academic metrics and skill tokens satisfy InternHub's
    domain invariants immediately upon construction.
    """

    student_id: str
    full_name: str
    email: str
    cgpa: float
    semester: int
    experience_months: int
    skills: Tuple[str, ...]

    def __post_init__(self) -> None:
        """Validate all inputs and defensively copy skills into an immutable tuple.

        Preconditions:
            student_id and full_name are non-empty strings; email is syntactically valid;
            cgpa in [0.0, 4.0]; semester in [1, 10]; experience_months in [0, 120];
            skills contains at least one valid skill token.
        Postconditions:
            All attributes are normalized, ``skills`` is an immutable deduplicated tuple,
            and ``self.is_valid()`` holds True.

        Raises (@throws):
            ContractViolation: If any field violates its domain precondition.
        """
        object.__setattr__(self, "student_id", validate_non_empty_text(self.student_id, "student_id", 64))
        name = validate_non_empty_text(self.full_name, "full_name", 80)
        require(re.fullmatch(REGEX_PATTERNS["name"], name) is not None, f"Invalid full_name '{name}'")
        object.__setattr__(self, "full_name", name)
        object.__setattr__(self, "email", validate_email(self.email))
        object.__setattr__(self, "cgpa", validate_cgpa(self.cgpa))
        object.__setattr__(self, "semester", validate_semester(self.semester))
        object.__setattr__(self, "experience_months", validate_experience_months(self.experience_months))
        object.__setattr__(self, "skills", validate_skill_list(self.skills, "skills", min_count=1))
        ensure(self.is_valid(), "constructed StudentProfile must satisfy domain invariants")

    def is_valid(self) -> bool:
        """Check whether this profile satisfies all domain validity constraints.

        Postconditions:
            Returns a boolean indicating structural and range validity without mutating state.

        Returns (@return):
            True if all fields obey InternHub domain constraints, False otherwise.
        """
        return (
            isinstance(self.student_id, str)
            and bool(self.student_id.strip())
            and isinstance(self.full_name, str)
            and bool(self.full_name.strip())
            and "@" in self.email
            and _is_finite_number(self.cgpa)
            and 0.0 <= self.cgpa <= 4.0
            and _is_strict_int(self.semester)
            and 1 <= self.semester <= 10
            and _is_strict_int(self.experience_months)
            and 0 <= self.experience_months <= 120
            and isinstance(self.skills, tuple)
            and len(self.skills) >= 1
        )

    def get_skills(self) -> Tuple[str, ...]:
        """Return an immutable copy of the student's normalized skills.

        Postconditions:
            Returned tuple equals ``self.skills`` and cannot mutate internal state.

        Returns (@return):
            Tuple of validated unique skill names.
        """
        return tuple(self.skills)

    def meets_thresholds(self, criteria: "InternshipCriteria") -> bool:
        """Determine whether this student satisfies an internship's hard eligibility cutoffs.

        Preconditions:
            criteria is a valid ``InternshipCriteria`` instance.
        Postconditions:
            Returns True iff ``cgpa >= criteria.min_cgpa``,
            ``semester >= criteria.target_semester``, and
            ``experience_months >= criteria.min_experience_months``.

        Args (@param):
            criteria: Target internship eligibility thresholds.
        Returns (@return):
            Boolean eligibility verdict.
        Raises (@throws):
            ContractViolation: If ``criteria`` is not an ``InternshipCriteria`` instance.
        """
        require(isinstance(criteria, InternshipCriteria), "criteria must be an InternshipCriteria instance")
        eligible = (
            self.cgpa >= criteria.min_cgpa
            and self.semester >= criteria.target_semester
            and self.experience_months >= criteria.min_experience_months
        )
        ensure(isinstance(eligible, bool), "meets_thresholds must return a boolean")
        return eligible

    def skill_coverage(self, required_skills: Iterable[str]) -> float:
        """Compute case-insensitive fraction of required skills possessed by the student.

        Preconditions:
            required_skills is a non-string iterable of valid skill tokens.
        Postconditions:
            Returns a finite float in ``[0.0, 1.0]``; returns ``1.0`` when
            ``required_skills`` is empty. Duplicate required skills are counted once.

        Args (@param):
            required_skills: Collection of skill names requested by an internship.
        Returns (@return):
            Ratio of unique matched skills to unique required skills, in ``[0.0, 1.0]``.
        Raises (@throws):
            ContractViolation: If ``required_skills`` is malformed.
        """
        unique_required = validate_skill_list(required_skills, "required_skills", min_count=0)
        if not unique_required:
            return 1.0
        have = {s.casefold() for s in self.skills}
        matched = sum(1 for s in unique_required if s.casefold() in have)
        ratio = matched / len(unique_required)
        ensure(0.0 <= ratio <= 1.0, "skill_coverage must lie within [0.0, 1.0]")
        return ratio

    def compute_match_score(self, required_skills: Iterable[str], vector_score: float) -> int:
        """Compute the bounded integer match score combining vector similarity and skill overlap.

        Note:
            Fixes baseline Bug #2 by strictly validating/clamping ``vector_score`` to
            ``[0.0, 1.0]``, deduplicating ``required_skills``, and enforcing ``0 <= score <= 100``.

        Preconditions:
            required_skills is a valid iterable of skill strings.
            vector_score is a finite real number (clamped from [-1.0, 1.0] if negative cosine).
        Postconditions:
            Returned integer satisfies ``0 <= score <= 100``.

        Args (@param):
            required_skills: Skills required by the target internship.
            vector_score: Raw cosine/semantic similarity score in ``[-1.0, 1.0]``.
        Returns (@return):
            Composite match percentage in ``[0, 100]``.
        Raises (@throws):
            ContractViolation: If ``vector_score`` is non-finite or outside ``[-1.0, 1.0]``.
        """
        require(_is_finite_number(vector_score), "vector_score must be a finite number")
        raw_vec = float(vector_score)
        require(-1.0 <= raw_vec <= 1.0, f"vector_score must be in [-1.0, 1.0] (got {raw_vec})")
        clamped_vec = max(0.0, min(1.0, raw_vec))
        coverage = self.skill_coverage(required_skills)
        raw_score = round(clamped_vec * 55.0 + coverage * 45.0)
        score = max(0, min(100, int(raw_score)))
        ensure(_is_strict_int(score) and 0 <= score <= 100, "match score must lie within [0, 100]")
        return score

    def readiness_index(self) -> float:
        """Calculate an overall student internship readiness score in [0.0, 100.0].

        Postconditions:
            Result is a finite float in ``[0.0, 100.0]`` rounded to 2 decimal places,
            combining CGPA (50%), semester maturity (30%), and experience (20%).

        Returns (@return):
            Readiness index between 0.0 and 100.0 inclusive.
        """
        cgpa_part = (self.cgpa / 4.0) * 50.0
        sem_part = (self.semester / 10.0) * 30.0
        exp_part = min(self.experience_months / 24.0, 1.0) * 20.0
        score = round(cgpa_part + sem_part + exp_part, 2)
        ensure(0.0 <= score <= 100.0, "readiness_index must lie within [0.0, 100.0]")
        return score


@dataclass(frozen=True)
class InternshipCriteria:
    """Validated, immutable hard eligibility criteria for an internship role."""

    job_id: str
    title: str
    min_cgpa: float
    target_semester: int
    min_experience_months: int
    required_skills: Tuple[str, ...]
    min_match_score: int = 65

    def __post_init__(self) -> None:
        """Validate all threshold inputs and defensively copy required skills.

        Preconditions:
            job_id and title are non-empty; min_cgpa in [0.0, 4.0];
            target_semester in [1, 10]; min_experience_months in [0, 120];
            required_skills has at least one unique valid skill;
            min_match_score is an integer in [0, 100].
        Postconditions:
            Instance is immutable and satisfies all threshold invariants.

        Raises (@throws):
            ContractViolation: If any field violates its precondition.
        """
        object.__setattr__(self, "job_id", validate_non_empty_text(self.job_id, "job_id", 64))
        object.__setattr__(self, "title", validate_non_empty_text(self.title, "title", 120))
        object.__setattr__(self, "min_cgpa", validate_cgpa(self.min_cgpa))
        object.__setattr__(self, "target_semester", validate_semester(self.target_semester))
        object.__setattr__(
            self,
            "min_experience_months",
            validate_experience_months(self.min_experience_months),
        )
        object.__setattr__(
            self,
            "required_skills",
            validate_skill_list(self.required_skills, "required_skills", min_count=1),
        )
        require(_is_strict_int(self.min_match_score), "min_match_score must be an integer (not bool)")
        require(0 <= self.min_match_score <= 100, "min_match_score must be in [0, 100]")
        ensure(len(self.required_skills) >= 1, "criteria must require at least one skill")

    def get_required_skills(self) -> Tuple[str, ...]:
        """Return an immutable copy of the required skills tuple.

        Postconditions:
            Returned tuple matches ``self.required_skills``.

        Returns (@return):
            Immutable tuple of required skill strings.
        """
        return tuple(self.required_skills)
