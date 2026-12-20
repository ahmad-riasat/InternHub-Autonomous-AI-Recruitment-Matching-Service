"""Integration tests for RecruitmentAgent hierarchy, AgentCommand hierarchy, and dispatcher."""

import unittest

from internhub.agents import MatchingAgent, NotificationCommandAgent, ResumeIntakeAgent
from internhub.commands import CommandDispatcher, EvaluateMatchCommand
from internhub.contracts import ContractViolation, InternshipCriteria
from internhub.models import InternshipRecord, ResumeTelemetry, utc_now
from internhub.routing import SkillGraph


class AgentsAndCommandsTests(unittest.TestCase):
    """Verify agent contracts, command hierarchy, and synchronous Phase 1 workflow."""

    def setUp(self) -> None:
        self.graph = SkillGraph(
            {
                "python": ("fastapi", "docker"),
                "fastapi": ("kubernetes",),
                "docker": ("kubernetes",),
            }
        )
        self.telemetry = ResumeTelemetry(
            student_id="STU-500",
            name="Zainab Malik",
            email="zainab@nust.edu.pk",
            phone_number="+923211234567",
            institute="NUST SEECS",
            education="BS Software Engineering",
            cgpa=3.75,
            semester=7,
            experience_months=6,
            skills=["Python", "FastAPI", "SQL"],
            projects=["InternHub Phase 1"],
            embedding=[0.6, 0.8],
            captured_at=utc_now(),
        )
        self.internship = InternshipRecord(
            job_id="JOB-700",
            company_id="CMP-1",
            company_name="Systems Limited",
            title="AI Backend Developer Intern",
            description="Build Python AI microservices and container pipelines.",
            duration="3 Months",
            internship_mode="Hybrid",
            required_skills=["Python", "FastAPI", "Kubernetes"],
            min_cgpa=3.2,
            target_semester=6,
            min_experience_months=3,
            stipend=40000,
            status="OPEN",
            embedding=[0.6, 0.8],
            created_at=utc_now(),
        )

    def test_end_to_end_agent_and_command_pipeline(self):
        intake = ResumeIntakeAgent()
        matcher = MatchingAgent()
        planner = NotificationCommandAgent()
        dispatcher = CommandDispatcher()

        profile = intake.build_profile(self.telemetry)
        validate_cmd = intake.create_command("CMD-1", self.telemetry)
        result = matcher.evaluate(profile, self.internship, vector_score=0.88, min_match_score=65)
        gap = matcher.build_skill_gap(profile, result, self.graph)
        criteria = InternshipCriteria(
            job_id=self.internship.job_id,
            title=self.internship.title,
            min_cgpa=self.internship.min_cgpa,
            target_semester=self.internship.target_semester,
            min_experience_months=self.internship.min_experience_months,
            required_skills=self.internship.get_required_skills(),
        )
        planned = planner.plan_commands("CMD-2", profile, criteria, result, gap, self.graph)
        logs = dispatcher.dispatch_all((validate_cmd,) + planned)

        self.assertTrue(result.eligible)
        self.assertEqual(result.missing_skills, ("Kubernetes",))
        self.assertIn("kubernetes", gap.recommended_path)
        self.assertEqual(
            [log.event_type for log in logs],
            ["RESUME_VALIDATED", "MATCH_ACCEPTED", "SKILL_PATH_ROUTED", "INTERVENTION_LOGGED"],
        )

    def test_closed_internship_is_marked_ineligible(self):
        closed_job = InternshipRecord(
            job_id="JOB-CLOSED",
            company_id="CMP-1",
            company_name="Tech Corp",
            title="ML Intern",
            description="Train ML models on tabular datasets.",
            duration="2 Months",
            internship_mode="Remote",
            required_skills=["Python"],
            min_cgpa=2.5,
            target_semester=4,
            min_experience_months=0,
            stipend=20000,
            status="CLOSED",
            created_at=utc_now(),
        )
        profile = ResumeIntakeAgent().build_profile(self.telemetry)
        res = MatchingAgent().evaluate(profile, closed_job, vector_score=0.95)
        self.assertFalse(res.eligible)
        self.assertIn("CLOSED", res.reason)

    def test_dispatcher_rejects_non_command(self):
        with self.assertRaises(ContractViolation):
            CommandDispatcher().dispatch_all(["not-a-command"])  # type: ignore[list-item]

    def test_command_describe_is_non_empty(self):
        profile = ResumeIntakeAgent().build_profile(self.telemetry)
        res = MatchingAgent().evaluate(profile, self.internship, vector_score=0.8)
        cmd = EvaluateMatchCommand("CMD-X", res)
        self.assertTrue(cmd.describe().strip())


if __name__ == "__main__":
    unittest.main()
