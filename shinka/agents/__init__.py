"""
Agents module for Evo-Software-Factory.

This module contains autonomous agents that perform various tasks:
- Researcher: Performs deep research and generates PRDs
- Architect: Defines quality metrics and optimization targets
- Developer: Implements features using OpenHands SDK
- Predator: Generates adversarial tests
"""

from .developer import OpenHandsDeveloper, DeveloperResult
from .researcher import ResearchAgent, ResearchResult
from .architect import ArchitectAgent, QualityContract
from .predator import PredatorAgent, PredatorResult, TestSuite

__all__ = [
    "OpenHandsDeveloper", "DeveloperResult",
    "ResearchAgent", "ResearchResult",
    "ArchitectAgent", "QualityContract",
    "PredatorAgent", "PredatorResult", "TestSuite"
]
