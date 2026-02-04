"""Usability metrics based on HCI research."""

import math
from typing import Any, Dict, List, Tuple
from shinka.metrics.base import Metric, MetricCategory


class FittsLawMetric(Metric):
    """
    Fitts' Law index of difficulty.
    
    Predicts time to reach UI targets based on distance and size.
    Formula: ID = log2(D/W + 1)
    
    Lower ID = easier to reach.
    Optimal: <2.5 for primary actions
    """
    
    def __init__(self):
        super().__init__(
            name="fitts_law_index",
            description="Average Fitts' Law difficulty for primary actions",
            category=MetricCategory.USABILITY,
            target_range=(0, 2.5),
            target_operator="<",
            weight=0.25,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate average Fitts' Law index.
        
        Args:
            data: Dict with 'targets' list of {'distance': float, 'width': float}
        
        Returns:
            Average index of difficulty
        """
        if not isinstance(data, dict) or 'targets' not in data:
            raise ValueError("Data must be dict with 'targets' list")
        
        targets = data['targets']
        if not targets:
            return 0.0
        
        indices = []
        for target in targets:
            distance = target.get('distance', 0)
            width = target.get('width', 1)
            
            # Fitts' Law: ID = log2(D/W + 1)
            if width > 0:
                index = math.log2(distance / width + 1)
                indices.append(index)
        
        return float(sum(indices) / len(indices)) if indices else 0.0


class GOMSMetric(Metric):
    """
    GOMS/KLM predicted task time.
    
    Keystroke-Level Model predicts time based on operators:
    - K (Keystroke): 0.20s
    - P (Pointing): 1.10s
    - H (Homing): 0.40s
    - M (Mental): 1.35s
    - R (Response): variable
    
    Lower time = more efficient.
    Optimal: <10s for common tasks
    """
    
    # Standard operator times (seconds)
    OPERATOR_TIMES = {
        'K': 0.20,  # Keystroke/click
        'P': 1.10,  # Pointing
        'H': 0.40,  # Homing (keyboard ↔ mouse)
        'M': 1.35,  # Mental preparation
        'R': 0.00,  # Response (variable, set by user)
    }
    
    def __init__(self):
        super().__init__(
            name="goms_task_time",
            description="GOMS/KLM predicted task completion time",
            category=MetricCategory.USABILITY,
            target_range=(0, 10.0),
            target_operator="<",
            weight=0.2,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate predicted task time.
        
        Args:
            data: Dict with 'operators' list of operator codes (e.g., ['M', 'P', 'K', 'K'])
                  or 'operator_counts' dict (e.g., {'K': 5, 'P': 2, 'M': 3})
        
        Returns:
            Total predicted time in seconds
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict with 'operators' or 'operator_counts'")
        
        total_time = 0.0
        
        if 'operators' in data:
            # List of operator codes
            for op in data['operators']:
                total_time += self.OPERATOR_TIMES.get(op, 0.0)
        
        elif 'operator_counts' in data:
            # Dict of operator counts
            for op, count in data['operator_counts'].items():
                total_time += self.OPERATOR_TIMES.get(op, 0.0) * count
        
        else:
            raise ValueError("Data must contain 'operators' or 'operator_counts'")
        
        return float(total_time)


class ResponseTimeMetric(Metric):
    """
    System response time.
    
    Time from user action to system feedback.
    
    Thresholds (Nielsen):
    - <0.1s: Instantaneous
    - <1.0s: Flow maintained
    - <10s: Attention maintained
    
    Optimal: <0.2s for UI interactions
    """
    
    def __init__(self):
        super().__init__(
            name="response_time",
            description="Average system response time",
            category=MetricCategory.USABILITY,
            target_range=(0, 0.2),
            target_operator="<",
            weight=0.2,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate average response time.
        
        Args:
            data: Dict with 'response_times' list of times in seconds
                  or single 'response_time' value
        
        Returns:
            Average response time in seconds
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'response_times' in data:
            times = data['response_times']
            return float(sum(times) / len(times)) if times else 0.0
        
        elif 'response_time' in data:
            return float(data['response_time'])
        
        else:
            raise ValueError("Data must contain 'response_times' or 'response_time'")


class TimeToActionMetric(Metric):
    """
    Time until first user action.
    
    Measures how quickly users understand what to do.
    Long pauses = confusion, poor affordances.
    
    Optimal: <3s for clear interfaces
    """
    
    def __init__(self):
        super().__init__(
            name="time_to_action",
            description="Time from page load to first user action",
            category=MetricCategory.USABILITY,
            target_range=(0, 3.0),
            target_operator="<",
            weight=0.15,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate average time to first action.
        
        Args:
            data: Dict with 'times' list or single 'time' value
        
        Returns:
            Average time in seconds
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'times' in data:
            times = data['times']
            return float(sum(times) / len(times)) if times else 0.0
        
        elif 'time' in data:
            return float(data['time'])
        
        else:
            raise ValueError("Data must contain 'times' or 'time'")
