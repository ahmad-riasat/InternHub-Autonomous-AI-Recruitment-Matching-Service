"""Bug Fix Sprint regression suite: reproduces all 3 baseline bugs and verifies fixes."""

import unittest

from internhub.baseline_bugs import (
    buggy_compute_match_score,
    buggy_find_skill_path_no_cycle_guard,
    buggy_validate_cgpa,
)
from internhub.contracts import ContractViolation, StudentProfile, validate_cgpa
from internhub.routing import SkillGraph, find_career_pathway


class BugFixSprintTests(unittest.TestCase):
    """Pairs each baseline bug reproduction with its verified Phase 1 fix."""

    def test_bug1_cgpa_rounding_bypass_reproduced_and_fixed(self):
        # Reproduce Bug #1: 4.001 silently rounds to 4.00 and bypasses upper bound check.
        buggy_result = buggy_validate_cgpa(4.001)
        self.assertEqual(buggy_result, 4.0)

        # Verify Fix #1: strict pre-round contract validation rejects 4.001.
        with self.assertRaises(ContractViolation):
            validate_cgpa(4.001)

    def test_bug2_match_score_negative_and_duplicate_inflation_reproduced_and_fixed(self):
        # Reproduce Bug #2a: negative vector score yields negative match percentage.
        neg_score = buggy_compute_match_score(["Java"], ["Python"], vector_score=-0.8)
        self.assertLess(neg_score, 0)

        # Reproduce Bug #2b: duplicate required skill inflates coverage ratio.
        dup_score = buggy_compute_match_score(["Python"], ["Python", "python", "Docker"], vector_score=0.5)
        dedup_expected = round(0.5 * 55 + 0.5 * 45)  # 1 of 2 unique skills -> 50
        self.assertNotEqual(dup_score, dedup_expected)

        # Verify Fix #2: bounded [0, 100] score with case-insensitive deduplication.
        profile = StudentProfile("STU-BUG", "Test User", "t@uni.edu.pk", 3.5, 6, 0, ("Python",))
        self.assertEqual(profile.compute_match_score(["Docker"], -0.8), 0)
        self.assertEqual(profile.compute_match_score(["Python", "python", "Docker"], 0.5), dedup_expected)

    def test_bug3_recursive_cycle_infinite_recursion_reproduced_and_fixed(self):
        cyclic = {"docker": ("kubernetes",), "kubernetes": ("docker",)}
        # Reproduce Bug #3: unguarded recursive DFS hits RecursionError on cycle.
        with self.assertRaises(RecursionError):
            buggy_find_skill_path_no_cycle_guard(cyclic, "docker", "rust")

        # Verify Fix #3: cycle-guarded SkillGraph DFS terminates and returns ().
        graph = SkillGraph(cyclic)
        self.assertEqual(find_career_pathway(graph, ["docker"], "rust", max_depth=6), ())


if __name__ == "__main__":
    unittest.main()
