"""Recursive search, pathway routing, and decision-tree evaluation for InternHub (Phase 1).

Implements three domain-relevant recursive algorithms with explicit base cases,
cycle guards, runtime assertions, and documented termination guarantees:

1. ``find_career_pathway`` — Recursive DFS locating a prerequisite skill learning path
   from a student's existing skills to a target skill set.
2. ``route_best_internship_chain`` — Recursive backtracking search computing the
   highest-scoring ordered progression of internships without repeating roles.
3. ``evaluate_decision_tree`` — Recursive evaluation over an immutable triage
   decision tree returning an eligibility verdict and recommendation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping, Optional, Tuple

from .contracts import ContractViolation, InternshipCriteria, StudentProfile, ensure, require


@dataclass(frozen=True)
class SkillGraph:
    """Immutable directed graph mapping each skill to its follow-up unlockable skills."""

    adjacency: Mapping[str, Tuple[str, ...]]

    def __post_init__(self) -> None:
        """Validate and freeze the adjacency mapping defensively.

        Preconditions:
            adjacency is a mapping from non-empty skill strings to iterables of skill strings.
        Postconditions:
            Keys are normalized to lowercase strings, values are immutable tuples, and
            ``self.adjacency`` is a read-only ``MappingProxyType``.

        Raises (@throws):
            ContractViolation: If adjacency structure is invalid.
        """
        require(isinstance(self.adjacency, Mapping), "adjacency must be a mapping")
        frozen: dict[str, Tuple[str, ...]] = {}
        for src, neighbors in self.adjacency.items():
            require(isinstance(src, str) and bool(src.strip()), "skill node key must be non-empty str")
            require(
                isinstance(neighbors, Iterable) and not isinstance(neighbors, (str, bytes)),
                "neighbors must be a collection of strings",
            )
            cleaned: list[str] = []
            seen: set[str] = set()
            for nbr in neighbors:
                require(isinstance(nbr, str) and bool(nbr.strip()), "neighbor skill must be non-empty str")
                norm = nbr.strip().casefold()
                if norm not in seen:
                    seen.add(norm)
                    cleaned.append(norm)
            frozen[src.strip().casefold()] = tuple(cleaned)
        object.__setattr__(self, "adjacency", MappingProxyType(frozen))
        ensure(isinstance(self.adjacency, MappingProxyType), "adjacency must be read-only")

    def neighbors_of(self, skill: str) -> Tuple[str, ...]:
        """Return an immutable tuple of skills directly reachable from ``skill``.

        Preconditions:
            skill is a non-empty string.
        Postconditions:
            Returns a tuple (possibly empty) of normalized neighbor skill names.

        Args (@param):
            skill: Source skill identifier.
        Returns (@return):
            Immutable tuple of adjacent skill names.
        Raises (@throws):
            ContractViolation: If ``skill`` is empty or not a string.
        """
        require(isinstance(skill, str) and bool(skill.strip()), "skill must be a non-empty string")
        return tuple(self.adjacency.get(skill.strip().casefold(), ()))

    def all_nodes(self) -> frozenset[str]:
        """Return the finite set of all node names appearing as sources or targets.

        Returns (@return):
            Immutable ``frozenset`` of normalized skill identifiers.
        """
        nodes: set[str] = set(self.adjacency.keys())
        for nbrs in self.adjacency.values():
            nodes.update(nbrs)
        return frozenset(nodes)


def _dfs_shortest_skill_path(
    graph: SkillGraph,
    current: str,
    target: str,
    visited: frozenset[str],
    remaining_depth: int,
) -> Optional[Tuple[str, ...]]:
    """Recursive DFS helper with cycle guard and strictly decreasing depth variant.

    Base cases:
        1. ``current == target`` -> return ``(current,)``.
        2. ``remaining_depth == 0`` -> return ``None``.
        3. No unvisited neighbor reaches ``target`` -> return ``None``.

    Termination variant:
        ``remaining_depth`` strictly decreases by 1 on every recursive call, and
        ``|V \\ visited|`` strictly decreases by 1 (since ``current`` is added to
        ``visited`` before descending). Both are bounded below by 0.
    """
    assert remaining_depth >= 0, "depth variant must never become negative"
    assert current in visited, "current node must be recorded in visited to prevent cycles"

    if current == target:
        return (current,)
    if remaining_depth == 0:
        return None

    best_path: Optional[Tuple[str, ...]] = None
    for nxt in graph.neighbors_of(current):
        if nxt in visited:
            continue
        sub = _dfs_shortest_skill_path(
            graph,
            nxt,
            target,
            visited | {nxt},
            remaining_depth - 1,
        )
        if sub is not None:
            candidate = (current,) + sub
            if best_path is None or len(candidate) < len(best_path):
                best_path = candidate
    return best_path


def find_career_pathway(
    graph: SkillGraph,
    current_skills: Iterable[str],
    target_skill: str,
    max_depth: int = 6,
) -> Tuple[str, ...]:
    """Find a shortest prerequisite learning path from a student's skills to a target skill.

    Note:
        Fixes baseline Bug #3 by enforcing cycle prevention via an immutable ``frozenset``
        visited set and bounded recursion depth.

    Preconditions:
        graph is a ``SkillGraph``; current_skills is a non-string iterable of strings;
        target_skill is a non-empty string; max_depth is a strict integer >= 0.
    Postconditions:
        Returns an empty tuple ``()`` if no path exists within ``max_depth`` hops.
        If non-empty, ``result[-1] == target_skill.strip().casefold()``,
        ``result[0]`` is a normalized member of ``current_skills``, every consecutive pair
        ``(result[i], result[i+1])`` is a directed edge in ``graph``, and
        ``len(result) - 1 <= max_depth``.

    Args (@param):
        graph: Immutable prerequisite skill graph.
        current_skills: Skills already possessed by the student.
        target_skill: Desired skill required for an internship.
        max_depth: Maximum number of prerequisite hops allowed (default 6).
    Returns (@return):
        Immutable tuple representing the shortest skill pathway, or ``()`` if unreachable.
    Raises (@throws):
        ContractViolation: If any precondition fails.
    """
    require(isinstance(graph, SkillGraph), "graph must be a SkillGraph instance")
    require(
        isinstance(current_skills, Iterable) and not isinstance(current_skills, (str, bytes)),
        "current_skills must be an iterable of strings",
    )
    require(isinstance(target_skill, str) and bool(target_skill.strip()), "target_skill must be non-empty")
    require(isinstance(max_depth, int) and not isinstance(max_depth, bool) and max_depth >= 0,
            "max_depth must be a non-negative integer")

    target_norm = target_skill.strip().casefold()
    starts = tuple(dict.fromkeys(
        s.strip().casefold() for s in current_skills if isinstance(s, str) and s.strip()
    ))
    if not starts:
        return ()
    if target_norm in starts:
        return (target_norm,)

    best: Optional[Tuple[str, ...]] = None
    for start in starts:
        candidate = _dfs_shortest_skill_path(
            graph,
            start,
            target_norm,
            frozenset({start}),
            max_depth,
        )
        if candidate is not None and (best is None or len(candidate) < len(best)):
            best = candidate

    result = best if best is not None else ()
    ensure(
        not result or (result[-1] == target_norm and len(result) - 1 <= max_depth),
        "returned pathway must end at target_skill and respect max_depth",
    )
    return result


def route_best_internship_chain(
    profile: StudentProfile,
    candidates: Iterable[InternshipCriteria],
    vector_scores: Mapping[str, float],
    max_steps: int = 3,
    visited_job_ids: frozenset[str] = frozenset(),
) -> Tuple[Tuple[str, ...], int]:
    """Select the highest-scoring ordered chain of distinct internships via recursive backtracking.

    Simulates a student completing an eligible internship, gaining its required skills,
    and then unlocking subsequent internships in the chain.

    Base cases:
        1. ``max_steps == 0`` -> return ``((), 0)``.
        2. No unvisited candidate satisfies ``profile.meets_thresholds(c)`` -> return ``((), 0)``.

    Termination variant:
        On every recursive call, ``max_steps`` strictly decreases by 1 AND the number
        of unvisited candidates ``|remaining|`` strictly decreases by at least 1.

    Preconditions:
        profile is a valid ``StudentProfile``; candidates is an iterable of
        ``InternshipCriteria``; vector_scores maps job_id -> float in [-1.0, 1.0];
        max_steps is a strict integer >= 0; visited_job_ids is a frozenset of strings.
    Postconditions:
        Returned tuple is ``(job_id_chain, total_score)`` where ``len(job_id_chain) <= max_steps``,
        all job IDs are distinct and disjoint from ``visited_job_ids``, and ``total_score >= 0``.

    Args (@param):
        profile: Current validated student profile.
        candidates: Candidate internship criteria objects.
        vector_scores: Mapping of ``job_id`` to cosine similarity score in ``[-1.0, 1.0]``.
        max_steps: Maximum chain length (default 3).
        visited_job_ids: Already-selected job IDs excluded from consideration.
    Returns (@return):
        Pair ``(ordered_job_ids, cumulative_match_score)``.
    Raises (@throws):
        ContractViolation: If any precondition is violated.
    """
    require(isinstance(profile, StudentProfile), "profile must be a StudentProfile instance")
    require(isinstance(vector_scores, Mapping), "vector_scores must be a mapping")
    require(isinstance(max_steps, int) and not isinstance(max_steps, bool) and max_steps >= 0,
            "max_steps must be a non-negative integer")
    require(isinstance(visited_job_ids, frozenset), "visited_job_ids must be a frozenset")

    cand_tuple = tuple(candidates)
    for c in cand_tuple:
        require(isinstance(c, InternshipCriteria), "all candidates must be InternshipCriteria instances")

    assert max_steps >= 0, "max_steps variant must remain non-negative"

    if max_steps == 0 or not cand_tuple:
        return ((), 0)

    best_chain: Tuple[str, ...] = ()
    best_total = 0

    for idx, job in enumerate(cand_tuple):
        if job.job_id in visited_job_ids:
            continue
        if not profile.meets_thresholds(job):
            continue

        vec_score = vector_scores.get(job.job_id, 0.0)
        step_score = profile.compute_match_score(job.required_skills, vec_score)
        if step_score < job.min_match_score:
            continue

        # Simulate skill acquisition after completing this internship (immutable replacement).
        augmented_skills = tuple(dict.fromkeys(profile.skills + job.required_skills))
        next_profile = StudentProfile(
            student_id=profile.student_id,
            full_name=profile.full_name,
            email=profile.email,
            cgpa=profile.cgpa,
            semester=profile.semester,
            experience_months=min(120, profile.experience_months + 3),
            skills=augmented_skills,
        )
        rest_candidates = cand_tuple[:idx] + cand_tuple[idx + 1 :]
        sub_chain, sub_score = route_best_internship_chain(
            next_profile,
            rest_candidates,
            vector_scores,
            max_steps=max_steps - 1,
            visited_job_ids=visited_job_ids | {job.job_id},
        )
        total = step_score + sub_score
        if total > best_total or (total == best_total and len(sub_chain) + 1 < len(best_chain)):
            best_total = total
            best_chain = (job.job_id,) + sub_chain

    ensure(len(best_chain) <= max_steps, "chain length must not exceed max_steps")
    ensure(len(set(best_chain)) == len(best_chain), "chain must not repeat internships")
    ensure(best_total >= 0, "cumulative chain score must be non-negative")
    return (best_chain, best_total)


_TREE_METRICS: frozenset[str] = frozenset({"cgpa", "semester", "experience_months", "skill_coverage"})


@dataclass(frozen=True)
class DecisionNode:
    """Immutable node of a binary eligibility triage decision tree.

    A node is either:
    - a **leaf node** (``verdict`` is non-None and ``true_branch``/``false_branch`` are None), or
    - an **internal node** (``metric``, ``threshold``, ``true_branch``, and ``false_branch``
      are all set, and ``verdict`` is None).
    """

    node_id: str
    metric: Optional[str] = None
    threshold: Optional[float] = None
    true_branch: Optional["DecisionNode"] = None
    false_branch: Optional["DecisionNode"] = None
    verdict: Optional[str] = None

    def __post_init__(self) -> None:
        """Validate structural well-formedness of leaf vs internal decision nodes.

        Preconditions:
            node_id is a non-empty string; node satisfies either the leaf shape or
            the internal branch shape exclusively.
        Postconditions:
            Node is guaranteed to be strictly acyclic by immutable construction.

        Raises (@throws):
            ContractViolation: If node configuration is ambiguous or malformed.
        """
        require(isinstance(self.node_id, str) and bool(self.node_id.strip()), "node_id must be non-empty")
        is_leaf = self.verdict is not None
        if is_leaf:
            require(isinstance(self.verdict, str) and bool(self.verdict.strip()), "verdict must be non-empty")
            require(
                self.true_branch is None and self.false_branch is None,
                "leaf node cannot have child branches",
            )
        else:
            require(self.metric in _TREE_METRICS, f"metric must be one of {sorted(_TREE_METRICS)}")
            require(
                isinstance(self.threshold, (int, float))
                and not isinstance(self.threshold, bool)
                and math.isfinite(float(self.threshold)),
                "internal node threshold must be a finite number",
            )
            require(
                isinstance(self.true_branch, DecisionNode)
                and isinstance(self.false_branch, DecisionNode),
                "internal node must have both true_branch and false_branch DecisionNodes",
            )

    def is_leaf(self) -> bool:
        """Return True when this node is a terminal verdict leaf.

        Postconditions:
            Returns True iff ``self.verdict is not None``.

        Returns (@return):
            Boolean leaf indicator.
        """
        return self.verdict is not None


def evaluate_decision_tree(
    node: DecisionNode,
    profile: StudentProfile,
    required_skills: Iterable[str] = (),
) -> Tuple[str, Tuple[str, ...]]:
    """Recursively evaluate a student profile against an immutable triage decision tree.

    Base case:
        ``node.is_leaf()`` -> return ``(node.verdict, (node.node_id,))``.

    Termination variant:
        Tree height strictly decreases by 1 at every recursive step because frozen
        ``DecisionNode`` instances form a finite directed acyclic tree.

    Preconditions:
        node is a valid ``DecisionNode``; profile is a valid ``StudentProfile``;
        required_skills is a non-string iterable of valid skill strings.
    Postconditions:
        Returns ``(verdict, traversed_node_ids)`` where ``verdict`` is non-empty and
        ``traversed_node_ids`` begins with ``node.node_id``.

    Args (@param):
        node: Root of the decision subtree to evaluate.
        profile: Validated student profile under evaluation.
        required_skills: Optional target skills used if a node tests ``skill_coverage``.
    Returns (@return):
        Pair ``(final_verdict, tuple_of_visited_node_ids)``.
    Raises (@throws):
        ContractViolation: If any precondition fails.
    """
    require(isinstance(node, DecisionNode), "node must be a DecisionNode instance")
    require(isinstance(profile, StudentProfile), "profile must be a StudentProfile instance")

    if node.is_leaf():
        assert node.verdict is not None
        return (node.verdict, (node.node_id,))

    assert node.metric is not None and node.threshold is not None
    assert node.true_branch is not None and node.false_branch is not None

    if node.metric == "cgpa":
        actual = float(profile.cgpa)
    elif node.metric == "semester":
        actual = float(profile.semester)
    elif node.metric == "experience_months":
        actual = float(profile.experience_months)
    else:
        actual = profile.skill_coverage(required_skills)

    chosen = node.true_branch if actual >= float(node.threshold) else node.false_branch
    verdict, trail = evaluate_decision_tree(chosen, profile, required_skills)
    full_trail = (node.node_id,) + trail
    ensure(bool(verdict) and full_trail[0] == node.node_id, "decision tree postcondition failed")
    return (verdict, full_trail)
