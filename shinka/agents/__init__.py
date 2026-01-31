"""
Agents module for Evo-Software-Factory.

This module contains autonomous agents that perform various tasks:
- Developer: Implements features using OpenHands SDK
- Researcher: Performs deep research and generates PRDs
- Predator: Generates adversarial tests
"""

from .developer import OpenHandsDeveloper, DeveloperResult
from .researcher import ResearchAgent, ResearchResult
from .predator import PredatorAgent, PredatorResult, TestSuite

__all__ = [
    "OpenHandsDeveloper", "DeveloperResult",
    "ResearchAgent", "ResearchResult",
    "PredatorAgent", "PredatorResult", "TestSuite"
]
