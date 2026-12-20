import queue
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List

from concurrency_engine import ThreadSafeMatchRepository
from dsl_ast_engine import DSLExecutionEngine


class ZoneAgentWorker:
    """Worker thread that drains a live event queue and evaluates AST DSL rules."""

    # @requires: worker_name is non-empty str; event_queue, repo, dsl_engine are non-null
    # @effects: initializes worker bound to the shared queue, repository, and DSL engine
    def __init__(
        self,
        worker_name: str,
        event_queue: "queue.Queue[Dict[str, Any]]",
        repo: ThreadSafeMatchRepository,
        dsl_engine: DSLExecutionEngine,
    ) -> None:
        self.worker_name = worker_name
        self.event_queue = event_queue
        self.repo = repo
        self.dsl_engine = dsl_engine

    # @requires: event_queue is initialized
    # @effects: drains events until queue is empty and returns count of processed events (>= 0)
    def run(self) -> int:
        processed = 0
        while True:
            try:
                event = self.event_queue.get(timeout=0.2)
            except queue.Empty:
                break

            try:
                self._process_event(event)
                processed += 1
            finally:
                self.event_queue.task_done()
        return processed

    # @requires: event is a dict containing 'student' and 'job' dicts
    # @effects: evaluates DSL policy, increments events_processed, and safely saves or logs match
    def _process_event(self, event: Dict[str, Any]) -> None:
        time.sleep(0.05)
        student = event["student"]
        job = event["job"]
        policy = job.get("dsl_policy", "").strip()

        # 1. Execute AST DSL rule dynamically
        rule = self.dsl_engine.compile(policy) if policy else None
        result = self.dsl_engine.execute(rule, student) if rule else None

        # 2. Compute score (base + AST BOOST delta)
        base_score = int(event.get("base_score", 70))
        delta = result.score_delta if result else 0
        final_score = max(0, min(100, base_score + delta))
        passed = (result.passed if result else True) and final_score >= 65

        self.repo.events_processed.increment_and_get()

        # 3. Thread-safe save with duplicate protection
        if passed:
            match = {
                "student_id": student["student_id"],
                "job_id": job["job_id"],
                "student_name": student.get("name", "Student"),
                "job_title": job.get("title", "Internship"),
                "score": final_score,
                "dsl_action": result.action_taken if result else "ACCEPT",
            }
            saved = self.repo.try_add_match(match, self.worker_name)
            status = "SAVED" if saved else "DUPLICATE_BLOCKED"
            self.repo.log_event(
                self.worker_name,
                f"{status}: ({student['student_id']}, {job['job_id']}) score={final_score}",
            )
        else:
            self.repo.log_event(
                self.worker_name,
                f"REJECTED: ({student['student_id']}, {job['job_id']}) action={result.action_taken if result else 'LOW_SCORE'}",
            )


# @requires: events is a list of event dicts; num_workers is an int >= 1
# @effects: processes all events concurrently across num_workers threads and returns final repo snapshot
def run_concurrent_stream(
    events: List[Dict[str, Any]],
    num_workers: int = 4,
) -> Dict[str, Any]:
    """Feeds events into a shared queue and processes them with N parallel workers."""
    event_queue: "queue.Queue[Dict[str, Any]]" = queue.Queue()
    repo = ThreadSafeMatchRepository()
    dsl_engine = DSLExecutionEngine()

    for ev in events:
        event_queue.put(ev)
        repo.events_ingested.increment_and_get()

    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        workers = [
            ZoneAgentWorker(f"ZoneAgentWorker-{i + 1}", event_queue, repo, dsl_engine)
            for i in range(num_workers)
        ]
        futures = [pool.submit(w.run) for w in workers]
        worker_counts = {w.worker_name: f.result() for w, f in zip(workers, futures)}

    snapshot = repo.snapshot()
    snapshot["worker_counts"] = worker_counts
    return snapshot