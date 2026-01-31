# EVOLVE-BLOCK-START
"""
Task Scheduler Optimization

Goal: Create an efficient task scheduling algorithm that minimizes total completion time
while respecting task dependencies and resource constraints.
"""

import numpy as np
from typing import List, Tuple, Dict, Set


class Task:
    """Represents a task with duration, dependencies, and resource requirements."""
    
    def __init__(self, task_id: int, duration: int, dependencies: List[int] = None, 
                 resource_req: int = 1):
        self.id = task_id
        self.duration = duration
        self.dependencies = dependencies or []
        self.resource_req = resource_req
        self.start_time = None
        self.end_time = None


def schedule_tasks(tasks: List[Task], max_resources: int = 3) -> Tuple[List[Task], float]:
    """
    Schedule tasks to minimize total completion time (makespan).
    
    Args:
        tasks: List of Task objects to schedule
        max_resources: Maximum parallel resources available
        
    Returns:
        Tuple of (scheduled_tasks, makespan)
        - scheduled_tasks: Tasks with start_time and end_time assigned
        - makespan: Total time to complete all tasks
    """
    # Simple greedy scheduling algorithm
    # This is a baseline - evolution will improve this
    
    n = len(tasks)
    scheduled = []
    ready_queue = []
    completed = set()
    current_time = 0
    active_tasks = []
    
    # Find tasks with no dependencies (ready to start)
    for task in tasks:
        if not task.dependencies:
            ready_queue.append(task)
    
    while len(completed) < n:
        # Remove completed tasks from active list
        active_tasks = [t for t in active_tasks if current_time < t.end_time]
        
        # Calculate available resources
        used_resources = sum(t.resource_req for t in active_tasks)
        available_resources = max_resources - used_resources
        
        # Try to start tasks from ready queue
        ready_queue.sort(key=lambda t: t.duration, reverse=True)  # Longest first
        
        for task in ready_queue[:]:
            if task.resource_req <= available_resources:
                # Start this task
                task.start_time = current_time
                task.end_time = current_time + task.duration
                active_tasks.append(task)
                scheduled.append(task)
                ready_queue.remove(task)
                available_resources -= task.resource_req
        
        # Move time forward
        if active_tasks:
            # Jump to next task completion
            next_completion = min(t.end_time for t in active_tasks)
            current_time = next_completion
            
            # Mark completed tasks and check for newly ready tasks
            for task in active_tasks:
                if task.end_time == current_time:
                    completed.add(task.id)
                    
                    # Check if any tasks became ready
                    for t in tasks:
                        if t not in scheduled and t not in ready_queue:
                            if all(dep in completed for dep in t.dependencies):
                                ready_queue.append(t)
        else:
            # No active tasks but not all completed - advance time
            current_time += 1
    
    makespan = max(t.end_time for t in scheduled)
    return scheduled, makespan


def optimize_schedule(task_data: List[Dict]) -> Tuple[List[Task], float]:
    """
    Main entry point for task scheduling optimization.
    
    Args:
        task_data: List of task dictionaries with keys:
            - id: Task ID
            - duration: Task duration
            - dependencies: List of task IDs this task depends on
            - resource_req: Resource requirement (default 1)
    
    Returns:
        Tuple of (scheduled_tasks, makespan)
    """
    # Convert task data to Task objects
    tasks = []
    for data in task_data:
        task = Task(
            task_id=data['id'],
            duration=data['duration'],
            dependencies=data.get('dependencies', []),
            resource_req=data.get('resource_req', 1)
        )
        tasks.append(task)
    
    # Schedule tasks
    scheduled_tasks, makespan = schedule_tasks(tasks, max_resources=3)
    
    return scheduled_tasks, makespan


# EVOLVE-BLOCK-END


def run_scheduler():
    """Run the task scheduler on a standard test case."""
    # Test case: 10 tasks with dependencies
    task_data = [
        {'id': 0, 'duration': 5, 'dependencies': [], 'resource_req': 1},
        {'id': 1, 'duration': 3, 'dependencies': [], 'resource_req': 1},
        {'id': 2, 'duration': 4, 'dependencies': [0], 'resource_req': 2},
        {'id': 3, 'duration': 6, 'dependencies': [0, 1], 'resource_req': 1},
        {'id': 4, 'duration': 2, 'dependencies': [1], 'resource_req': 1},
        {'id': 5, 'duration': 5, 'dependencies': [2], 'resource_req': 1},
        {'id': 6, 'duration': 3, 'dependencies': [3, 4], 'resource_req': 2},
        {'id': 7, 'duration': 4, 'dependencies': [3], 'resource_req': 1},
        {'id': 8, 'duration': 2, 'dependencies': [5, 6], 'resource_req': 1},
        {'id': 9, 'duration': 3, 'dependencies': [7, 8], 'resource_req': 1},
    ]
    
    scheduled_tasks, makespan = optimize_schedule(task_data)
    
    return scheduled_tasks, makespan, task_data
