import copy
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Set, Tuple


# @requires: condition is bool, message is non-empty str
# @effects: raises ValueError if condition is False
def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"Precondition violated: {message}")


# @requires: condition is bool, message is non-empty str
# @effects: raises AssertionError if condition is False
def _ensure(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(f"Postcondition violated: {message}")


class AtomicCounter:
    """Thread-safe integer counter (Python equivalent of Java's AtomicInteger)."""

    # @requires: initial is an int >= 0
    # @effects: initializes counter to initial
    def __init__(self, initial: int = 0) -> None:
        _require(isinstance(initial, int) and initial >= 0, "initial must be >= 0.")
        self._value = initial
        self._lock = threading.Lock()
        _ensure(self._value == initial, "Counter failed to initialize.")

    # @requires: delta is an int >= 0
    # @effects: atomically adds delta and returns updated value
    def increment_and_get(self, delta: int = 1) -> int:
        _require(isinstance(delta, int) and delta >= 0, "delta must be >= 0.")
        with self._lock:
            before = self._value
            self._value += delta
            result = self._value
        _ensure(result == before + delta, "AtomicCounter postcondition failed.")
        return result

    # @requires: none
    # @effects: returns current counter value safely
    def get(self) -> int:
        with self._lock:
            return self._value


class ThreadSafeMatchRepository:
    """
    Shared in-memory repository accessed concurrently by multiple workers.
    AF: unique matches in _matches keyed by _seen_pairs, plus audit _worker_logs.
    RI: len(_seen_pairs) == len(_matches)
    """

    # @requires: none
    # @effects: creates empty repository with RLock and zeroed counters
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._matches: List[Dict[str, Any]] = []
        self._seen_pairs: Set[Tuple[str, str]] = set()
        self._worker_logs: List[Dict[str, Any]] = []

        self.events_ingested = AtomicCounter(0)
        self.events_processed = AtomicCounter(0)
        self.matches_saved = AtomicCounter(0)
        self.duplicates_blocked = AtomicCounter(0)

    # @requires: caller holds self._lock
    # @effects: returns True iff RI holds
    def _check_rep(self) -> bool:
        return len(self._seen_pairs) == len(self._matches)

    # @requires: match has non-empty student_id & job_id; worker_name non-empty
    # @effects: stores deep copy and returns True if new pair; else blocks duplicate and returns False
    def try_add_match(self, match: Dict[str, Any], worker_name: str) -> bool:
        _require(isinstance(match, dict), "match must be a dict.")
        _require(bool(str(match.get("student_id", "")).strip()), "student_id required.")
        _require(bool(str(match.get("job_id", "")).strip()), "job_id required.")
        _require(isinstance(worker_name, str) and bool(worker_name.strip()), "worker_name required.")

        pair_key = (str(match["student_id"]), str(match["job_id"]))

        with self._lock:
            assert self._check_rep(), "RI violated at entry."
            if pair_key in self._seen_pairs:
                self.duplicates_blocked.increment_and_get()
                return False

            self._seen_pairs.add(pair_key)
            record = copy.deepcopy(match)
            record["saved_by_worker"] = worker_name
            record["saved_at"] = datetime.now(timezone.utc).isoformat()
            self._matches.append(record)
            self.matches_saved.increment_and_get()
            assert self._check_rep(), "RI violated at exit."
            return True

    # @requires: worker_name is non-empty str; message is str
    # @effects: appends timestamped log entry atomically
    def log_event(self, worker_name: str, message: str) -> None:
        _require(bool(str(worker_name).strip()), "worker_name required.")
        _require(isinstance(message, str), "message must be str.")
        with self._lock:
            self._worker_logs.append({
                "worker": worker_name,
                "message": message,
                "ts": datetime.now(timezone.utc).isoformat(),
            })

    # @requires: none
    # @effects: returns a deep-copied snapshot dict (no rep exposure)
    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            assert self._check_rep(), "RI violated during snapshot."
            return {
                "events_ingested": self.events_ingested.get(),
                "events_processed": self.events_processed.get(),
                "matches_saved": self.matches_saved.get(),
                "duplicates_blocked": self.duplicates_blocked.get(),
                "matches": copy.deepcopy(self._matches),
                "recent_logs": copy.deepcopy(self._worker_logs[-20:]),
            }