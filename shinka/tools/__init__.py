"""
Tools module for Evo-Software-Factory.

Provides various tools for agents including search capabilities.
"""

from .search import BaseSearchTool, DuckDuckGoSearchTool, SearchResult

__all__ = [
    "BaseSearchTool",
    "DuckDuckGoSearchTool", 
    "SearchResult",
]
