"""Quality metrics library for Evo-Software-Factory."""

from shinka.metrics.base import (
    Metric,
    MetricResult,
    MetricCategory,
)

from shinka.metrics.registry import (
    MetricsRegistry,
    get_metrics_registry,
    reset_registry,
)

# Lazy imports for optional dependencies
__all__ = [
    # Base classes
    "Metric",
    "MetricResult",
    "MetricCategory",
    
    # Registry
    "MetricsRegistry",
    "get_metrics_registry",
    "reset_registry",
]


def __getattr__(name):
    """Lazy import for metric classes."""
    
    # Visual metrics (require OpenCV)
    if name in ["VisualEntropyMetric", "SymmetryMetric", "GiniCoefficientMetric", "EdgeDensityMetric"]:
        from shinka.metrics import visual
        return getattr(visual, name)
    
    # Usability metrics
    if name in ["FittsLawMetric", "GOMSMetric", "ResponseTimeMetric", "TimeToActionMetric"]:
        from shinka.metrics import usability
        return getattr(usability, name)
    
    # Engagement metrics
    if name in ["ProductEngagementScoreMetric", "ChurnRateMetric", "SessionDurationMetric", "RetentionRateMetric"]:
        from shinka.metrics import engagement
        return getattr(engagement, name)
    
    # Game metrics
    if name in ["PacingRMSSDMetric", "ThreatLevelMetric", "ActionDensityMetric", 
                "DeadZoneRatioMetric", "FlowStateMetric", "TensionMetric"]:
        from shinka.metrics import game
        return getattr(game, name)
    
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
