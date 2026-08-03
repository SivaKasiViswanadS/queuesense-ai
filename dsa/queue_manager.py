"""
queue_manager.py
FIFO Queue implementation for service counters.

Each service counter maintains its own queue of Customer objects.
Customers are added to the rear (enqueue) and served from the front (dequeue).

Time Complexity:
    enqueue  → O(1)
    dequeue  → O(1)
    peek     → O(1)
    size     → O(1)
"""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Customer:
    """Represents a customer waiting in a service queue."""
    customer_id: str
    arrival_time: datetime
    service_type: str
    estimated_service_time: float  # minutes


class ServiceQueue:
    """
    FIFO queue for a single service counter.

    Uses collections.deque internally for O(1) enqueue/dequeue.
    """

    def __init__(self, counter_id: int):
        self.counter_id = counter_id
        self._queue: deque[Customer] = deque()
        self._customer_counter = 0  # running ID generator

    def enqueue(self, customer: Customer) -> None:
        """Add a customer to the rear of the queue — O(1)."""
        self._queue.append(customer)

    def dequeue(self) -> Customer:
        """Remove and return the customer at the front — O(1).

        Raises IndexError if the queue is empty.
        """
        if self.is_empty():
            raise IndexError(f"Counter {self.counter_id} queue is empty")
        return self._queue.popleft()

    def peek(self) -> Customer:
        """Return the front customer without removing — O(1).

        Raises IndexError if the queue is empty.
        """
        if self.is_empty():
            raise IndexError(f"Counter {self.counter_id} queue is empty")
        return self._queue[0]

    def queue_size(self) -> int:
        """Return the number of customers currently waiting — O(1)."""
        return len(self._queue)

    def is_empty(self) -> bool:
        return len(self._queue) == 0

    def get_all_customers(self) -> list[Customer]:
        """Return a list of all customers in queue order (front → rear)."""
        return list(self._queue)

    def next_customer_id(self) -> str:
        """Generate the next sequential customer ID for this counter."""
        self._customer_counter += 1
        return f"C{self.counter_id}{self._customer_counter:02d}"

    def avg_service_time(self) -> float:
        """Calculate the average estimated service time of queued customers."""
        if self.is_empty():
            return 0.0
        total = sum(c.estimated_service_time for c in self._queue)
        return round(total / self.queue_size(), 2)

    def clear(self) -> None:
        """Remove all customers from the queue."""
        self._queue.clear()
        self._customer_counter = 0

    def __repr__(self) -> str:
        ids = [c.customer_id for c in self._queue]
        return f"ServiceQueue(counter={self.counter_id}, customers={ids})"
