"""
Phase 2 Abstract Data Types (ADTs) for InternHub.

Contains:
  - CandidateProfile (immutable) : verified student resume profile
  - InternshipSpec   (immutable) : company internship listing specification
  - MatchRecord      (immutable) : verified student-to-internship match result
  - RecruitmentPool  (mutable)   : central registry of candidates, internships & matches

Each ADT documents:
  1. Abstraction Function (AF)
  2. Representation Invariant (RI)
  3. Safety from Rep Exposure argument
And validates its RI using a private `_check_rep()` called via
`assert self._check_rep()` at constructor exit and at entry/exit of public methods.
"""

import re
from copy import deepcopy
from typing import Any, Dict, List, Optional, Sequence, Tuple

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_VALID_MODES = frozenset({"Onsite", "Remote", "Hybrid"})
_VALID_STATUSES = frozenset({"OPEN", "CLOSED"})


def _clean_non_empty_str(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value.strip()


def _copy_string_tuple(items: Sequence[str], field_name: str, require_non_empty: bool = False) -> Tuple[str, ...]:
    if items is None or isinstance(items, (str, bytes)):
        raise ValueError(f"{field_name} must be a collection of strings.")
    cleaned = tuple(str(x).strip() for x in items if str(x).strip())
    if require_non_empty and not cleaned:
        raise ValueError(f"{field_name} must contain at least one item.")
    return cleaned


class CandidateProfile:
    """
    Immutable ADT representing a verified student candidate profile.

    Abstraction Function (AF):
        AF(self) = A student candidate uniquely identified by `student_id`,
        with personal details (`name`, `email`, `phone_number`), academic record
        (`institute`, `education`, `cgpa`, `semester`), `experience_months`,
        verified skill set (`skills`), and listed `projects`.

    Representation Invariant (RI):
        - _student_id, _name, _email, _phone_number, _institute, _education
          are non-empty stripped strings
        - _email matches a basic email format
        - _cgpa is a float/int in [0.00, 4.00]
        - _semester is an int (not bool) in [1, 10]
        - _experience_months is an int (not bool) in [0, 120]
        - _skills is a non-empty tuple of non-empty stripped strings
        - _projects is a tuple of non-empty stripped strings

    Safety from Rep Exposure:
        - All fields are private (`_attr`) and set only during `__init__`.
        - Incoming collections (`skills`, `projects`) are defensively copied
          into immutable `tuple`s, so later caller edits cannot affect this ADT.
        - All getters are read-only `@property` methods returning immutable
          primitives or `tuple`s; `to_dict()` returns a fresh dict copy.
        - `__setattr__` and `__delattr__` block mutation after initialization.
    """

    def __init__(
        self,
        student_id: str,
        name: str,
        email: str,
        phone_number: str,
        institute: str,
        education: str,
        cgpa: float,
        semester: int,
        skills: Sequence[str],
        experience_months: int = 0,
        projects: Optional[Sequence[str]] = None,
    ) -> None:
        # Validate caller inputs (preconditions -> ValueError)
        sid = _clean_non_empty_str(student_id, "student_id")
        clean_name = _clean_non_empty_str(name, "name")
        clean_email = _clean_non_empty_str(email, "email")
        if not _EMAIL_RE.match(clean_email):
            raise ValueError(f"Invalid email format: '{clean_email}'.")
        clean_phone = _clean_non_empty_str(phone_number, "phone_number")
        clean_inst = _clean_non_empty_str(institute, "institute")
        clean_edu = _clean_non_empty_str(education, "education")

        if isinstance(cgpa, bool) or not isinstance(cgpa, (int, float)):
            raise ValueError("cgpa must be a number between 0.00 and 4.00.")
        clean_cgpa = round(float(cgpa), 2)
        if not (0.0 <= clean_cgpa <= 4.0):
            raise ValueError(f"cgpa must be in [0.00, 4.00], got {clean_cgpa}.")

        if isinstance(semester, bool) or not isinstance(semester, int) or not (1 <= semester <= 10):
            raise ValueError(f"semester must be an integer in [1, 10], got {semester}.")

        if (
            isinstance(experience_months, bool)
            or not isinstance(experience_months, int)
            or not (0 <= experience_months <= 120)
        ):
            raise ValueError(f"experience_months must be an integer in [0, 120], got {experience_months}.")

        skill_tuple = _copy_string_tuple(skills, "skills", require_non_empty=True)
        proj_tuple = _copy_string_tuple(projects or (), "projects", require_non_empty=False)

        object.__setattr__(self, "_student_id", sid)
        object.__setattr__(self, "_name", clean_name)
        object.__setattr__(self, "_email", clean_email)
        object.__setattr__(self, "_phone_number", clean_phone)
        object.__setattr__(self, "_institute", clean_inst)
        object.__setattr__(self, "_education", clean_edu)
        object.__setattr__(self, "_cgpa", clean_cgpa)
        object.__setattr__(self, "_semester", semester)
        object.__setattr__(self, "_experience_months", experience_months)
        object.__setattr__(self, "_skills", skill_tuple)
        object.__setattr__(self, "_projects", proj_tuple)
        object.__setattr__(self, "_frozen", True)
        assert self._check_rep()

    def __setattr__(self, name: str, value: Any) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("CandidateProfile is immutable and cannot be modified.")
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("CandidateProfile is immutable and attributes cannot be deleted.")
        object.__delattr__(self, name)

    def _check_rep(self) -> bool:
        for val in (
            self._student_id,
            self._name,
            self._email,
            self._phone_number,
            self._institute,
            self._education,
        ):
            assert isinstance(val, str) and bool(val.strip()), "Candidate string field must be non-empty"
        assert _EMAIL_RE.match(self._email), f"Invalid email in rep: {self._email}"
        assert isinstance(self._cgpa, float) and 0.0 <= self._cgpa <= 4.0, f"Invalid cgpa in rep: {self._cgpa}"
        assert isinstance(self._semester, int) and not isinstance(self._semester, bool) and 1 <= self._semester <= 10
        assert (
            isinstance(self._experience_months, int)
            and not isinstance(self._experience_months, bool)
            and 0 <= self._experience_months <= 120
        )
        assert isinstance(self._skills, tuple) and len(self._skills) >= 1
        assert all(isinstance(s, str) and bool(s.strip()) for s in self._skills)
        assert isinstance(self._projects, tuple)
        assert all(isinstance(p, str) and bool(p.strip()) for p in self._projects)
        return True

    @property
    def student_id(self) -> str:
        assert self._check_rep()
        res = self._student_id
        assert self._check_rep()
        return res

    @property
    def name(self) -> str:
        assert self._check_rep()
        return self._name

    @property
    def email(self) -> str:
        assert self._check_rep()
        return self._email

    @property
    def phone_number(self) -> str:
        assert self._check_rep()
        return self._phone_number

    @property
    def institute(self) -> str:
        assert self._check_rep()
        return self._institute

    @property
    def education(self) -> str:
        assert self._check_rep()
        return self._education

    @property
    def cgpa(self) -> float:
        assert self._check_rep()
        return self._cgpa

    @property
    def semester(self) -> int:
        assert self._check_rep()
        return self._semester

    @property
    def experience_months(self) -> int:
        assert self._check_rep()
        return self._experience_months

    @property
    def skills(self) -> Tuple[str, ...]:
        assert self._check_rep()
        res = self._skills
        assert self._check_rep()
        return res

    @property
    def projects(self) -> Tuple[str, ...]:
        assert self._check_rep()
        res = self._projects
        assert self._check_rep()
        return res

    def has_skill(self, skill: str) -> bool:
        """Returns True if candidate has the skill (case-insensitive)."""
        assert self._check_rep()
        target = (skill or "").strip().lower()
        result = any(s.lower() == target for s in self._skills)
        assert self._check_rep()
        return result

    def to_dict(self) -> Dict[str, Any]:
        """Returns a fresh defensive dictionary copy compatible with the agent."""
        assert self._check_rep()
        out = {
            "student_id": self._student_id,
            "name": self._name,
            "email": self._email,
            "phone_number": self._phone_number,
            "institute": self._institute,
            "education": self._education,
            "cgpa": self._cgpa,
            "semester": self._semester,
            "experience_months": self._experience_months,
            "skills": list(self._skills),
            "projects": list(self._projects),
        }
        assert self._check_rep()
        return out

    def __repr__(self) -> str:
        return (
            f"CandidateProfile(student_id={self._student_id!r}, name={self._name!r}, "
            f"cgpa={self._cgpa}, semester={self._semester})"
        )


class InternshipSpec:
    """
    Immutable ADT representing an internship posting and its eligibility rules.

    Abstraction Function (AF):
        AF(self) = An internship listing `job_id` offered by `company_name`
        for role `title` (`duration`, `internship_mode`, `stipend`), requiring
        `required_skills`, `min_cgpa`, `target_semester`, `min_experience_months`,
        an optional `dsl_policy`, and lifecycle `status` ("OPEN" or "CLOSED").

    Representation Invariant (RI):
        - _job_id, _company_name, _title, _description, _duration are non-empty strings
        - _internship_mode in {"Onsite", "Remote", "Hybrid"}
        - _status in {"OPEN", "CLOSED"}
        - _required_skills is a non-empty tuple of non-empty strings
        - _min_cgpa is a float in [0.00, 4.00]
        - _target_semester is an int (not bool) in [1, 10]
        - _min_experience_months is an int (not bool) in [0, 120]
        - _stipend is a float >= 0.0
        - _dsl_policy is a str

    Safety from Rep Exposure:
        - All fields are private and frozen via `__setattr__`/`__delattr__`.
        - `required_skills` is copied into an immutable `tuple`.
        - `with_status()` returns a new instance instead of mutating `self`.
        - `to_dict()` returns a fresh dict copy with a fresh `list` for skills.
    """

    def __init__(
        self,
        job_id: str,
        company_name: str,
        title: str,
        description: str,
        duration: str,
        internship_mode: str,
        required_skills: Sequence[str],
        min_cgpa: float,
        target_semester: int,
        min_experience_months: int = 0,
        stipend: float = 0.0,
        status: str = "OPEN",
        dsl_policy: str = "",
    ) -> None:
        jid = _clean_non_empty_str(job_id, "job_id")
        cname = _clean_non_empty_str(company_name, "company_name")
        clean_title = _clean_non_empty_str(title, "title")
        clean_desc = _clean_non_empty_str(description, "description")
        clean_dur = _clean_non_empty_str(duration, "duration")

        clean_mode = _clean_non_empty_str(internship_mode, "internship_mode").capitalize()
        if clean_mode not in _VALID_MODES:
            raise ValueError(f"internship_mode must be one of {sorted(_VALID_MODES)}, got '{internship_mode}'.")

        clean_status = _clean_non_empty_str(status, "status").upper()
        if clean_status not in _VALID_STATUSES:
            raise ValueError(f"status must be 'OPEN' or 'CLOSED', got '{status}'.")

        if isinstance(min_cgpa, bool) or not isinstance(min_cgpa, (int, float)):
            raise ValueError("min_cgpa must be a number in [0.00, 4.00].")
        clean_cgpa = round(float(min_cgpa), 2)
        if not (0.0 <= clean_cgpa <= 4.0):
            raise ValueError(f"min_cgpa must be in [0.00, 4.00], got {clean_cgpa}.")

        if (
            isinstance(target_semester, bool)
            or not isinstance(target_semester, int)
            or not (1 <= target_semester <= 10)
        ):
            raise ValueError(f"target_semester must be in [1, 10], got {target_semester}.")

        if (
            isinstance(min_experience_months, bool)
            or not isinstance(min_experience_months, int)
            or not (0 <= min_experience_months <= 120)
        ):
            raise ValueError(f"min_experience_months must be in [0, 120], got {min_experience_months}.")

        if isinstance(stipend, bool) or not isinstance(stipend, (int, float)) or float(stipend) < 0.0:
            raise ValueError(f"stipend must be >= 0, got {stipend}.")

        req_skills = _copy_string_tuple(required_skills, "required_skills", require_non_empty=True)
        policy = "" if dsl_policy is None else str(dsl_policy).strip()

        object.__setattr__(self, "_job_id", jid)
        object.__setattr__(self, "_company_name", cname)
        object.__setattr__(self, "_title", clean_title)
        object.__setattr__(self, "_description", clean_desc)
        object.__setattr__(self, "_duration", clean_dur)
        object.__setattr__(self, "_internship_mode", clean_mode)
        object.__setattr__(self, "_required_skills", req_skills)
        object.__setattr__(self, "_min_cgpa", clean_cgpa)
        object.__setattr__(self, "_target_semester", target_semester)
        object.__setattr__(self, "_min_experience_months", min_experience_months)
        object.__setattr__(self, "_stipend", round(float(stipend), 2))
        object.__setattr__(self, "_status", clean_status)
        object.__setattr__(self, "_dsl_policy", policy)
        object.__setattr__(self, "_frozen", True)
        assert self._check_rep()

    def __setattr__(self, name: str, value: Any) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("InternshipSpec is immutable and cannot be modified.")
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("InternshipSpec is immutable and attributes cannot be deleted.")
        object.__delattr__(self, name)

    def _check_rep(self) -> bool:
        for val in (self._job_id, self._company_name, self._title, self._description, self._duration):
            assert isinstance(val, str) and bool(val.strip())
        assert self._internship_mode in _VALID_MODES
        assert self._status in _VALID_STATUSES
        assert isinstance(self._required_skills, tuple) and len(self._required_skills) >= 1
        assert all(isinstance(s, str) and bool(s.strip()) for s in self._required_skills)
        assert isinstance(self._min_cgpa, float) and 0.0 <= self._min_cgpa <= 4.0
        assert (
            isinstance(self._target_semester, int)
            and not isinstance(self._target_semester, bool)
            and 1 <= self._target_semester <= 10
        )
        assert (
            isinstance(self._min_experience_months, int)
            and not isinstance(self._min_experience_months, bool)
            and 0 <= self._min_experience_months <= 120
        )
        assert isinstance(self._stipend, float) and self._stipend >= 0.0
        assert isinstance(self._dsl_policy, str)
        return True

    @property
    def job_id(self) -> str:
        assert self._check_rep()
        return self._job_id

    @property
    def company_name(self) -> str:
        assert self._check_rep()
        return self._company_name

    @property
    def title(self) -> str:
        assert self._check_rep()
        return self._title

    @property
    def description(self) -> str:
        assert self._check_rep()
        return self._description

    @property
    def duration(self) -> str:
        assert self._check_rep()
        return self._duration

    @property
    def internship_mode(self) -> str:
        assert self._check_rep()
        return self._internship_mode

    @property
    def required_skills(self) -> Tuple[str, ...]:
        assert self._check_rep()
        return self._required_skills

    @property
    def min_cgpa(self) -> float:
        assert self._check_rep()
        return self._min_cgpa

    @property
    def target_semester(self) -> int:
        assert self._check_rep()
        return self._target_semester

    @property
    def min_experience_months(self) -> int:
        assert self._check_rep()
        return self._min_experience_months

    @property
    def stipend(self) -> float:
        assert self._check_rep()
        return self._stipend

    @property
    def status(self) -> str:
        assert self._check_rep()
        return self._status

    @property
    def dsl_policy(self) -> str:
        assert self._check_rep()
        return self._dsl_policy

    def with_status(self, new_status: str) -> "InternshipSpec":
        """Returns a new InternshipSpec with the updated status ('OPEN' or 'CLOSED')."""
        assert self._check_rep()
        updated = InternshipSpec(
            job_id=self._job_id,
            company_name=self._company_name,
            title=self._title,
            description=self._description,
            duration=self._duration,
            internship_mode=self._internship_mode,
            required_skills=self._required_skills,
            min_cgpa=self._min_cgpa,
            target_semester=self._target_semester,
            min_experience_months=self._min_experience_months,
            stipend=self._stipend,
            status=new_status,
            dsl_policy=self._dsl_policy,
        )
        assert self._check_rep()
        return updated

    def to_dict(self) -> Dict[str, Any]:
        """Returns a fresh defensive dictionary copy."""
        assert self._check_rep()
        return {
            "job_id": self._job_id,
            "company_name": self._company_name,
            "title": self._title,
            "description": self._description,
            "duration": self._duration,
            "internship_mode": self._internship_mode,
            "required_skills": list(self._required_skills),
            "min_cgpa": self._min_cgpa,
            "target_semester": self._target_semester,
            "min_experience_months": self._min_experience_months,
            "stipend": self._stipend,
            "status": self._status,
            "dsl_policy": self._dsl_policy,
        }

    def __repr__(self) -> str:
        return f"InternshipSpec(job_id={self._job_id!r}, title={self._title!r}, status={self._status!r})"


class MatchRecord:
    """
    Immutable ADT representing a verified match between a student and an internship.

    Abstraction Function (AF):
        AF(self) = A verified match pairing candidate `student_id` with
        internship `job_id`, scored `match_score` (0..100), with
        `matched_skills`, `missing_skills`, and an explanation `reason`.

    Representation Invariant (RI):
        - _student_id, _job_id, _reason are non-empty strings
        - _match_score is an int (not bool) in [0, 100]
        - _matched_skills and _missing_skills are tuples of non-empty strings

    Safety from Rep Exposure:
        - Private attributes, frozen after `__init__`.
        - Skill lists are copied into immutable `tuple`s.
    """

    def __init__(
        self,
        student_id: str,
        job_id: str,
        match_score: int,
        matched_skills: Sequence[str],
        missing_skills: Optional[Sequence[str]] = None,
        reason: str = "Verified match.",
    ) -> None:
        sid = _clean_non_empty_str(student_id, "student_id")
        jid = _clean_non_empty_str(job_id, "job_id")
        clean_reason = _clean_non_empty_str(reason, "reason")

        if isinstance(match_score, bool) or not isinstance(match_score, int) or not (0 <= match_score <= 100):
            raise ValueError(f"match_score must be an integer in [0, 100], got {match_score}.")

        matched = _copy_string_tuple(matched_skills, "matched_skills", require_non_empty=False)
        missing = _copy_string_tuple(missing_skills or (), "missing_skills", require_non_empty=False)

        object.__setattr__(self, "_student_id", sid)
        object.__setattr__(self, "_job_id", jid)
        object.__setattr__(self, "_match_score", match_score)
        object.__setattr__(self, "_matched_skills", matched)
        object.__setattr__(self, "_missing_skills", missing)
        object.__setattr__(self, "_reason", clean_reason)
        object.__setattr__(self, "_frozen", True)
        assert self._check_rep()

    def __setattr__(self, name: str, value: Any) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("MatchRecord is immutable and cannot be modified.")
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError("MatchRecord is immutable and attributes cannot be deleted.")
        object.__delattr__(self, name)

    def _check_rep(self) -> bool:
        assert isinstance(self._student_id, str) and bool(self._student_id.strip())
        assert isinstance(self._job_id, str) and bool(self._job_id.strip())
        assert isinstance(self._reason, str) and bool(self._reason.strip())
        assert (
            isinstance(self._match_score, int)
            and not isinstance(self._match_score, bool)
            and 0 <= self._match_score <= 100
        )
        assert isinstance(self._matched_skills, tuple)
        assert all(isinstance(s, str) and bool(s.strip()) for s in self._matched_skills)
        assert isinstance(self._missing_skills, tuple)
        assert all(isinstance(s, str) and bool(s.strip()) for s in self._missing_skills)
        return True

    @property
    def student_id(self) -> str:
        assert self._check_rep()
        return self._student_id

    @property
    def job_id(self) -> str:
        assert self._check_rep()
        return self._job_id

    @property
    def match_score(self) -> int:
        assert self._check_rep()
        return self._match_score

    @property
    def matched_skills(self) -> Tuple[str, ...]:
        assert self._check_rep()
        return self._matched_skills

    @property
    def missing_skills(self) -> Tuple[str, ...]:
        assert self._check_rep()
        return self._missing_skills

    @property
    def reason(self) -> str:
        assert self._check_rep()
        return self._reason

    def to_dict(self) -> Dict[str, Any]:
        """Returns a fresh defensive dictionary copy."""
        assert self._check_rep()
        return {
            "student_id": self._student_id,
            "job_id": self._job_id,
            "match_score": self._match_score,
            "matched_skills": list(self._matched_skills),
            "missing_skills": list(self._missing_skills),
            "reason": self._reason,
        }

    def __repr__(self) -> str:
        return (
            f"MatchRecord(student_id={self._student_id!r}, job_id={self._job_id!r}, "
            f"score={self._match_score})"
        )


class RecruitmentPool:
    """
    Mutable container ADT managing InternHub's active candidates, internships,
    and verified match records (the domain equivalent of SystemGrid / ZoneState).

    Abstraction Function (AF):
        AF(self) = An active recruitment pool containing the set of registered
        candidates (values of `_candidates`), posted internships (values of
        `_internships`), and deduplicated verified matches (values of `_matches`),
        keyed by `(student_id, job_id)`.

    Representation Invariant (RI):
        - `_candidates` maps each key `sid` to a `CandidateProfile` with `profile.student_id == sid`
        - `_internships` maps each key `jid` to an `InternshipSpec` with `spec.job_id == jid`
        - `_matches` maps each `(sid, jid)` pair to a `MatchRecord` where:
            * `record.student_id == sid` and `record.job_id == jid`
            * `sid` exists in `_candidates` (no dangling candidate references)
            * `jid` exists in `_internships` (no dangling internship references)

    Safety from Rep Exposure:
        - `_candidates`, `_internships`, and `_matches` are private dicts and
          are never returned directly.
        - All stored elements (`CandidateProfile`, `InternshipSpec`, `MatchRecord`)
          are themselves immutable ADTs.
        - All list/summary getters return fresh copies (`list` / `deepcopy(dict)`),
          so callers modifying returned objects cannot corrupt pool state.
    """

    def __init__(self) -> None:
        self._candidates: Dict[str, CandidateProfile] = {}
        self._internships: Dict[str, InternshipSpec] = {}
        self._matches: Dict[Tuple[str, str], MatchRecord] = {}
        assert self._check_rep()

    def _check_rep(self) -> bool:
        assert isinstance(self._candidates, dict)
        assert isinstance(self._internships, dict)
        assert isinstance(self._matches, dict)
        for sid, profile in self._candidates.items():
            assert isinstance(profile, CandidateProfile)
            assert profile.student_id == sid
        for jid, spec in self._internships.items():
            assert isinstance(spec, InternshipSpec)
            assert spec.job_id == jid
        for (sid, jid), record in self._matches.items():
            assert isinstance(record, MatchRecord)
            assert record.student_id == sid and record.job_id == jid
            assert sid in self._candidates, f"Dangling match candidate_id: {sid}"
            assert jid in self._internships, f"Dangling match job_id: {jid}"
        return True

    def add_candidate(self, profile: CandidateProfile) -> None:
        """Registers or updates a candidate profile in the pool."""
        assert self._check_rep()
        if not isinstance(profile, CandidateProfile):
            raise ValueError("profile must be a CandidateProfile instance.")
        self._candidates[profile.student_id] = profile
        assert self._check_rep()

    def get_candidate(self, student_id: str) -> Optional[CandidateProfile]:
        """Returns the immutable CandidateProfile for `student_id`, or None."""
        assert self._check_rep()
        res = self._candidates.get(student_id)
        assert self._check_rep()
        return res

    def add_internship(self, spec: InternshipSpec) -> None:
        """Registers or updates an internship specification in the pool."""
        assert self._check_rep()
        if not isinstance(spec, InternshipSpec):
            raise ValueError("spec must be an InternshipSpec instance.")
        self._internships[spec.job_id] = spec
        assert self._check_rep()

    def get_internship(self, job_id: str) -> Optional[InternshipSpec]:
        """Returns the immutable InternshipSpec for `job_id`, or None."""
        assert self._check_rep()
        res = self._internships.get(job_id)
        assert self._check_rep()
        return res

    def set_internship_status(self, job_id: str, new_status: str) -> InternshipSpec:
        """Transitions an internship between 'OPEN' and 'CLOSED'."""
        assert self._check_rep()
        if job_id not in self._internships:
            raise KeyError(f"Internship '{job_id}' not found in pool.")
        updated = self._internships[job_id].with_status(new_status)
        self._internships[job_id] = updated
        assert self._check_rep()
        return updated

    def list_open_internships(self) -> List[InternshipSpec]:
        """Returns a fresh list of all OPEN internships."""
        assert self._check_rep()
        out = [spec for spec in self._internships.values() if spec.status == "OPEN"]
        assert self._check_rep()
        return out

    def list_all_candidates(self) -> List[CandidateProfile]:
        """Returns a fresh list of all registered candidates."""
        assert self._check_rep()
        out = list(self._candidates.values())
        assert self._check_rep()
        return out

    def list_all_internships(self) -> List[InternshipSpec]:
        """Returns a fresh list of all internships."""
        assert self._check_rep()
        out = list(self._internships.values())
        assert self._check_rep()
        return out

    def record_match(self, record: MatchRecord) -> None:
        """
        Records or updates a verified match.
        Precondition: both `record.student_id` and `record.job_id` exist in pool.
        """
        assert self._check_rep()
        if not isinstance(record, MatchRecord):
            raise ValueError("record must be a MatchRecord instance.")
        if record.student_id not in self._candidates:
            raise ValueError(f"Unknown student_id '{record.student_id}'. Add candidate first.")
        if record.job_id not in self._internships:
            raise ValueError(f"Unknown job_id '{record.job_id}'. Add internship first.")
        self._matches[(record.student_id, record.job_id)] = record
        assert self._check_rep()

    def get_matches_for_job(self, job_id: str) -> List[MatchRecord]:
        """Returns a fresh list of matches for `job_id`, sorted highest score first."""
        assert self._check_rep()
        out = sorted(
            (r for r in self._matches.values() if r.job_id == job_id),
            key=lambda r: r.match_score,
            reverse=True,
        )
        assert self._check_rep()
        return out

    def get_matches_for_student(self, student_id: str) -> List[MatchRecord]:
        """Returns a fresh list of matches for `student_id`, sorted highest score first."""
        assert self._check_rep()
        out = sorted(
            (r for r in self._matches.values() if r.student_id == student_id),
            key=lambda r: r.match_score,
            reverse=True,
        )
        assert self._check_rep()
        return out

    def summary(self) -> Dict[str, Any]:
        """Returns a defensive snapshot dictionary summarizing the pool state."""
        assert self._check_rep()
        snapshot = {
            "total_candidates": len(self._candidates),
            "total_internships": len(self._internships),
            "open_internships": sum(1 for j in self._internships.values() if j.status == "OPEN"),
            "total_matches": len(self._matches),
            "candidate_ids": sorted(self._candidates.keys()),
            "internship_ids": sorted(self._internships.keys()),
        }
        assert self._check_rep()
        return deepcopy(snapshot)
