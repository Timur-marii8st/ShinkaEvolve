"""Game pacing and emotional dynamics metrics."""

import math
from typing import Any, Dict, List
from shinka.metrics.base import Metric, MetricCategory


class PacingRMSSDMetric(Metric):
    """
    Root Mean Square of Successive Differences (RMSSD) for pacing.
    
    Measures "emotional rollercoaster" - variation in intensity.
    High RMSSD = good pacing with peaks and valleys.
    Low RMSSD = monotonous gameplay.
    
    Based on research: alternating tension/relaxation prevents desensitization.
    
    Optimal: >0.3 for dynamic games
    """
    
    def __init__(self):
        super().__init__(
            name="pacing_rmssd",
            description="Emotional rollercoaster metric (intensity variation)",
            category=MetricCategory.GAME,
            target_range=(0.3, 1.0),
            target_operator=">",
            weight=0.3,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate RMSSD of intensity levels.
        
        Args:
            data: Dict with 'intensity_levels' list (0-1 values over time)
        
        Returns:
            RMSSD value (0-1)
        """
        if not isinstance(data, dict) or 'intensity_levels' not in data:
            raise ValueError("Data must be dict with 'intensity_levels' list")
        
        intensities = data['intensity_levels']
        
        if len(intensities) < 2:
            return 0.0
        
        # Calculate successive differences
        diffs = [intensities[i+1] - intensities[i] for i in range(len(intensities)-1)]
        
        # Root mean square
        squared_diffs = [d**2 for d in diffs]
        rmssd = math.sqrt(sum(squared_diffs) / len(squared_diffs))
        
        return float(rmssd)


class ThreatLevelMetric(Metric):
    """
    Average threat level.
    
    Measures immediate dangers requiring player reaction.
    Too high = frustration, too low = boredom.
    
    Optimal: 0.4-0.7 (moderate challenge)
    """
    
    def __init__(self):
        super().__init__(
            name="threat_level",
            description="Average threat/danger level",
            category=MetricCategory.GAME,
            target_range=(0.4, 0.7),
            target_operator="range",
            weight=0.2,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate average threat level.
        
        Args:
            data: Dict with 'threat_levels' list (0-1 values)
                  or 'average_threat' directly
        
        Returns:
            Average threat (0-1)
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'average_threat' in data:
            return float(data['average_threat'])
        
        if 'threat_levels' in data:
            levels = data['threat_levels']
            if not levels:
                return 0.0
            return float(sum(levels) / len(levels))
        
        raise ValueError("Data must contain 'threat_levels' or 'average_threat'")


class ActionDensityMetric(Metric):
    """
    Actions per minute (APM).
    
    Measures gameplay tempo - frequency of player inputs.
    Genre-dependent: high for action games, low for puzzle games.
    
    Optimal: 30-60 APM for action games
    """
    
    def __init__(self, target_apm: float = 45.0):
        """
        Args:
            target_apm: Target actions per minute
        """
        super().__init__(
            name="action_density",
            description="Actions per minute (gameplay tempo)",
            category=MetricCategory.GAME,
            target_range=(target_apm * 0.7, target_apm * 1.3),
            target_operator="range",
            weight=0.2,
        )
        self.target_apm = target_apm
    
    def calculate(self, data: Any) -> float:
        """
        Calculate actions per minute.
        
        Args:
            data: Dict with 'actions' (count) and 'duration' (seconds)
                  or 'apm' directly
        
        Returns:
            Actions per minute
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'apm' in data:
            return float(data['apm'])
        
        actions = data.get('actions', 0)
        duration = data.get('duration', 1)  # seconds
        
        if duration == 0:
            return 0.0
        
        apm = (actions / duration) * 60.0
        return float(apm)


class DeadZoneRatioMetric(Metric):
    """
    Dead zone ratio - time with no player input.
    
    Measures pauses in gameplay. High ratio = confusion or boredom.
    Some dead zones are OK (exploration, cutscenes).
    
    Optimal: <0.2 (20% idle time) for action games
    """
    
    def __init__(self, threshold_seconds: float = 5.0):
        """
        Args:
            threshold_seconds: Pause duration to count as "dead zone"
        """
        super().__init__(
            name="dead_zone_ratio",
            description="Ratio of time with no player input (pauses)",
            category=MetricCategory.GAME,
            target_range=(0, 0.2),
            target_operator="<",
            weight=0.15,
        )
        self.threshold = threshold_seconds
    
    def calculate(self, data: Any) -> float:
        """
        Calculate dead zone ratio.
        
        Args:
            data: Dict with 'input_timestamps' list (seconds)
                  or 'dead_zone_ratio' directly
        
        Returns:
            Dead zone ratio (0-1)
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'dead_zone_ratio' in data:
            return float(data['dead_zone_ratio'])
        
        if 'input_timestamps' not in data:
            raise ValueError("Data must contain 'input_timestamps'")
        
        timestamps = sorted(data['input_timestamps'])
        
        if len(timestamps) < 2:
            return 0.0
        
        # Find gaps longer than threshold
        dead_time = 0.0
        for i in range(len(timestamps) - 1):
            gap = timestamps[i+1] - timestamps[i]
            if gap > self.threshold:
                dead_time += gap
        
        total_time = timestamps[-1] - timestamps[0]
        
        if total_time == 0:
            return 0.0
        
        ratio = dead_time / total_time
        return float(ratio)


class FlowStateMetric(Metric):
    """
    Flow state balance (challenge vs skill).
    
    Based on Csikszentmihalyi's flow theory:
    - Challenge >> Skill = Anxiety
    - Challenge << Skill = Boredom
    - Challenge ≈ Skill = Flow
    
    Optimal: ratio close to 1.0
    """
    
    def __init__(self):
        super().__init__(
            name="flow_state",
            description="Challenge/skill balance (flow theory)",
            category=MetricCategory.GAME,
            target_range=(0.8, 1.2),
            target_operator="range",
            weight=0.25,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate flow state metric.
        
        Args:
            data: Dict with 'challenge' and 'skill' (both 0-1)
                  or 'flow_ratio' directly
        
        Returns:
            Challenge/skill ratio
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'flow_ratio' in data:
            return float(data['flow_ratio'])
        
        challenge = data.get('challenge', 0.5)
        skill = data.get('skill', 0.5)
        
        if skill == 0:
            return float('inf') if challenge > 0 else 1.0
        
        ratio = challenge / skill
        return float(ratio)


class TensionMetric(Metric):
    """
    Ambient tension level.
    
    Tension without immediate threat (atmosphere, sound, lighting).
    Creates anticipation and emotional engagement.
    
    Optimal: 0.3-0.6 (moderate tension)
    """
    
    def __init__(self):
        super().__init__(
            name="tension",
            description="Ambient tension level (atmosphere)",
            category=MetricCategory.GAME,
            target_range=(0.3, 0.6),
            target_operator="range",
            weight=0.15,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate average tension.
        
        Args:
            data: Dict with 'tension_levels' list (0-1)
                  or 'average_tension' directly
        
        Returns:
            Average tension (0-1)
        """
        if not isinstance(data, dict):
            raise ValueError("Data must be dict")
        
        if 'average_tension' in data:
            return float(data['average_tension'])
        
        if 'tension_levels' in data:
            levels = data['tension_levels']
            if not levels:
                return 0.0
            return float(sum(levels) / len(levels))
        
        raise ValueError("Data must contain 'tension_levels' or 'average_tension'")
