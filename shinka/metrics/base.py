"""Base classes for quality metrics."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Union


class MetricCategory(Enum):
    """Categories of quality metrics."""
    VISUAL = "visual"
    USABILITY = "usability"
    ENGAGEMENT = "engagement"
    GAME = "game"
    PERFORMANCE = "performance"
    ACCESSIBILITY = "accessibility"
    CUSTOM = "custom"  # LLM-generated or domain-specific metrics


@dataclass
class MetricResult:
    """Result of a metric calculation."""
    
    metric_name: str
    value: float
    passed: bool
    target_range: Optional[Tuple[float, float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "metric_name": self.metric_name,
            "value": self.value,
            "passed": self.passed,
            "target_range": self.target_range,
            "metadata": self.metadata,
        }


class Metric(ABC):
    """Base class for all quality metrics."""
    
    def __init__(
        self,
        name: str,
        description: str,
        category: MetricCategory,
        target_range: Optional[Tuple[float, float]] = None,
        target_operator: str = "range",  # "range", ">", "<", ">=", "<=", "=="
        weight: float = 1.0,
    ):
        """
        Initialize metric.
        
        Args:
            name: Metric name (e.g., "visual_entropy")
            description: Human-readable description
            category: Metric category
            target_range: Target range (min, max) or single value
            target_operator: How to compare value to target ("range", ">", "<", etc.)
            weight: Importance weight (0-1)
        """
        self.name = name
        self.description = description
        self.category = category
        self.target_range = target_range
        self.target_operator = target_operator
        self.weight = weight
    
    @abstractmethod
    def calculate(self, data: Any) -> float:
        """
        Calculate metric value.
        
        Args:
            data: Input data (image, code, logs, etc.)
        
        Returns:
            Metric value (float)
        """
        pass
    
    def evaluate(self, data: Any) -> MetricResult:
        """
        Calculate metric and check if it passes target.
        
        Args:
            data: Input data
        
        Returns:
            MetricResult with value and pass/fail status
        """
        value = self.calculate(data)
        passed = self._check_target(value)
        
        return MetricResult(
            metric_name=self.name,
            value=value,
            passed=passed,
            target_range=self.target_range,
        )
    
    def _check_target(self, value: float) -> bool:
        """Check if value meets target."""
        if self.target_range is None:
            return True
        
        if self.target_operator == "range":
            min_val, max_val = self.target_range
            return min_val <= value <= max_val
        elif self.target_operator == ">":
            return value > self.target_range[0]
        elif self.target_operator == "<":
            return value < self.target_range[0]
        elif self.target_operator == ">=":
            return value >= self.target_range[0]
        elif self.target_operator == "<=":
            return value <= self.target_range[0]
        elif self.target_operator == "==":
            return abs(value - self.target_range[0]) < 1e-6
        else:
            return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metric definition to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "target_range": self.target_range,
            "target_operator": self.target_operator,
            "weight": self.weight,
        }
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', category={self.category.value})"
