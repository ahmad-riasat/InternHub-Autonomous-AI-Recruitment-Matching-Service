import re
from typing import List, Optional, TypedDict
from pydantic import BaseModel, Field, field_validator


class ExtractedResumeSchema(BaseModel):
    name: str
    email: str
    phone: str
    cgpa: float
    semester: int
    experience_months: int = 0
    skills: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    education: str = ""

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2 or not re.match(r"^[A-Za-z .'-]+$", v):
            raise ValueError(f"Invalid name '{v}': must contain only letters and spaces.")
        return v

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip()
        if not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", v):
            raise ValueError(f"Invalid email syntax '{v}'.")
        return v

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        digits = re.sub(r"[^0-9]", "", v)
        if not (8 <= len(digits) <= 15):
            raise ValueError(f"Invalid phone number '{v}': must have 8 to 15 digits.")
        return v.strip()

    @field_validator("cgpa")
    @classmethod
    def check_cgpa(cls, v: float) -> float:
        if not (0.0 <= v <= 4.0):
            raise ValueError(f"Invalid CGPA {v}: must be between 0.00 and 4.00.")
        return round(v, 2)

    @field_validator("semester")
    @classmethod
    def check_semester(cls, v: int) -> int:
        if not (1 <= v <= 12):
            raise ValueError(f"Invalid semester {v}: must be between 1 and 12.")
        return v


class AgentState(TypedDict):
    mode: str
    record_id: str
    raw_text: str
    structured_data: dict
    grammar_valid: bool
    grammar_errors: List[str]
    memory_candidates: List[dict]
    verified_matches: List[dict]
    skill_gap_advice: List[dict]
    emails_sent: int
    reasoning_trace: List[str]