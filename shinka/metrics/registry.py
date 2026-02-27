"""Central registry for all quality metrics."""

import logging
from typing import Dict, List, Optional
from shinka.metrics.base import Metric, MetricCategory

logger = logging.getLogger(__name__)


class MetricsRegistry:
    """
    Central registry for all available metrics.
    
    Provides:
    - Metric lookup by name
    - Listing by category
    - Lazy instantiation
    """
    
    def __init__(self):
        """Initialize empty registry."""
        self._metrics: Dict[str, Metric] = {}
        self._initialized = False
    
    def _lazy_init(self):
        """Lazy initialization of all metrics."""
        if self._initialized:
            return
        
        logger.debug("Initializing metrics registry...")
        
        # Visual metrics (optional OpenCV)
        try:
            from shinka.metrics.visual import (
                VisualEntropyMetric,
                SymmetryMetric,
                GiniCoefficientMetric,
                EdgeDensityMetric,
            )
            
            self._register(VisualEntropyMetric())
            self._register(SymmetryMetric(axis="vertical"))
            self._register(SymmetryMetric(axis="horizontal"))
            self._register(GiniCoefficientMetric())
            self._register(EdgeDensityMetric())
            
            logger.debug("Registered 5 visual metrics")
        
        except ImportError as e:
            logger.warning(f"Visual metrics not available: {e}")
        
        # Usability metrics (always available)
        from shinka.metrics.usability import (
            FittsLawMetric,
            GOMSMetric,
            ResponseTimeMetric,
            TimeToActionMetric,
        )
        
        self._register(FittsLawMetric())
        self._register(GOMSMetric())
        self._register(ResponseTimeMetric())
        self._register(TimeToActionMetric())
        
        logger.debug("Registered 4 usability metrics")
        
        # Engagement metrics (always available)
        from shinka.metrics.engagement import (
            ProductEngagementScoreMetric,
            ChurnRateMetric,
            SessionDurationMetric,
            RetentionRateMetric,
        )
        
        self._register(ProductEngagementScoreMetric())
        self._register(ChurnRateMetric())
        self._register(SessionDurationMetric())
        self._register(RetentionRateMetric())
        
        logger.debug("Registered 4 engagement metrics")
        
        # Game metrics (always available)
        from shinka.metrics.game import (
            PacingRMSSDMetric,
            ThreatLevelMetric,
            ActionDensityMetric,
            DeadZoneRatioMetric,
            FlowStateMetric,
            TensionMetric,
        )
        
        self._register(PacingRMSSDMetric())
        self._register(ThreatLevelMetric())
        self._register(ActionDensityMetric())
        self._register(DeadZoneRatioMetric())
        self._register(FlowStateMetric())
        self._register(TensionMetric())
        
        logger.debug("Registered 6 game metrics")
        
        # VLM-based visual metrics (optional - requires Playwright)
        try:
            from shinka.metrics.visual_vlm import (
                VLMVisualQualityMetric,
                ButtonFunctionalityMetric,
                ResponsiveDesignMetric,
            )
            
            # Note: VLM metrics are NOT auto-registered because they require
            # running application and API keys. They must be explicitly added
            # by Architect Agent when appropriate.
            
            logger.debug("VLM metrics available (not auto-registered)")
        
        except ImportError as e:
            logger.debug(f"VLM metrics not available: {e}")
        
        self._initialized = True
        logger.info(f"Metrics registry initialized with {len(self._metrics)} metrics")
    
    def _register(self, metric: Metric):
        """Register a metric."""
        self._metrics[metric.name] = metric
    
    def get(self, name: str) -> Optional[Metric]:
        """
        Get metric by name.
        
        Args:
            name: Metric name (e.g., "visual_entropy")
        
        Returns:
            Metric instance or None if not found
        """
        self._lazy_init()
        return self._metrics.get(name)
    
    def list_all(self) -> List[Metric]:
        """
        List all registered metrics.
        
        Returns:
            List of all metrics
        """
        self._lazy_init()
        return list(self._metrics.values())
    
    def list_by_category(self, category: MetricCategory) -> List[Metric]:
        """
        List metrics by category.
        
        Args:
            category: Metric category
        
        Returns:
            List of metrics in category
        """
        self._lazy_init()
        return [m for m in self._metrics.values() if m.category == category]
    
    def list_names(self) -> List[str]:
        """
        List all metric names.
        
        Returns:
            List of metric names
        """
        self._lazy_init()
        return list(self._metrics.keys())
    
    def count(self) -> int:
        """
        Count registered metrics.
        
        Returns:
            Number of metrics
        """
        self._lazy_init()
        return len(self._metrics)
    
    def __repr__(self) -> str:
        self._lazy_init()
        return f"MetricsRegistry({len(self._metrics)} metrics)"


# Global registry instance
_global_registry: Optional[MetricsRegistry] = None


def get_metrics_registry() -> MetricsRegistry:
    """
    Get global metrics registry (singleton).
    
    Returns:
        Global MetricsRegistry instance
    """
    global _global_registry
    
    if _global_registry is None:
        _global_registry = MetricsRegistry()
    
    return _global_registry


def reset_registry():
    """Reset global registry (for testing)."""
    global _global_registry
    _global_registry = None
