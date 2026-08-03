"""
priority_queue.py
Min Heap implementation for recommending the best service counter.

Uses Python's heapq module to maintain a min-heap of
(predicted_waiting_time, counter_id) tuples.

The counter with the minimum predicted waiting time is always
accessible in O(1) via get_best_counter().

Time Complexity:
    insert       → O(log n)
    get_best     → O(1)   (peek)
    extract_min  → O(log n)
    build_heap   → O(n)
"""

import heapq
from dataclasses import dataclass


@dataclass
class CounterPrediction:
    """Holds a counter's predicted waiting time for heap ordering."""
    predicted_wait: float
    counter_id: int

    def __lt__(self, other: "CounterPrediction"):
        """Min Heap orders by predicted_wait; break ties by counter_id."""
        if self.predicted_wait == other.predicted_wait:
            return self.counter_id < other.counter_id
        return self.predicted_wait < other.predicted_wait

    def to_tuple(self) -> tuple[float, int]:
        return (self.predicted_wait, self.counter_id)


class CounterHeap:
    """
    Min Heap of counter predictions.

    Wraps heapq to efficiently track which counter has the shortest
    predicted waiting time.
    """

    def __init__(self):
        self._heap: list[CounterPrediction] = []

    def build_heap(self, predictions: list[tuple[float, int]]) -> None:
        """Build the heap from a list of (predicted_wait, counter_id) — O(n).

        Replaces any existing heap contents.
        """
        self._heap = [
            CounterPrediction(wait, cid) for wait, cid in predictions
        ]
        heapq.heapify(self._heap)   # O(n)

    def insert(self, predicted_wait: float, counter_id: int) -> None:
        """Insert a new counter prediction into the heap — O(log n)."""
        heapq.heappush(
            self._heap,
            CounterPrediction(predicted_wait, counter_id),
        )

    def get_best_counter(self) -> tuple[float, int] | None:
        """Return (predicted_wait, counter_id) with the minimum wait — O(1).

        Returns None if the heap is empty.
        """
        if not self._heap:
            return None
        best = self._heap[0]
        return (best.predicted_wait, best.counter_id)

    def extract_min(self) -> tuple[float, int] | None:
        """Remove and return the counter with minimum wait — O(log n).

        Returns None if the heap is empty.
        """
        if not self._heap:
            return None
        best = heapq.heappop(self._heap)
        return (best.predicted_wait, best.counter_id)

    def size(self) -> int:
        return len(self._heap)

    def get_all_sorted(self) -> list[tuple[float, int]]:
        """Return all entries sorted by predicted wait (non-destructive)."""
        return sorted((cp.predicted_wait, cp.counter_id) for cp in self._heap)

    def __repr__(self) -> str:
        entries = [(cp.predicted_wait, cp.counter_id) for cp in self._heap]
        return f"CounterHeap({entries})"
