"""
Blackbox & whitebox tests for Phase 2 ADTs (adts/domain_adts.py).
Tests cover:
  1. Valid construction & boundary values (CGPA 0/4, semester 1/10, exp 0/120, score 0/100)
  2. Invalid inputs rejected cleanly with ValueError
  3. Representation Exposure attacks (input mutation, getter mutation, direct attribute edits)
  4. Whitebox checkRep() invariant violation detection (AssertionError)
  5. RecruitmentPool lifecycle, deduplication, and dangling reference prevention
"""

import pytest

from adts import CandidateProfile, InternshipSpec, MatchRecord, RecruitmentPool


def _make_candidate(**overrides) -> CandidateProfile:
    data = {
        "student_id": "stu_1",
        "name": "Ali Jafari",
        "email": "ali@seecs.edu.pk",
        "phone_number": "+923001234567",
        "institute": "NUST SEECS",
        "education": "BS Software Engineering",
        "cgpa": 3.55,
        "semester": 5,
        "experience_months": 6,
        "skills": ["Python", "Docker", "SQL"],
        "projects": ["InternHub"],
    }
    data.update(overrides)
    return CandidateProfile(**data)


def _make_internship(**overrides) -> InternshipSpec:
    data = {
        "job_id": "job_1",
        "company_name": "Systems Limited",
        "title": "Backend Intern",
        "description": "Build APIs and pipelines.",
        "duration": "3 Months",
        "internship_mode": "hybrid",
        "required_skills": ["Python", "Docker"],
        "min_cgpa": 3.0,
        "target_semester": 5,
        "min_experience_months": 0,
        "stipend": 35000.0,
        "status": "OPEN",
        "dsl_policy": 'CGPA >= 3.0 AND SKILLS CONTAINS ("Python")',
    }
    data.update(overrides)
    return InternshipSpec(**data)


# --- CandidateProfile ---

def test_candidate_valid_boundaries():
    low = _make_candidate(cgpa=0.0, semester=1, experience_months=0, projects=[])
    high = _make_candidate(cgpa=4.0, semester=10, experience_months=120)
    assert low.cgpa == 0.0 and low.semester == 1 and low.experience_months == 0
    assert high.cgpa == 4.0 and high.semester == 10 and high.experience_months == 120
    assert high.has_skill("python")
    assert not high.has_skill("Rust")


@pytest.mark.parametrize("kwargs", [
    {"student_id": "   "},
    {"email": "not-an-email"},
    {"cgpa": -0.01},
    {"cgpa": 4.01},
    {"cgpa": True},
    {"semester": 0},
    {"semester": 11},
    {"semester": True},
    {"experience_months": -1},
    {"experience_months": 121},
    {"skills": []},
    {"skills": "Python"},
])
def test_candidate_invalid_inputs_raise(kwargs):
    with pytest.raises(ValueError):
        _make_candidate(**kwargs)


def test_candidate_rep_exposure_input_and_getter():
    skills_in = ["Python", "SQL"]
    projects_in = ["Proj A"]
    c = _make_candidate(skills=skills_in, projects=projects_in)

    # Attack 1: mutate original input lists after construction
    skills_in.append("HACKED")
    projects_in.clear()
    assert c.skills == ("Python", "SQL")
    assert c.projects == ("Proj A",)

    # Attack 2: getters return immutable tuples
    assert isinstance(c.skills, tuple)
    assert isinstance(c.projects, tuple)

    # Attack 3: mutate dict returned by to_dict()
    d = c.to_dict()
    d["skills"].append("TAMPERED")
    d["cgpa"] = 1.0
    assert c.skills == ("Python", "SQL")
    assert c.cgpa == 3.55

    # Attack 4: direct attribute reassignment / deletion blocked
    with pytest.raises(AttributeError):
        c.cgpa = 2.0
    with pytest.raises(AttributeError):
        del c.name


def test_candidate_check_rep_catches_corrupted_state():
    c = _make_candidate()
    # Whitebox: force invalid internal state bypassing __setattr__
    object.__setattr__(c, "_cgpa", 4.9)
    with pytest.raises(AssertionError):
        c._check_rep()


# --- InternshipSpec ---

def test_internship_valid_and_immutable_status_update():
    job = _make_internship()
    assert job.internship_mode == "Hybrid"  # normalized
    closed = job.with_status("CLOSED")
    assert job.status == "OPEN"       # original unchanged
    assert closed.status == "CLOSED"  # new instance updated

    with pytest.raises(AttributeError):
        job.status = "CLOSED"


@pytest.mark.parametrize("kwargs", [
    {"internship_mode": "Astral"},
    {"status": "PENDING"},
    {"min_cgpa": 4.5},
    {"target_semester": 0},
    {"stipend": -100},
    {"required_skills": []},
])
def test_internship_invalid_inputs_raise(kwargs):
    with pytest.raises(ValueError):
        _make_internship(**kwargs)


def test_internship_rep_exposure_input_and_dict():
    req = ["Python", "Docker"]
    job = _make_internship(required_skills=req)
    req.append("COBOL")
    assert job.required_skills == ("Python", "Docker")

    snap = job.to_dict()
    snap["required_skills"].clear()
    assert job.required_skills == ("Python", "Docker")


# --- MatchRecord ---

def test_match_record_boundaries_and_immutability():
    m0 = MatchRecord("stu_1", "job_1", 0, [])
    m100 = MatchRecord("stu_1", "job_1", 100, ["Python"], [], "Perfect fit")
    assert m0.match_score == 0
    assert m100.match_score == 100

    with pytest.raises(ValueError):
        MatchRecord("stu_1", "job_1", 101, ["Python"])
    with pytest.raises(ValueError):
        MatchRecord("stu_1", "job_1", -5, ["Python"])
    with pytest.raises(AttributeError):
        m100.match_score = 50


# --- RecruitmentPool ---

def test_pool_lifecycle_and_dangling_reference_blocked():
    pool = RecruitmentPool()
    c1 = _make_candidate(student_id="s1", cgpa=3.8)
    c2 = _make_candidate(student_id="s2", cgpa=3.2)
    j1 = _make_internship(job_id="j1", status="OPEN")
    j2 = _make_internship(job_id="j2", status="OPEN")

    # Cannot record match before candidate & internship are registered
    with pytest.raises(ValueError):
        pool.record_match(MatchRecord("s1", "j1", 80, ["Python"]))

    pool.add_candidate(c1)
    pool.add_candidate(c2)
    pool.add_internship(j1)
    pool.add_internship(j2)

    pool.set_internship_status("j2", "CLOSED")
    assert [j.job_id for j in pool.list_open_internships()] == ["j1"]

    pool.record_match(MatchRecord("s1", "j1", 92, ["Python", "Docker"]))
    pool.record_match(MatchRecord("s2", "j1", 75, ["Python"]))
    # Update existing match (deduplicated by (student_id, job_id))
    pool.record_match(MatchRecord("s2", "j1", 85, ["Python", "Docker"]))

    ranked = pool.get_matches_for_job("j1")
    assert [(m.student_id, m.match_score) for m in ranked] == [("s1", 92), ("s2", 85)]
    assert pool.summary()["total_matches"] == 2


def test_pool_rep_exposure_and_check_rep():
    pool = RecruitmentPool()
    pool.add_candidate(_make_candidate(student_id="s1"))
    pool.add_internship(_make_internship(job_id="j1"))
    pool.record_match(MatchRecord("s1", "j1", 88, ["Python"]))

    # Mutate returned lists and summary snapshot
    pool.list_open_internships().clear()
    pool.list_all_candidates().clear()
    pool.get_matches_for_job("j1").clear()
    snap = pool.summary()
    snap["candidate_ids"].append("evil_id")
    snap["total_candidates"] = 999

    assert pool.summary()["total_candidates"] == 1
    assert pool.summary()["candidate_ids"] == ["s1"]
    assert len(pool.list_open_internships()) == 1
    assert len(pool.get_matches_for_job("j1")) == 1

    # Whitebox: inject dangling match directly into private dict
    pool._matches[("ghost", "j1")] = MatchRecord("ghost", "j1", 50, ["Python"])
    with pytest.raises(AssertionError):
        pool._check_rep()
