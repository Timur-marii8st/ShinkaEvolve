"""
Visual Testing Module for ShinkaEvolve.

Provides VLM-based visual quality assessment for web applications.
"""

from .visual_tester import VisualTester
from .vlm_evaluator import VLMEvaluator
from .browser_manager import BrowserManager

__all__ = [
    "VisualTester",
    "VLMEvaluator",
    "BrowserManager",
]
