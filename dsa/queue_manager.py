from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from collections import deque
import random
import string

@dataclass
class Customer:
    customer_id: str
    arrival_time: datetime
    service_type: str  # 'general', 'billing', 'technical'
    estimated_service_time: float  # in minutes

class ServiceQueue:
    """FIFO Queue implementation for a service counter."""
    def __init__(self, counter_id: int):
        self.counter_id = counter_id
        self._queue = deque()  # Use deque for O(1) enqueue/dequeue
        self._total_service_time = 0.0
        self._customers_served = 0
    
    def enqueue(self, customer: Customer) -> None:
        """Add customer to rear of queue. O(1)"""
        self._queue.append(customer)
    
    def dequeue(self) -> Optional[Customer]:
        """Remove and return customer from front. O(1)"""
        if not self._queue:
            return None
        customer = self._queue.popleft()
        self._total_service_time += customer.estimated_service_time
        self._customers_served += 1
        return customer
    
    def peek(self) -> Optional[Customer]:
        """View front customer without removing. O(1)"""
        return self._queue[0] if self._queue else None
    
    def queue_size(self) -> int:
        """Return number of customers in queue. O(1)"""
        return len(self._queue)
    
    def get_customers(self) -> List[Customer]:
        """Return list of all customers in queue order."""
        return list(self._queue)
    
    def get_avg_service_time(self) -> float:
        """Calculate average service time from queue + history."""
        # Consider both customers in queue and served customers
        total = sum(c.estimated_service_time for c in self._queue) + self._total_service_time
        count = len(self._queue) + self._customers_served
        return round(total / count, 1) if count > 0 else 2.0  # default 2.0 min
    
    def reset(self) -> None:
        self._queue.clear()
        self._total_service_time = 0.0
        self._customers_served = 0


class QueueManager:
    """Manages multiple service counter queues."""
    
    SERVICE_TYPES = ['general', 'billing', 'technical']
    SERVICE_TIME_RANGES = {
        'general': (1.0, 3.0),
        'billing': (2.0, 4.0),
        'technical': (3.0, 5.0)
    }
    
    def __init__(self, num_counters: int = 3):
        self.counters = {}
        for i in range(1, num_counters + 1):
            self.counters[i] = ServiceQueue(counter_id=i)
        self._customer_count = 0
        self._total_customers_served = 0
    
    def _generate_customer_id(self, counter_id: int) -> str:
        self._customer_count += 1
        return f"C{counter_id}{self._customer_count:02d}"
    
    def add_customer(self, counter_id: int, service_type: str = None) -> Customer:
        if counter_id not in self.counters:
            raise ValueError(f"Invalid counter_id: {counter_id}")
        if service_type is None:
            service_type = random.choice(self.SERVICE_TYPES)
        if service_type not in self.SERVICE_TYPES:
            raise ValueError(f"Invalid service_type: {service_type}")
        
        min_t, max_t = self.SERVICE_TIME_RANGES[service_type]
        est_time = round(random.uniform(min_t, max_t), 1)
        
        customer = Customer(
            customer_id=self._generate_customer_id(counter_id),
            arrival_time=datetime.now(),
            service_type=service_type,
            estimated_service_time=est_time
        )
        self.counters[counter_id].enqueue(customer)
        return customer
    
    def serve_customer(self, counter_id: int) -> Optional[Customer]:
        if counter_id not in self.counters:
            raise ValueError(f"Invalid counter_id: {counter_id}")
        customer = self.counters[counter_id].dequeue()
        if customer:
            self._total_customers_served += 1
        return customer
    
    def add_random_customer(self) -> tuple:
        """Add a random customer to a random counter. Returns (counter_id, customer)."""
        counter_id = random.randint(1, len(self.counters))
        customer = self.add_customer(counter_id)
        return counter_id, customer
    
    def get_counter_info(self, counter_id: int) -> dict:
        if counter_id not in self.counters:
            raise ValueError(f"Invalid counter_id: {counter_id}")
        queue = self.counters[counter_id]
        return {
            'counter_id': counter_id,
            'people_waiting': queue.queue_size(),
            'avg_service_time': queue.get_avg_service_time(),
            'customers': [
                {
                    'customer_id': c.customer_id,
                    'service_type': c.service_type,
                    'estimated_service_time': c.estimated_service_time,
                    'arrival_time': c.arrival_time.isoformat()
                } for c in queue.get_customers()
            ]
        }
    
    def get_all_counters_info(self) -> list:
        return [self.get_counter_info(cid) for cid in sorted(self.counters.keys())]
    
    def get_total_customers_served(self) -> int:
        return self._total_customers_served
    
    def reset(self) -> None:
        for queue in self.counters.values():
            queue.reset()
        self._customer_count = 0
        self._total_customers_served = 0
