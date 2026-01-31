"""
Evaluator for task scheduler optimization example
"""

import os
import argparse
from typing import List, Tuple, Dict, Any, Optional

from shinka.core import run_shinka_eval


def validate_schedule(
    run_output: Tuple[List, float, List[Dict]],
    atol=1e-6,
) -> Tuple[bool, Optional[str]]:
    """
    Validates task scheduling results.
    
    Args:
        run_output: Tuple (scheduled_tasks, makespan, task_data) from run_scheduler
        
    Returns:
        (is_valid: bool, error_message: Optional[str])
    """
    scheduled_tasks, makespan, task_data = run_output
    
    # Check if we have all tasks
    if len(scheduled_tasks) != len(task_data):
        return False, f"Expected {len(task_data)} tasks, got {len(scheduled_tasks)}"
    
    # Check if all tasks have start and end times
    for task in scheduled_tasks:
        if task.start_time is None or task.end_time is None:
            return False, f"Task {task.id} has no start/end time"
        
        if task.start_time < 0:
            return False, f"Task {task.id} has negative start time"
        
        if task.end_time != task.start_time + task.duration:
            return False, f"Task {task.id} end time doesn't match start + duration"
    
    # Check dependencies are respected
    task_dict = {t.id: t for t in scheduled_tasks}
    for task in scheduled_tasks:
        for dep_id in task.dependencies:
            if dep_id not in task_dict:
                return False, f"Task {task.id} depends on non-existent task {dep_id}"
            
            dep_task = task_dict[dep_id]
            if task.start_time < dep_task.end_time:
                return False, (
                    f"Task {task.id} starts at {task.start_time} "
                    f"before dependency {dep_id} ends at {dep_task.end_time}"
                )
    
    # Check resource constraints
    # Build timeline of resource usage
    max_time = int(max(t.end_time for t in scheduled_tasks)) + 1
    resource_usage = [0] * max_time
    
    for task in scheduled_tasks:
        for t in range(int(task.start_time), int(task.end_time)):
            resource_usage[t] += task.resource_req
    
    max_resources = 3
    for t, usage in enumerate(resource_usage):
        if usage > max_resources:
            return False, (
                f"Resource constraint violated at time {t}: "
                f"using {usage} > {max_resources}"
            )
    
    # Check makespan
    actual_makespan = max(t.end_time for t in scheduled_tasks)
    if abs(actual_makespan - makespan) > atol:
        return False, (
            f"Reported makespan {makespan} doesn't match "
            f"actual {actual_makespan}"
        )
    
    return True, "Schedule is valid"


def get_scheduler_kwargs(run_index: int) -> Dict[str, Any]:
    """Provides keyword arguments for scheduler runs (none needed)."""
    return {}


def aggregate_scheduler_metrics(
    results: List[Tuple[List, float, List[Dict]]], 
    results_dir: str
) -> Dict[str, Any]:
    """
    Aggregates metrics for task scheduler. Assumes num_runs=1.
    """
    if not results:
        return {"combined_score": 0.0, "error": "No results to aggregate"}
    
    scheduled_tasks, makespan, task_data = results[0]
    
    # Calculate additional metrics
    total_duration = sum(t['duration'] for t in task_data)
    efficiency = total_duration / makespan if makespan > 0 else 0
    
    # Calculate average waiting time
    waiting_times = []
    task_dict = {t.id: t for t in scheduled_tasks}
    for task in scheduled_tasks:
        if task.dependencies:
            # Earliest possible start (when all dependencies complete)
            earliest_start = max(
                task_dict[dep_id].end_time 
                for dep_id in task.dependencies
            )
            waiting_time = task.start_time - earliest_start
            waiting_times.append(waiting_time)
    
    avg_waiting = sum(waiting_times) / len(waiting_times) if waiting_times else 0
    
    # Build schedule visualization
    schedule_str = "Task Schedule:\n"
    for task in sorted(scheduled_tasks, key=lambda t: t.start_time):
        deps_str = f" (deps: {task.dependencies})" if task.dependencies else ""
        schedule_str += (
            f"  Task {task.id}: [{task.start_time:.1f} - {task.end_time:.1f}] "
            f"(duration: {task.duration}, resources: {task.resource_req}){deps_str}\n"
        )
    
    public_metrics = {
        "schedule": schedule_str,
        "num_tasks": len(scheduled_tasks),
        "efficiency": round(efficiency, 4),
        "avg_waiting_time": round(avg_waiting, 2),
    }
    
    private_metrics = {
        "makespan": float(makespan),
        "total_duration": total_duration,
    }
    
    # Lower makespan is better, so use negative for maximization
    # Also consider efficiency
    combined_score = -makespan + efficiency * 10
    
    metrics = {
        "combined_score": float(combined_score),
        "public": public_metrics,
        "private": private_metrics,
    }
    
    return metrics


def main(program_path: str, results_dir: str):
    """Runs the task scheduler evaluation using shinka.eval."""
    print(f"Evaluating program: {program_path}")
    print(f"Saving results to: {results_dir}")
    os.makedirs(results_dir, exist_ok=True)
    
    num_experiment_runs = 1
    
    # Define a nested function to pass results_dir to the aggregator
    def _aggregator_with_context(r: List) -> Dict[str, Any]:
        return aggregate_scheduler_metrics(r, results_dir)
    
    metrics, correct, error_msg = run_shinka_eval(
        program_path=program_path,
        results_dir=results_dir,
        experiment_fn_name="run_scheduler",
        num_runs=num_experiment_runs,
        get_experiment_kwargs=get_scheduler_kwargs,
        validate_fn=validate_schedule,
        aggregate_metrics_fn=_aggregator_with_context,
    )
    
    if correct:
        print("✓ Evaluation and Validation completed successfully.")
    else:
        print(f"✗ Evaluation or Validation failed: {error_msg}")
    
    print("\nMetrics:")
    for key, value in metrics.items():
        if isinstance(value, str) and len(value) > 200:
            print(f"  {key}: <string_too_long_to_display>")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Task scheduler evaluator using shinka.eval"
    )
    parser.add_argument(
        "--program_path",
        type=str,
        default="initial.py",
        help="Path to program to evaluate (must contain 'run_scheduler')",
    )
    parser.add_argument(
        "--results_dir",
        type=str,
        default="results",
        help="Dir to save results (metrics.json, correct.json)",
    )
    parsed_args = parser.parse_args()
    main(parsed_args.program_path, parsed_args.results_dir)
