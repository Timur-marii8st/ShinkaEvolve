"""Visual aesthetics metrics using computer vision."""

import numpy as np
from typing import Any, Optional
from shinka.metrics.base import Metric, MetricCategory

# Optional OpenCV import
try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False


class VisualMetric(Metric):
    """Base class for visual metrics requiring OpenCV."""
    
    def _check_opencv(self):
        """Check if OpenCV is available."""
        if not HAS_OPENCV:
            raise ImportError(
                f"Metric '{self.name}' requires OpenCV. "
                "Install with: pip install opencv-python or pip install shinka[visual]"
            )


class VisualEntropyMetric(VisualMetric):
    """
    Shannon entropy of pixel intensities.
    
    Measures visual complexity. High entropy = complex/cluttered.
    Low entropy = simple/boring.
    
    Optimal range: 0.6-0.8 (balanced complexity)
    """
    
    def __init__(self):
        super().__init__(
            name="visual_entropy",
            description="Shannon entropy of pixel intensities (visual complexity)",
            category=MetricCategory.VISUAL,
            target_range=(0.6, 0.8),
            target_operator="range",
            weight=0.2,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate Shannon entropy.
        
        Args:
            data: Image as numpy array (BGR or grayscale)
        
        Returns:
            Normalized entropy (0-1)
        """
        self._check_opencv()
        
        if not isinstance(data, np.ndarray):
            raise ValueError("Data must be numpy array (image)")
        
        # Convert to grayscale if needed
        if len(data.shape) == 3:
            gray = cv2.cvtColor(data, cv2.COLOR_BGR2GRAY)
        else:
            gray = data
        
        # Calculate histogram
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist = hist.flatten()
        
        # Normalize to probabilities
        hist = hist / hist.sum()
        
        # Remove zeros
        hist = hist[hist > 0]
        
        # Shannon entropy
        entropy = -np.sum(hist * np.log2(hist))
        
        # Normalize to 0-1 (max entropy for 256 levels is 8)
        normalized_entropy = entropy / 8.0
        
        return float(normalized_entropy)


class SymmetryMetric(VisualMetric):
    """
    Symmetry correlation score.
    
    Measures visual balance through reflection symmetry.
    High symmetry = formal, trustworthy, stable.
    
    Optimal: >0.7 for professional UIs
    """
    
    def __init__(self, axis: str = "vertical"):
        """
        Args:
            axis: "vertical" or "horizontal"
        """
        self.axis = axis
        super().__init__(
            name=f"symmetry_{axis}",
            description=f"{axis.capitalize()} symmetry correlation (visual balance)",
            category=MetricCategory.VISUAL,
            target_range=(0.7, 1.0),
            target_operator="range",
            weight=0.15,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate symmetry score.
        
        Args:
            data: Image as numpy array
        
        Returns:
            Correlation coefficient (0-1)
        """
        self._check_opencv()
        
        if not isinstance(data, np.ndarray):
            raise ValueError("Data must be numpy array (image)")
        
        # Convert to grayscale
        if len(data.shape) == 3:
            gray = cv2.cvtColor(data, cv2.COLOR_BGR2GRAY)
        else:
            gray = data
        
        # Flip image
        if self.axis == "vertical":
            flipped = cv2.flip(gray, 1)  # Flip horizontally
        else:
            flipped = cv2.flip(gray, 0)  # Flip vertically
        
        # Calculate correlation
        correlation = np.corrcoef(gray.flatten(), flipped.flatten())[0, 1]
        
        # Normalize to 0-1 (correlation can be negative)
        normalized = (correlation + 1) / 2
        
        return float(normalized)


class GiniCoefficientMetric(VisualMetric):
    """
    Gini coefficient for visual hierarchy.
    
    Measures concentration of visual attention (saliency).
    High Gini = clear focus, strong hierarchy.
    Low Gini = flat design, no clear focus.
    
    Optimal: >0.6 for effective hierarchy
    """
    
    def __init__(self):
        super().__init__(
            name="gini_coefficient",
            description="Gini coefficient of visual saliency (hierarchy strength)",
            category=MetricCategory.VISUAL,
            target_range=(0.6, 1.0),
            target_operator="range",
            weight=0.2,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate Gini coefficient.
        
        Args:
            data: Image as numpy array
        
        Returns:
            Gini coefficient (0-1)
        """
        self._check_opencv()
        
        if not isinstance(data, np.ndarray):
            raise ValueError("Data must be numpy array (image)")
        
        # Calculate saliency map using spectral residual
        saliency = cv2.saliency.StaticSaliencySpectralResidual_create()
        success, saliency_map = saliency.computeSaliency(data)
        
        if not success:
            # Fallback: use brightness as proxy
            if len(data.shape) == 3:
                gray = cv2.cvtColor(data, cv2.COLOR_BGR2GRAY)
            else:
                gray = data
            saliency_map = gray.astype(float) / 255.0
        
        # Flatten and sort
        values = saliency_map.flatten()
        values = np.sort(values)
        n = len(values)
        
        # Calculate Gini
        index = np.arange(1, n + 1)
        gini = (2 * np.sum(index * values)) / (n * np.sum(values)) - (n + 1) / n
        
        return float(gini)


class EdgeDensityMetric(VisualMetric):
    """
    Edge density (clutter metric).
    
    Measures ratio of edge pixels to total pixels.
    High density = cluttered, busy.
    Low density = clean, spacious.
    
    Optimal: 0.05-0.15 (5-15% edges)
    """
    
    def __init__(self):
        super().__init__(
            name="edge_density",
            description="Ratio of edge pixels (clutter metric)",
            category=MetricCategory.VISUAL,
            target_range=(0.05, 0.15),
            target_operator="range",
            weight=0.15,
        )
    
    def calculate(self, data: Any) -> float:
        """
        Calculate edge density.
        
        Args:
            data: Image as numpy array
        
        Returns:
            Edge density (0-1)
        """
        self._check_opencv()
        
        if not isinstance(data, np.ndarray):
            raise ValueError("Data must be numpy array (image)")
        
        # Convert to grayscale
        if len(data.shape) == 3:
            gray = cv2.cvtColor(data, cv2.COLOR_BGR2GRAY)
        else:
            gray = data
        
        # Canny edge detection
        edges = cv2.Canny(gray, 100, 200)
        
        # Calculate density
        edge_pixels = np.count_nonzero(edges)
        total_pixels = edges.size
        density = edge_pixels / total_pixels
        
        return float(density)
