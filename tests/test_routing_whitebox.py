"""Whitebox tests covering base cases, cycles, depth limits, and branches in routing.py."""

import unittest

from internhub.contracts import ContractViolation, InternshipCriteria, StudentProfile
from internhub.routing import (
    DecisionNode,
    SkillGraph,
    evaluate_decision_tree,
    find_career_pathway,
    route_best_internship_chain,
)


class SkillGraphPathwayWhiteboxTests(unittest.TestCase):
    """Covers all branches of find_career_pathway and _dfs_shortest_skill_path."""

    def setUp(self) -> None:
        self.graph = SkillGraph(
            {
                "python": ("fastapi", "pandas", "docker"),
                "fastapi": ("microservices", "kubernetes"),
                "pandas": ("ml",),
                "docker": ("kubernetes", "ci/cd"),
                "kubernetes": ("docker", "mlops"),  # intentional cycle docker <-> kubernetes
                "ml": ("mlops",),
            }
        )

    def test_target_already_owned_base_case(self):
        self.assertEqual(find_career_pathway(self.graph, ["Python", "SQL"], "python"), ("python",))

    def test_empty_current_skills_base_case(self):
        self.assertEqual(find_career_pathway(self.graph, [], "mlops"), ())

    def test_shortest_path_selected_over_longer_branch(self):
        # python -> docker -> kubernetes (2 hops) vs python -> fastapi -> kubernetes (2 hops)
        # python -> ml (via pandas) -> mlops is 3 hops; python -> docker -> kubernetes -> mlops is 3 hops
        route = find_career_pathway(self.graph, ["python"], "kubernetes", max_depth=5)
        self.assertEqual(len(route), 3)
        self.assertEqual(route[0], "python")
        self.assertEqual(route[-1], "kubernetes")

    def test_cycle_terminates_without_recursion_error(self):
        # Unreachable node inside a cyclic component must terminate cleanly.
        self.assertEqual(find_career_pathway(self.graph, ["docker"], "rust", max_depth=6), ())

    def test_depth_limit_boundary(self):
        # docker -> kubernetes -> mlops requires 2 hops.
        self.assertEqual(find_career_pathway(self.graph, ["docker"], "mlops", max_depth=0), ())
        self.assertEqual(find_career_pathway(self.graph, ["docker"], "mlops", max_depth=1), ())
        self.assertEqual(
            find_career_pathway(self.graph, ["docker"], "mlops", max_depth=2),
            ("docker", "kubernetes", "mlops"),
        )

    def test_graph_is_immutable(self):
        with self.assertRaises(TypeError):
            self.graph.adjacency["new"] = ("x",)  # type: ignore[index]


class InternshipChainBacktrackingTests(unittest.TestCase):
    """Whitebox coverage for route_best_internship_chain."""

    def setUp(self) -> None:
        self.profile = StudentProfile(
            "STU-10",
            "Hamza Tariq",
            "hamza@uni.edu.pk",
            3.7,
            7,
            0,
            ("Python", "SQL"),
        )
        self.job_starter = InternshipCriteria("J1", "Python Intern", 3.0, 5, 0, ("Python", "FastAPI"), 65)
        self.job_mid = InternshipCriteria("J2", "Cloud Backend Intern", 3.2, 6, 3, ("FastAPI", "Docker"), 65)
        self.job_locked = InternshipCriteria("J3", "Senior Lead", 3.9, 9, 24, ("Kubernetes",), 65)
        self.vectors = {"J1": 0.9, "J2": 0.9, "J3": 0.95}

    def test_max_steps_zero_base_case(self):
        chain, total = route_best_internship_chain(self.profile, [self.job_starter], self.vectors, max_steps=0)
        self.assertEqual((chain, total), ((), 0))

    def test_chain_unlocks_second_internship_via_experience_and_skills(self):
        chain, total = route_best_internship_chain(
            self.profile,
            [self.job_starter, self.job_mid, self.job_locked],
            self.vectors,
            max_steps=3,
        )
        # J1 gives FastAPI + 3 months experience, unlocking J2; J3 remains ineligible.
        self.assertEqual(chain, ("J1", "J2"))
        self.assertGreater(total, 130)
        self.assertEqual(len(set(chain)), len(chain))


class DecisionTreeEvaluationTests(unittest.TestCase):
    """Whitebox branch coverage for DecisionNode and evaluate_decision_tree."""

    def setUp(self) -> None:
        self.tree = DecisionNode(
            node_id="ROOT_CGPA",
            metric="cgpa",
            threshold=3.0,
            true_branch=DecisionNode(
                node_id="CHECK_SEM",
                metric="semester",
                threshold=6,
                true_branch=DecisionNode(
                    node_id="CHECK_SKILLS",
                    metric="skill_coverage",
                    threshold=0.5,
                    true_branch=DecisionNode(
                        node_id="CHECK_EXP",
                        metric="experience_months",
                        threshold=3,
                        true_branch=DecisionNode(node_id="LEAF_FAST_TRACK", verdict="FAST_TRACK"),
                        false_branch=DecisionNode(node_id="LEAF_STANDARD", verdict="STANDARD_MATCH"),
                    ),
                    false_branch=DecisionNode(node_id="LEAF_UPSKILL", verdict="NEEDS_UPSKILL"),
                ),
                false_branch=DecisionNode(node_id="LEAF_EARLY", verdict="WAIT_FOR_SEMESTER_6"),
            ),
            false_branch=DecisionNode(node_id="LEAF_REJECT", verdict="BELOW_CGPA_CUTOFF"),
        )

    def test_all_verdict_paths(self):
        req = ("Python", "FastAPI", "Docker", "SQL")
        cases = [
            (StudentProfile("S1", "A One", "a@u.edu", 3.6, 7, 6, ("Python", "FastAPI")), "FAST_TRACK",
             ("ROOT_CGPA", "CHECK_SEM", "CHECK_SKILLS", "CHECK_EXP", "LEAF_FAST_TRACK")),
            (StudentProfile("S2", "B Two", "b@u.edu", 3.6, 7, 0, ("Python", "FastAPI")), "STANDARD_MATCH",
             ("ROOT_CGPA", "CHECK_SEM", "CHECK_SKILLS", "CHECK_EXP", "LEAF_STANDARD")),
            (StudentProfile("S3", "C Three", "c@u.edu", 3.6, 7, 0, ("Python",)), "NEEDS_UPSKILL",
             ("ROOT_CGPA", "CHECK_SEM", "CHECK_SKILLS", "LEAF_UPSKILL")),
            (StudentProfile("S4", "D Four", "d@u.edu", 3.6, 4, 0, ("Python",)), "WAIT_FOR_SEMESTER_6",
             ("ROOT_CGPA", "CHECK_SEM", "LEAF_EARLY")),
            (StudentProfile("S5", "E Five", "e@u.edu", 2.5, 8, 12, ("Python",)), "BELOW_CGPA_CUTOFF",
             ("ROOT_CGPA", "LEAF_REJECT")),
        ]
        for prof, expected_verdict, expected_trail in cases:
            with self.subTest(student=prof.student_id):
                verdict, trail = evaluate_decision_tree(self.tree, prof, req)
                self.assertEqual(verdict, expected_verdict)
                self.assertEqual(trail, expected_trail)

    def test_malformed_decision_node_rejected(self):
        with self.assertRaises(ContractViolation):
            DecisionNode(node_id="BAD", metric="cgpa", threshold=3.0)  # missing branches
        with self.assertRaises(ContractViolation):
            DecisionNode(
                node_id="BAD_LEAF",
                verdict="OK",
                true_branch=DecisionNode(node_id="L", verdict="X"),
            )


if __name__ == "__main__":
    unittest.main()
