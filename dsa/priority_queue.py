import heapq
from typing import Optional, List, Tuple


class CounterHeap:
    """Min Heap implementation for finding the counter with minimum predicted waiting time.
    
    Uses Python's heapq module.
    - insert: O(log n)
    - get_best_counter (get minimum): O(1)
    - build_heap: O(n log n)
    """
    
    def __init__(self):
        self._heap = []  # List of (predicted_wait_time, counter_id)
    
    def build_heap(self, counters_data: List[Tuple[float, int]]) -> None:
        """Build heap from list of (predicted_wait_time, counter_id) tuples."""
        self._heap = list(counters_data)
        heapq.heapify(self._heap)  # O(n)
    
    def insert(self, predicted_wait: float, counter_id: int) -> None:
        """Insert a counter with its predicted wait time. O(log n)"""
        heapq.heappush(self._heap, (predicted_wait, counter_id))
    
    def get_best_counter(self) -> Optional[Tuple[float, int]]:
        """Return (predicted_wait, counter_id) with minimum wait. O(1)"""
        if not self._heap:
            return None
        return self._heap[0]  # Min element is always at index 0
    
    def extract_best(self) -> Optional[Tuple[float, int]]:
        """Remove and return the counter with minimum wait. O(log n)"""
        if not self._heap:
            return None
        return heapq.heappop(self._heap)
    
    def get_all_sorted(self) -> List[Tuple[float, int]]:
        """Return all counters sorted by predicted wait time."""
        return sorted(self._heap)
    
    def size(self) -> int:
        return len(self._heap)
    
    def rebuild(self, counters_data: List[Tuple[float, int]]) -> None:
        """Rebuild heap with new data (used after queue state changes)."""
        self.build_heap(counters_data)
