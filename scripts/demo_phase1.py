"""Runnable end-to-end demonstration of InternHub Phase 1 (Python).

Run from project root:
    $env:PYTHONPATH = "src"     # PowerShell
    python demo_phase1.py
"""

from internhub import (
    CommandDispatcher,
    DecisionNode,
    InternshipCriteria,
    InternshipRecord,
    MatchingAgent,
    NotificationCommandAgent,
    ResumeIntakeAgent,
    ResumeTelemetry,
    SkillGraph,
    TelemetryRecord,
    evaluate_decision_tree,
    find_career_pathway,
    route_best_internship_chain,
    utc_now,
)


def main() -> None:
    print("=== InternHub Phase 1 Demonstration (Pure Python) ===\n")

    # 1. Immutable Telemetry & Resume intake
    raw_skills = ["Python", "FastAPI", "SQL"]
    resume = ResumeTelemetry(
        student_id="STU-101",
        name="Ayesha Khan",
        email="ayesha.khan@nust.edu.pk",
        phone_number="+923001234567",
        institute="NUST SEECS",
        education="BS Software Engineering",
        cgpa=3.68,
        semester=7,
        experience_months=4,
        skills=raw_skills,
        projects=["Autonomous Career Assistant"],
        embedding=[0.5, 0.7, 0.5],
        captured_at=utc_now(),
    )
    raw_skills.append("MutatedAfterConstruction")
    print(f"1. Defensive copy check -> stored skills: {resume.get_skills()}")

    intake_agent = ResumeIntakeAgent()
    profile = intake_agent.build_profile(resume)
    print(f"2. Validated profile -> {profile.full_name}, readiness={profile.readiness_index()}/100")

    _ = TelemetryRecord(
        record_id="TEL-101",
        source_id=profile.student_id,
        telemetry_type="PROFILE_SNAPSHOT",
        metrics={"cgpa": profile.cgpa, "semester": profile.semester},
        tags=("phase1", "verified"),
        recorded_at=utc_now(),
    )

    # 2. Internship matching + recursive skill pathway routing
    internship = InternshipRecord(
        job_id="JOB-201",
        company_id="CMP-10",
        company_name="Systems Limited",
        title="AI & Cloud Backend Intern",
        description="Develop Python FastAPI services deployed with Docker and Kubernetes.",
        duration="3 Months",
        internship_mode="Hybrid",
        required_skills=("Python", "FastAPI", "Docker", "Kubernetes"),
        min_cgpa=3.20,
        target_semester=6,
        min_experience_months=3,
        stipend=40000,
        status="OPEN",
        created_at=utc_now(),
    )
    skill_graph = SkillGraph(
        {
            "python": ("fastapi", "docker"),
            "fastapi": ("microservices", "kubernetes"),
            "docker": ("kubernetes", "ci/cd"),
            "kubernetes": ("docker", "mlops"),  # cycle safely guarded
        }
    )

    matcher = MatchingAgent()
    result = matcher.evaluate(profile, internship, vector_score=0.86)
    gap = matcher.build_skill_gap(profile, result, skill_graph)
    print(f"3. Match verdict -> eligible={result.eligible}, score={result.match_score}%, missing={result.missing_skills}")
    print(f"4. Recursive skill route (python -> kubernetes): {find_career_pathway(skill_graph, profile.skills, 'kubernetes')}")
    print(f"5. Advice -> {gap.advice}")

    # 3. Recursive internship chain backtracking
    c1 = InternshipCriteria("J-CLOUD", "Cloud Backend Intern", 3.2, 6, 3, ("Python", "FastAPI", "Docker"), 65)
    c2 = InternshipCriteria("J-MLOPS", "MLOps Intern", 3.2, 6, 6, ("Docker", "Kubernetes"), 65)
    chain, total_score = route_best_internship_chain(
        profile, (c1, c2), {"J-CLOUD": 0.85, "J-MLOPS": 0.85}, max_steps=2
    )
    print(f"6. Optimal internship chain -> {chain} (cumulative score={total_score})")

    # 4. Recursive decision tree triage
    triage_tree = DecisionNode(
        node_id="CGPA_GATE",
        metric="cgpa",
        threshold=3.0,
        true_branch=DecisionNode(
            node_id="EXP_GATE",
            metric="experience_months",
            threshold=3,
            true_branch=DecisionNode(node_id="ACCEPT", verdict="PRIORITY_SHORTLIST"),
            false_branch=DecisionNode(node_id="STD", verdict="STANDARD_REVIEW"),
        ),
        false_branch=DecisionNode(node_id="REJECT", verdict="BELOW_MINIMUM_CGPA"),
    )
    verdict, trail = evaluate_decision_tree(triage_tree, profile, internship.get_required_skills())
    print(f"7. Decision tree -> {verdict} via {trail}")

    # 5. Immutable Command Hierarchy & synchronous dispatcher
    planner = NotificationCommandAgent()
    criteria = InternshipCriteria(
        job_id=internship.job_id,
        title=internship.title,
        min_cgpa=internship.min_cgpa,
        target_semester=internship.target_semester,
        min_experience_months=internship.min_experience_months,
        required_skills=internship.get_required_skills(),
    )
    commands = (
        intake_agent.create_command("CMD-001", resume),
        *planner.plan_commands("CMD-002", profile, criteria, result, gap, skill_graph),
    )
    logs = CommandDispatcher().dispatch_all(commands)
    print("\n8. Audit EventLog trail:")
    for log in logs:
        print(f"   - [{log.event_type}] {log.event_id}: {log.description}")


if __name__ == "__main__":
    main()
