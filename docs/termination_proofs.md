# Termination Proofs for Phase 1 Recursive Algorithms

Every recursive function in `src/internhub/routing.py` is proven to terminate for all inputs satisfying its preconditions by identifying (1) base cases, (2) a well-founded decreasing measure (variant) bounded below by `0`, and (3) structural finiteness.

---

## 1. `_dfs_shortest_skill_path` (called by `find_career_pathway`)

### Signature
```python
_dfs_shortest_skill_path(graph, current, target, visited, remaining_depth)
```

### Base Cases
1. **Success:** `current == target` → returns `(current,)` immediately (0 recursive calls).
2. **Depth Exhausted:** `remaining_depth == 0` → returns `None` immediately (0 recursive calls).
3. **Dead End:** Every neighbor `nxt` in `graph.neighbors_of(current)` is already in `visited` → loop executes 0 recursive calls and returns `None`.

### Well-Founded Termination Measure (Variant)
Let:
- `d = remaining_depth` (`d >= 0`, enforced by precondition `max_depth >= 0` and `assert remaining_depth >= 0`)
- `u = |V \ visited|` where `V = graph.all_nodes()` is finite.

**Proof by induction on `d`:**
- Because `SkillGraph` is immutable and constructed from a finite mapping, `V` is finite and `graph.neighbors_of(current)` is finite.
- Before each recursive call with neighbor `nxt`:
  - Guard `if nxt in visited: continue` ensures `nxt ∉ visited`, so `|V \ (visited ∪ {nxt})| = u - 1 < u`.
  - The recursive call receives `remaining_depth - 1 = d - 1 < d`.
- Since `d` is a non-negative integer that strictly decreases by `1` on every call and stops at `d = 0`, the maximum recursion depth is strictly bounded by `min(max_depth, |V| - 1)`.
- Even on **cyclic graphs** (e.g., `docker -> kubernetes -> docker`), the `visited` `frozenset` prevents revisiting any node along an active path, ruling out infinite loops.
- **Conclusion:** Always terminates in finite steps. $\blacksquare$

---

## 2. `route_best_internship_chain`

### Signature
```python
route_best_internship_chain(profile, candidates, vector_scores, max_steps, visited_job_ids)
```

### Base Cases
1. **Step Budget Exhausted:** `max_steps == 0` → returns `((), 0)`.
2. **No Candidates Left:** `len(cand_tuple) == 0` → returns `((), 0)`.
3. **No Eligible Unvisited Candidates:** Loop skips every candidate → returns `((), 0)`.

### Well-Founded Termination Measure (Variant)
Let `m = max_steps` and `n = len(cand_tuple)`.

**Proof:**
- Preconditions guarantee `m` is a non-negative integer and `cand_tuple` is a finite tuple of `InternshipCriteria`.
- On every recursive call, the chosen job at index `idx` is removed from `rest_candidates = cand_tuple[:idx] + cand_tuple[idx+1:]`, giving `n' = n - 1 < n`.
- Simultaneously, `max_steps` becomes `m' = m - 1 < m`, and `visited_job_ids` grows strictly by 1 (`visited_job_ids | {job.job_id}`).
- Both `m` and `n` are integers bounded below by `0`, so the recursion depth is strictly bounded by `min(max_steps, len(candidates))`.
- The branching factor is bounded by `n` at level 0, `n-1` at level 1, etc. (finite search tree with at most $n! / (n - m)!$ nodes).
- **Conclusion:** Always terminates in finite steps. $\blacksquare$

---

## 3. `evaluate_decision_tree`

### Signature
```python
evaluate_decision_tree(node, profile, required_skills)
```

### Base Case
1. **Leaf Reached:** `node.is_leaf()` is `True` (`node.verdict is not None`) → returns `(node.verdict, (node.node_id,))`.

### Well-Founded Termination Measure (Variant)
Let `h(node)` be the height of the subtree rooted at `node`:
- `h(leaf) = 0`
- `h(internal) = 1 + max(h(true_branch), h(false_branch))`

**Proof by structural induction:**
- `DecisionNode` is `@dataclass(frozen=True)`. Because an internal node requires both `true_branch` and `false_branch` to already exist as valid `DecisionNode` instances before it can be constructed, cycles are **structurally impossible** — every constructed `DecisionNode` is guaranteed to be a finite rooted directed acyclic tree.
- Every recursive call descends strictly to either `node.true_branch` or `node.false_branch`, satisfying `h(child) <= h(node) - 1 < h(node)`.
- Since `h(node) >= 0` is finite, evaluation reaches a leaf in at most `h(root)` steps.
- **Conclusion:** Always terminates in finite steps. $\blacksquare$
