import re
from typing import Any, Dict, List, Optional, Tuple, TypedDict
from pydantic import BaseModel, Field, ValidationError, field_validator

RX = {
    "name": r"^[A-Za-z][A-Za-z .'-]{1,79}$",
    "email": r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
    "phone": r"^\+?[0-9][0-9\s\-()]{7,19}$",
    "text": r"^[A-Za-z0-9][A-Za-z0-9 .,&'()/_-]{1,119}$",
    "cgpa": r"^(?:[0-3](?:\.[0-9]{1,2})?|4(?:\.0{1,2})?)$",
    "sem": r"^(?:[1-9]|10)$",
    "exp": r"^(?:0|[1-9][0-9]{0,2})$",
    "skill": r"^[A-Za-z0-9+#._/\s-]{1,50}$",
    "proj": r"^[A-Za-z0-9][A-Za-z0-9 .,:;+&'()/_-]{1,199}$",
    "dur": r"^[0-9]{1,2}\s+(?:Week|Weeks|Month|Months|Year|Years)$",
    "mode": r"^(?:Onsite|Remote|Hybrid)$",
    "stipend": r"^[0-9]+(?:\.[0-9]{1,2})?$",
    "oid": r"^[0-9a-fA-F]{24}$",
}

LABELS = {
    "name": "Full Name", "email": "Email", "phone_number": "Phone Number",
    "institute": "Institute Name", "education": "Education/Degree",
    "cgpa": "CGPA (0.00-4.00)", "semester": "Semester (1-10)", "skills": "Skills",
}

_DSL_RE = re.compile(
    r"^(?:(CGPA|SEMESTER|EXPERIENCE)\s*(>=|<=|==|>|<)\s*(\d+(?:\.\d+)?)|"
    r"SKILLS\s+CONTAINS\s*\(\s*(\"[^\"]+\"(?:\s*,\s*\"[^\"]+\")*)\s*\))$", re.I
)



def _rx(pattern: str, val: Any, msg: str, flags: int = 0) -> str:
    s = "" if val is None else str(val).strip()
    if not re.match(pattern, s, flags):
        raise ValueError(msg)
    return s


class ExtractedResumeSchema(BaseModel):
    name: str
    email: str
    phone_number: str
    institute: str
    education: str
    cgpa: float
    semester: int
    experience_months: int = 0
    skills: List[str] = Field(min_length=1)
    projects: List[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def v_name(cls, v): return _rx(RX["name"], v, f"Invalid Name '{v}'.")

    @field_validator("email")
    @classmethod
    def v_email(cls, v): return _rx(RX["email"], v, f"Invalid Email '{v}'.")

    @field_validator("phone_number")
    @classmethod
    def v_phone(cls, v):
        s = _rx(RX["phone"], v, f"Invalid Phone '{v}'.")
        if not (8 <= len(re.sub(r"\D", "", s)) <= 15):
            raise ValueError(f"Phone '{v}' must have 8-15 digits.")
        return s

    @field_validator("institute")
    @classmethod
    def v_inst(cls, v): return _rx(RX["text"], v, f"Invalid/missing Institute '{v}'.")

    @field_validator("education")
    @classmethod
    def v_edu(cls, v): return _rx(RX["text"], v, f"Invalid/missing Education '{v}'.")

    @field_validator("cgpa", mode="before")
    @classmethod
    def v_cgpa(cls, v):
        raw = f"{float(v):.2f}" if isinstance(v, (int, float)) else str(v or "").strip()
        return round(float(_rx(RX["cgpa"], raw, f"Invalid CGPA '{v}' (0.00-4.00).")), 2)

    @field_validator("semester", mode="before")
    @classmethod
    def v_sem(cls, v): return int(_rx(RX["sem"], v, f"Invalid Semester '{v}' (1-10)."))

    @field_validator("experience_months", mode="before")
    @classmethod
    def v_exp(cls, v):
        if v is None or str(v).strip() == "": return 0
        n = int(_rx(RX["exp"], v, f"Invalid Experience '{v}'."))
        if n > 120: raise ValueError("Experience cannot exceed 120 months.")
        return n

    @field_validator("skills")
    @classmethod
    def v_skills(cls, v):
        out = [_rx(RX["skill"], s, f"Invalid skill '{s}'.") for s in (v or []) if str(s or "").strip()]
        if not out: raise ValueError("At least one skill is required.")
        return out

    @field_validator("projects")
    @classmethod
    def v_projs(cls, v):
        return [_rx(RX["proj"], p, f"Invalid project '{p}'.") for p in (v or []) if str(p or "").strip()]


def validate_resume_payload(raw: Dict[str, Any]) -> Tuple[bool, List[str], Dict[str, Any]]:
    if not raw.get("phone_number") and raw.get("phone"):
        raw["phone_number"] = raw["phone"]
    try:
        return True, [], ExtractedResumeSchema.model_validate(raw).model_dump()
    except ValidationError as exc:
        missing, errors = [], []
        for e in exc.errors():
            f = str(e["loc"][0]) if e.get("loc") else ""
            if raw.get(f) in (None, "", []):
                lbl = LABELS.get(f, f)
                if lbl not in missing: missing.append(lbl)
            else:
                errors.append(e.get("msg", "").replace("Value error, ", ""))
        msgs = ([f"Missing required resume fields: {', '.join(missing)}. Update CV and re-upload."] if missing else []) + errors
        return False, msgs, raw


class InternshipCreatePayload(BaseModel):
    company_id: Optional[str] = None
    company_name: Optional[str] = None
    title: str
    description: str
    duration: str
    internship_mode: str
    required_skills: List[str]
    min_cgpa: float
    target_semester: int
    min_experience_months: int
    stipend: float
    dsl_policy: Optional[str] = ""

    @field_validator("company_id")
    @classmethod
    def v_cid(cls, v): return _rx(RX["oid"], v, "Invalid company_id.") if v and v.strip() else None

    @field_validator("company_name")
    @classmethod
    def v_cname(cls, v): return _rx(RX["text"], v, "Invalid company_name.") if v and v.strip() else None

    @field_validator("title")
    @classmethod
    def v_title(cls, v): return _rx(RX["text"], v, "Invalid internship title.")

    @field_validator("description")
    @classmethod
    def v_desc(cls, v):
        s = str(v or "").strip()
        if not (5 <= len(s) <= 3000): raise ValueError("Description must be 5-3000 chars.")
        return s

    @field_validator("duration")
    @classmethod
    def v_dur(cls, v): return _rx(RX["dur"], v, "Duration must be like '3 Months' or '8 Weeks'.", re.I)

    @field_validator("internship_mode")
    @classmethod
    def v_mode(cls, v): return _rx(RX["mode"], v, "Mode must be Onsite, Remote, or Hybrid.", re.I).capitalize()

    @field_validator("required_skills")
    @classmethod
    def v_rskills(cls, v):
        out = [_rx(RX["skill"], s, f"Invalid skill '{s}'.") for s in (v or []) if str(s or "").strip()]
        if not out: raise ValueError("At least one required skill is needed.")
        return out

    @field_validator("min_cgpa", mode="before")
    @classmethod
    def v_mcgpa(cls, v):
        raw = f"{float(v):.2f}" if isinstance(v, (int, float)) else str(v or "").strip()
        return round(float(_rx(RX["cgpa"], raw, "Invalid min_cgpa (0.00-4.00).")), 2)

    @field_validator("target_semester", mode="before")
    @classmethod
    def v_tsem(cls, v): return int(_rx(RX["sem"], v, "Invalid target_semester (1-10)."))

    @field_validator("min_experience_months", mode="before")
    @classmethod
    def v_mexp(cls, v):
        n = int(_rx(RX["exp"], v, "Invalid min_experience_months."))
        if n > 120: raise ValueError("Max experience is 120 months.")
        return n

    @field_validator("stipend", mode="before")
    @classmethod
    def v_stipend(cls, v): return round(float(_rx(RX["stipend"], v, "Invalid stipend.")), 2)

    @field_validator("dsl_policy")
    @classmethod
    def v_dsl(cls, v):
        ok, errs = validate_dsl_syntax(v or "")
        if not ok: raise ValueError(" | ".join(errs))
        return (v or "").strip()


def _clean_clause(c: str) -> str:
    c = c.strip()
    while c.startswith("(") and c.endswith(")"):
        c = c[1:-1].strip()
    return c


def validate_dsl_syntax(policy: str) -> Tuple[bool, List[str]]:
    p = (policy or "").strip()
    if not p:
        return True, []
    errs = [
        f"Invalid DSL clause '{_clean_clause(c)}'"
        for c in re.split(r"\s+(?:AND|OR)\s+", p, flags=re.I)
        if not _DSL_RE.match(_clean_clause(c))
    ]
    return not errs, errs


def evaluate_dsl_policy(policy: str, student: Dict[str, Any]) -> Tuple[bool, List[str]]:
    p = (policy or "").strip()
    if not p:
        return True, []
    ok, errs = validate_dsl_syntax(p)
    if not ok:
        return False, errs

    tokens = re.split(r"\s+(AND|OR)\s+", p, flags=re.I)
    skills = {s.lower() for s in student.get("skills", [])}
    reasons: List[str] = []

    def eval_clause(c: str) -> bool:
        m = _DSL_RE.match(_clean_clause(c))
        attr, op, num, slist = m.groups()
        if attr:
            a = attr.upper()
            actual = float(student.get("cgpa" if a == "CGPA" else "semester" if a == "SEMESTER" else "experience_months", 0))
            t = float(num)
            passed = (
                (op == ">=" and actual >= t)
                or (op == "<=" and actual <= t)
                or (op == "==" and abs(actual - t) < 1e-6)
                or (op == ">" and actual > t)
                or (op == "<" and actual < t)
            )
            if not passed:
                reasons.append(f"Failed {a} {op} {num} (has {actual})")
            return passed
        missing = [s.strip().strip('"') for s in slist.split(",") if s.strip().strip('"').lower() not in skills]
        if missing:
            reasons.append(f"Missing DSL skills: {', '.join(missing)}")
        return not missing

    res = eval_clause(tokens[0])
    for i in range(1, len(tokens) - 1, 2):
        nxt = eval_clause(tokens[i + 1])
        res = (res and nxt) if tokens[i].upper() == "AND" else (res or nxt)
    return res, reasons

class AgentState(TypedDict):
    mode: str
    student_id: str
    resume_id: str
    job_id: str
    raw_text: str
    structured_data: Dict[str, Any]
    grammar_valid: bool
    grammar_errors: List[str]
    memory_candidates: List[Dict[str, Any]]
    verified_matches: List[Dict[str, Any]]
    skill_gap_advice: List[Dict[str, Any]]
    emails_sent: int
    reasoning_trace: List[str]