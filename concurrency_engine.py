import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Set, Tuple


class AtomicCounter:
    """Thread-safe integer counter (Python equivalent of Java's AtomicInteger)."""

    def __init__(self, initial: int = 0) -> None:
        self._value = initial
        self._lock = threading.Lock()

    def increment_and_get(self, delta: int = 1) -> int:
        with self._lock:
            self._value += delta
            return self._value

    def get(self) -> int:
        with self._lock:
            return self._value


class ThreadSafeMatchRepository:
    """
    Shared in-memory repository accessed concurrently by multiple workers.
    Uses explicit locking (threading.RLock) to prevent race conditions
    and duplicate (student_id, job_id) match insertions.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._matches: List[Dict[str, Any]] = []
        self._seen_pairs: Set[Tuple[str, str]] = set()
        self._worker_logs: List[Dict[str, Any]] = []

        # Atomic telemetry counters
        self.events_ingested = AtomicCounter(0)
        self.events_processed = AtomicCounter(0)
        self.matches_saved = AtomicCounter(0)
        self.duplicates_blocked = AtomicCounter(0)

    def try_add_match(self, match: Dict[str, Any], worker_name: str) -> bool:
        """
        Atomically checks for duplicates and stores the match.
        Returns True if saved, False if blocked as a duplicate.
        """
        pair_key = (str(match["student_id"]), str(match["job_id"]))

        with self._lock:
            if pair_key in self._seen_pairs:
                self.duplicates_blocked.increment_and_get()
                return False

            self._seen_pairs.add(pair_key)
            record = {
                **match,
                "saved_by_worker": worker_name,
                "saved_at": datetime.now(timezone.utc).isoformat(),
            }
            self._matches.append(record)
            self.matches_saved.increment_and_get()
            return True

    def log_event(self, worker_name: str, message: str) -> None:
        with self._lock:
            self._worker_logs.append({
                "worker": worker_name,
                "message": message,
                "ts": datetime.now(timezone.utc).isoformat(),
            })

    def snapshot(self) -> Dict[str, Any]:
        """Returns a thread-safe copy of the current repository state."""
        with self._lock:
            return {
                "events_ingested": self.events_ingested.get(),
                "events_processed": self.events_processed.get(),
                "matches_saved": self.matches_saved.get(),
                "duplicates_blocked": self.duplicates_blocked.get(),
                "matches": list(self._matches),
                "recent_logs": list(self._worker_logs[-20:]),
            }