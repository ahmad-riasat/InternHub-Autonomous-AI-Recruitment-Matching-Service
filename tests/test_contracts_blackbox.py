"""Blackbox tests using Equivalence Partitioning and Boundary Value Analysis (BVA)."""

import math
import unittest

from internhub.contracts import (
    ContractViolation,
    InternshipCriteria,
    StudentProfile,
    validate_cgpa,
    validate_duration,
    validate_email,
    validate_experience_months,
    validate_mode,
    validate_phone,
    validate_semester,
    validate_skill_list,
)


def _sample_profile(**overrides) -> StudentProfile:
    data = {
        "student_id": "STU-101",
        "full_name": "Ayesha Khan",
        "email": "ayesha.khan@nust.edu.pk",
        "cgpa": 3.65,
        "semester": 7,
        "experience_months": 6,
        "skills": ("Python", "FastAPI", "SQL"),
    }
    data.update(overrides)
    return StudentProfile(**data)


def _sample_criteria(**overrides) -> InternshipCriteria:
    data = {
        "job_id": "JOB-201",
        "title": "Backend AI Intern",
        "min_cgpa": 3.20,
        "target_semester": 6,
        "min_experience_months": 3,
        "required_skills": ("Python", "FastAPI", "Docker"),
        "min_match_score": 65,
    }
    data.update(overrides)
    return InternshipCriteria(**data)


class CgpaPartitionTests(unittest.TestCase):
    """Partitions: (<0.0), [0.0..4.0], (>4.0), non-finite, bool/wrong type."""

    def test_valid_boundaries(self):
        for val, expected in [(0.0, 0.0), (0.01, 0.01), (3.456, 3.46), (3.99, 3.99), (4.0, 4.0)]:
            with self.subTest(val=val):
                self.assertEqual(validate_cgpa(val), expected)

    def test_out_of_range_boundaries_rejected(self):
        for val in (-0.01, -2.5, 4.001, 4.01, 5.0):
            with self.subTest(val=val):
                with self.assertRaises(ContractViolation):
                    validate_cgpa(val)

    def test_non_finite_and_invalid_types_rejected(self):
        for val in (math.nan, math.inf, -math.inf, True, False, "3.5", None):
            with self.subTest(val=val):
                with self.assertRaises(ContractViolation):
                    validate_cgpa(val)


class SemesterAndExperiencePartitionTests(unittest.TestCase):
    """BVA on integer domains: semester [1..10], experience_months [0..120]."""

    def test_semester_valid_boundaries(self):
        for sem in (1, 2, 5, 9, 10):
            with self.subTest(sem=sem):
                self.assertEqual(validate_semester(sem), sem)

    def test_semester_invalid_boundaries_and_types(self):
        for sem in (0, -1, 11, 100, 6.0, True, False, "6"):
            with self.subTest(sem=sem):
                with self.assertRaises(ContractViolation):
                    validate_semester(sem)

    def test_experience_valid_boundaries(self):
        for months in (0, 1, 24, 119, 120):
            with self.subTest(months=months):
                self.assertEqual(validate_experience_months(months), months)

    def test_experience_invalid_boundaries_and_types(self):
        for months in (-1, 121, 1.5, True, "12"):
            with self.subTest(months=months):
                with self.assertRaises(ContractViolation):
                    validate_experience_months(months)


class ContactAndListingValidatorTests(unittest.TestCase):
    """Equivalence classes for email, phone digits [8..15], duration, mode, skills."""

    def test_email_valid_and_invalid(self):
        self.assertEqual(validate_email("  student@uni.edu.pk  "), "student@uni.edu.pk")
        for bad in ("", "   ", "plain", "a@b", "@domain.com", "a@domain.c"):
            with self.subTest(bad=bad):
                with self.assertRaises(ContractViolation):
                    validate_email(bad)

    def test_phone_digit_boundaries(self):
        self.assertEqual(validate_phone("12345678"), "12345678")  # 8 digits (min valid)
        self.assertEqual(validate_phone("+92 300-1234567"), "+92 300-1234567")  # 12 digits
        self.assertEqual(validate_phone("123456789012345"), "123456789012345")  # 15 digits (max valid)
        for bad in ("1234567", "1234567890123456", "abc-12345678", ""):
            with self.subTest(bad=bad):
                with self.assertRaises(ContractViolation):
                    validate_phone(bad)

    def test_duration_and_mode_normalization(self):
        self.assertEqual(validate_duration("3 Months"), "3 Months")
        self.assertEqual(validate_duration("8 weeks"), "8 weeks")
        self.assertEqual(validate_mode("remote"), "Remote")
        self.assertEqual(validate_mode("HYBRID"), "Hybrid")
        with self.assertRaises(ContractViolation):
            validate_duration("0 Months")
        with self.assertRaises(ContractViolation):
            validate_duration("3 Decades")
        with self.assertRaises(ContractViolation):
            validate_mode("Virtual")

    def test_skill_list_deduplicates_case_insensitively(self):
        cleaned = validate_skill_list(["Python", "python", " SQL ", "FastAPI"])
        self.assertEqual(cleaned, ("Python", "SQL", "FastAPI"))
        with self.assertRaises(ContractViolation):
            validate_skill_list("Python")  # bare string must be rejected
        with self.assertRaises(ContractViolation):
            validate_skill_list([], min_count=1)


class StudentProfileContractTests(unittest.TestCase):
    """Blackbox specification tests for StudentProfile and InternshipCriteria."""

    def test_valid_profile_and_readiness(self):
        profile = _sample_profile()
        self.assertTrue(profile.is_valid())
        self.assertGreaterEqual(profile.readiness_index(), 0.0)
        self.assertLessEqual(profile.readiness_index(), 100.0)

    def test_meets_thresholds_exact_boundary(self):
        criteria = _sample_criteria(min_cgpa=3.2, target_semester=6, min_experience_months=3)
        exact = _sample_profile(cgpa=3.2, semester=6, experience_months=3)
        below_cgpa = _sample_profile(cgpa=3.19, semester=6, experience_months=3)
        below_sem = _sample_profile(cgpa=3.2, semester=5, experience_months=3)
        below_exp = _sample_profile(cgpa=3.2, semester=6, experience_months=2)
        self.assertTrue(exact.meets_thresholds(criteria))
        self.assertFalse(below_cgpa.meets_thresholds(criteria))
        self.assertFalse(below_sem.meets_thresholds(criteria))
        self.assertFalse(below_exp.meets_thresholds(criteria))

    def test_skill_coverage_and_empty_required(self):
        profile = _sample_profile(skills=("Python", "Docker"))
        self.assertEqual(profile.skill_coverage([]), 1.0)
        self.assertAlmostEqual(profile.skill_coverage(["python", "PYTHON", "FastAPI"]), 0.5)

    def test_match_score_bounds(self):
        profile = _sample_profile(skills=("Python", "FastAPI", "Docker"))
        self.assertEqual(profile.compute_match_score(["Python", "FastAPI", "Docker"], 1.0), 100)
        self.assertEqual(profile.compute_match_score(["Java"], -1.0), 0)
        with self.assertRaises(ContractViolation):
            profile.compute_match_score(["Python"], 1.01)
        with self.assertRaises(ContractViolation):
            profile.compute_match_score(["Python"], -1.01)


if __name__ == "__main__":
    unittest.main()
