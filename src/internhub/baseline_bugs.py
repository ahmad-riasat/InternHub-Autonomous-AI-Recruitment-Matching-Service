"""Isolated baseline buggy implementations kept ONLY for Bug Fix Sprint reproduction.

These functions mirror the exact defective patterns identified in the original
InternHub baseline codebase so that ``tests/test_bugfixes.py`` can reproduce
each failure deterministically with runtime assertions and verify the fixed
counterparts in ``contracts.py`` and ``routing.py``.

DO NOT call these functions in production code.
"""

from __future__ import annotations

import re
from typing import Iterable, Mapping, Optional, Tuple


_BASELINE_CGPA_RX = r"^(?:[0-3](?:\.[0-9]{1,2})?|4(?:\.0{1,2})?)$"


def buggy_validate_cgpa(value: float | str) -> float:
    """BUG #1 (from original schemas.py ``v_cgpa``): formats float before checking range.

    Because ``f"{float(4.001):.2f}"`` produces ``"4.00"``, out-of-range values
    such as ``4.001`` or ``4.004`` silently bypass the regex upper bound.
    """
    raw = f"{float(value):.2f}" if isinstance(value, (int, float)) else str(value or "").strip()
    if not re.match(_BASELINE_CGPA_RX, raw):
        raise ValueError(f"Invalid CGPA '{value}'")
    return round(float(raw), 2)


def buggy_compute_match_score(
    student_skills: Iterable[str],
    required_skills: list[str],
    vector_score: float,
) -> int:
    """BUG #2 (from original recruitment_agent.py line 122): unclamped & un-deduplicated score.

    Two defects occur together:
    1. No lower-bound clamp (``max(0, ...)``), so a negative cosine similarity
       produces a negative percentage violating the ``[0, 100]`` invariant.
    2. ``required_skills`` is not deduplicated case-insensitively, so duplicate
       entries distort coverage weighting.
    """
    have = {s.lower() for s in student_skills}
    matched = [s for s in required_skills if s.lower() in have]
    return min(100, round(vector_score * 55 + ((len(matched) / len(required_skills)) if required_skills else 1.0) * 45))


def buggy_find_skill_path_no_cycle_guard(
    adjacency: Mapping[str, Tuple[str, ...]],
    current: str,
    target: str,
) -> Optional[Tuple[str, ...]]:
    """BUG #3: recursive DFS without a visited set enters infinite recursion on cycles."""
    if current == target:
        return (current,)
    for nxt in adjacency.get(current, ()):
        sub = buggy_find_skill_path_no_cycle_guard(adjacency, nxt, target)
        if sub is not None:
            return (current,) + sub
    return None
