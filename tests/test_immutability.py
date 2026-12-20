"""Immutability and deep defensive copying tests for all Phase 1 DTOs."""

import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

from internhub.contracts import ContractViolation, StudentProfile
from internhub.models import (
    EventLog,
    InternshipRecord,
    MatchResultRecord,
    ResumeTelemetry,
    SkillGapRecord,
    TelemetryRecord,
    utc_now,
)


class ImmutabilityAndDefensiveCopyTests(unittest.TestCase):
    """Verify frozen attributes, input isolation, and getter immutability."""

    def test_telemetry_record_deep_defensive_copy(self):
        raw_metrics = {"cgpa": 3.7, "scores": [80, 90], "nested": {"stage": "intake"}}
        raw_tags = ["student", "intake"]
        record = TelemetryRecord(
            record_id="TEL-1",
            source_id="STU-101",
            telemetry_type="RESUME",
            metrics=raw_metrics,
            tags=raw_tags,
            recorded_at=utc_now(),
        )

        # Mutate caller-owned containers after construction.
        raw_metrics["cgpa"] = 1.0
        raw_metrics["scores"].append(0)
        raw_metrics["nested"]["stage"] = "tampered"
        raw_tags.append("hacked")

        # Internal DTO state must remain untouched.
        self.assertEqual(record.metrics["cgpa"], 3.7)
        self.assertEqual(record.metrics["scores"], (80, 90))
        self.assertEqual(record.metrics["nested"]["stage"], "intake")
        self.assertEqual(record.tags, ("student", "intake"))

        # Mutating returned views or fields must fail.
        with self.assertRaises(TypeError):
            record.get_metrics()["cgpa"] = 2.0  # type: ignore[index]
        with self.assertRaises(FrozenInstanceError):
            record.source_id = "OTHER"  # type: ignore[misc]

    def test_event_log_immutability(self):
        meta = {"job_id": "JOB-1", "skills": ["Python"]}
        log = EventLog(
            event_id="EVT-1",
            event_type="MATCH_ACCEPTED",
            actor_id="STU-101",
            description="Student matched successfully",
            metadata=meta,
            created_at=utc_now(),
        )
        meta["job_id"] = "JOB-999"
        meta["skills"].append("HACK")

        self.assertEqual(log.metadata["job_id"], "JOB-1")
        self.assertEqual(log.metadata["skills"], ("Python",))
        with self.assertRaises(TypeError):
            log.get_metadata()["extra"] = True  # type: ignore[index]
        with self.assertRaises(FrozenInstanceError):
            log.event_type = "TAMPERED"  # type: ignore[misc]

    def test_resume_telemetry_defensive_copy_lists_and_embedding(self):
        skills = ["Python", "SQL"]
        projects = ["Smart Chatbot"]
        embedding = [0.25, 0.75]
        tel = ResumeTelemetry(
            student_id="STU-101",
            name="Ali Raza",
            email="ali@uni.edu.pk",
            phone_number="+923001234567",
            institute="NUST",
            education="BS SE",
            cgpa=3.55,
            semester=6,
            experience_months=4,
            skills=skills,
            projects=projects,
            embedding=embedding,
        )
        skills.append("Rust")
        projects.append("Fake Project")
        embedding.append(1.0)

        self.assertEqual(tel.get_skills(), ("Python", "SQL"))
        self.assertEqual(tel.get_projects(), ("Smart Chatbot",))
        self.assertEqual(tel.get_embedding(), (0.25, 0.75))
        with self.assertRaises(AttributeError):
            tel.get_skills().append("Go")  # type: ignore[attr-defined]

    def test_internship_record_and_match_result_immutability(self):
        req_skills = ["Python", "FastAPI"]
        emb = [0.5, 0.5]
        job = InternshipRecord(
            job_id="JOB-1",
            company_id="CMP-1",
            company_name="Tech Corp",
            title="AI Backend Intern",
            description="Develop FastAPI AI microservices.",
            duration="3 Months",
            internship_mode="hybrid",
            required_skills=req_skills,
            min_cgpa=3.0,
            target_semester=6,
            min_experience_months=0,
            stipend=35000,
            status="open",
            embedding=emb,
        )
        req_skills.append("C++")
        emb[0] = 0.0
        self.assertEqual(job.internship_mode, "Hybrid")
        self.assertEqual(job.status, "OPEN")
        self.assertEqual(job.get_required_skills(), ("Python", "FastAPI"))
        self.assertEqual(job.get_embedding(), (0.5, 0.5))

        matched = ["Python"]
        missing = ["FastAPI"]
        res = MatchResultRecord(
            student_id="STU-1",
            job_id="JOB-1",
            match_score=74,
            vector_score=0.82,
            skill_score=0.5,
            matched_skills=matched,
            missing_skills=missing,
            eligible=True,
            reason="Passed all thresholds",
            evaluated_at=utc_now(),
        )
        matched.clear()
        missing.append("Docker")
        self.assertEqual(res.get_matched_skills(), ("Python",))
        self.assertEqual(res.get_missing_skills(), ("FastAPI",))

    def test_skill_gap_record_and_naive_datetime_rejected(self):
        path = ["python", "docker", "kubernetes"]
        gap = SkillGapRecord(
            student_id="STU-1",
            job_id="JOB-1",
            missing_skills=["kubernetes"],
            recommended_path=path,
            advice="Learn docker before kubernetes.",
            created_at=utc_now(),
        )
        path.pop()
        self.assertEqual(gap.get_recommended_path(), ("python", "docker", "kubernetes"))

        naive_dt = datetime(2026, 1, 1, 12, 0, 0)  # missing tzinfo
        with self.assertRaises(ContractViolation):
            EventLog("E-2", "TEST", "A-1", "desc", {}, naive_dt)

    def test_student_profile_is_frozen(self):
        skills = ["Python", "Docker"]
        profile = StudentProfile("STU-1", "Sara Ali", "sara@uni.edu.pk", 3.8, 7, 12, skills)
        skills.append("Java")
        self.assertEqual(profile.get_skills(), ("Python", "Docker"))
        with self.assertRaises(FrozenInstanceError):
            profile.cgpa = 2.0  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
