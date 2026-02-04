"""Engagement and retention metrics."""

from typing import Any, Dict, List
from shinka.metrics.base import Metric, MetricCategory


class ProductEngagementScoreMetric(Metric):
    """
    Product Engagement Score (PES).
    
    Combines three dimensions:
    - Adoption: % of features used
    - Stickiness: Frequency of return
    - Growth: Success rate of tasks
    
    Formula: PES = (Adoption + Stickiness + Growth) / 3
    
    Optimal: >0.7 for high engagement
    """
    
    def __init__(self):
        super().__init__(
            name="product_engagement_score",
            description="Combined engagement metric (adoption + stickiness + growth)",
            category=MetricCategory.ENGAGEMENT,
            target_range=(0.7, 1.0),
            target_operator="range",
            weight=0.3,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate PES.
        
        Args:
            data: Dict with 'adoption', 'stickiness', 'growth' (each 0-1)
        
        Returns:
            PES score (0-1)
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict with adoption, stickiness, growth")
        
        adoption = data.get('adoption', 0.0)
        stickiness = data.get('stickiness', 0.0)
        growth = data.get('growth', 0.0)
        
        pes = (adoption + stickiness + growth) / 3.0
        
        return float(pes)


class ChurnRateMetric(Metric):
    """
    User churn rate.
    
    Percentage of users who stop using the product.
    Lower is better.
    
    Optimal: <0.1 (10% monthly churn)
    """
    
    def __init__(self):
        super().__init__(
            name="churn_rate",
            description="User churn rate (lower is better)",
            category=MetricCategory.ENGAGEMENT,
            target_range=(0, 0.1),
            target_operator="<",
            weight=0.2,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate churn rate.
        
        Args:
            data: Dict with 'churned_users' and 'total_users'
                  or 'churn_rate' directly
        
        Returns:
            Churn rate (0-1)
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'churn_rate' in data:
            return float(data['churn_rate'])
        
        churned = data.get('churned_users', 0)
        total = data.get('total_users', 1)
        
        if total == 0:
            return 0.0
        
        return float(churned / total)


class SessionDurationMetric(Metric):
    """
    Average session duration.
    
    Time users spend in the product per session.
    Longer sessions indicate engagement (for most products).
    
    Optimal: >5 minutes for web apps
    """
    
    def __init__(self, target_minutes: float = 5.0):
        """
        Args:
            target_minutes: Target session duration in minutes
        """
        super().__init__(
            name="session_duration",
            description="Average session duration in minutes",
            category=MetricCategory.ENGAGEMENT,
            target_range=(target_minutes, float('inf')),
            target_operator=">",
            weight=0.15,
        )
        self.target_minutes = target_minutes
    
    def calculate(self, data: Any) -> float:
        """
        Calculate average session duration.
        
        Args:
            data: Dict with 'session_durations' list (in seconds)
                  or 'average_duration' (in seconds)
        
        Returns:
            Average duration in minutes
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'average_duration' in data:
            seconds = data['average_duration']
        elif 'session_durations' in data:
            durations = data['session_durations']
            if not durations:
                return 0.0
            seconds = sum(durations) / len(durations)
        else:
            raise ValueError("Data must contain 'session_durations' or 'average_duration'")
        
        minutes = seconds / 60.0
        return float(minutes)


class RetentionRateMetric(Metric):
    """
    User retention rate.
    
    Percentage of users who return after first use.
    Higher is better.
    
    Optimal: >0.4 (40% retention)
    """
    
    def __init__(self):
        super().__init__(
            name="retention_rate",
            description="User retention rate (higher is better)",
            category=MetricCategory.ENGAGEMENT,
            target_range=(0.4, 1.0),
            target_operator=">",
            weight=0.25,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate retention rate.
        
        Args:
            data: Dict with 'retained_users' and 'total_users'
                  or 'retention_rate' directly
        
        Returns:
            Retention rate (0-1)
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'retention_rate' in data:
            return float(data['retention_rate'])
        
        retained = data.get('retained_users', 0)
        total = data.get('total_users', 1)
        
        if total == 0:
            return 0.0
        
        return float(retained / total)
