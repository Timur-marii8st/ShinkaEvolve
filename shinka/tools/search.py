"""
Search tools for Research Agent.

Provides multiple search backends:
- DuckDuckGo (free, no API key required)
- Tavily (premium, optimized for AI agents)
- Fallback to mock data for testing
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Represents a single search result."""
    
    title: str
    url: str
    snippet: str
    relevance_score: float = 0.0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseSearchTool:
    """Base class for search tools."""
    
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """
        Perform a search query.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of SearchResult objects
        """
        raise NotImplementedError("Subclasses must implement search()")
    
    def is_available(self) -> bool:
        """Check if this search tool is available."""
        return True


class DuckDuckGoSearchTool(BaseSearchTool):
    """
    Free search using DuckDuckGo.
    
    No API key required. Good for development and testing.
    """
    
    def __init__(self, verbose: bool = False):
        """Initialize DuckDuckGo search tool."""
        self.verbose = verbose
        self._available = False
        
        try:
            from duckduckgo_search import DDGS
            self.ddgs = DDGS()
            self._available = True
            
            if self.verbose:
                logger.info("DuckDuckGo search tool initialized")
        except ImportError:
            logger.warning(
                "duckduckgo-search not installed. "
                "Install with: pip install duckduckgo-search"
            )
    
    def is_available(self) -> bool:
        """Check if DuckDuckGo is available."""
        return self._available
    
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """
        Search using DuckDuckGo.
        
        Args:
            query: Search query
            max_results: Maximum results to return
            
        Returns:
            List of SearchResult objects
        """
        if not self._available:
            logger.error("DuckDuckGo search not available")
            return []
        
        try:
            if self.verbose:
                logger.info(f"Searching DuckDuckGo: {query}")
            
            results = list(self.ddgs.text(query, max_results=max_results))
            
            search_results = []
            for i, r in enumerate(results):
                search_results.append(SearchResult(
                    title=r.get("title", ""),
                    url=r.get("href", ""),
                    snippet=r.get("body", "")[:300],  # Limit snippet length
                    relevance_score=1.0 - (i * 0.1),  # Simple relevance scoring
                    metadata={"source": "duckduckgo"}
                ))
            
            if self.verbose:
                logger.info(f"Found {len(search_results)} results")
            
            return search_results
            
        except Exception as e:
            logger.error(f"DuckDuckGo search failed: {e}")
            return []


class TavilySearchTool(BaseSearchTool):
    """
    Premium search using Tavily API.
    
    Optimized for AI agents. Requires TAVILY_API_KEY.
    """
    
    def __init__(self, api_key: str, verbose: bool = False):
        """
        Initialize Tavily search tool.
        
        Args:
            api_key: Tavily API key
            verbose: Enable verbose logging
        """
        self.api_key = api_key
        self.verbose = verbose
        self._available = False
        
        try:
            from tavily import TavilyClient
            self.client = TavilyClient(api_key=api_key)
            self._available = True
            
            if self.verbose:
                logger.info("Tavily search tool initialized")
        except ImportError:
            logger.warning(
                "tavily-python not installed. "
                "Install with: pip install tavily-python"
            )
    
    def is_available(self) -> bool:
        """Check if Tavily is available."""
        return self._available
    
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """
        Search using Tavily API.
        
        Args:
            query: Search query
            max_results: Maximum results to return
            
        Returns:
            List of SearchResult objects
        """
        if not self._available:
            logger.error("Tavily search not available")
            return []
        
        try:
            if self.verbose:
                logger.info(f"Searching Tavily: {query}")
            
            response = self.client.search(
                query,
                search_depth="advanced",
                max_results=max_results
            )
            
            results = response.get("results", [])
            
            search_results = []
            for i, r in enumerate(results):
                search_results.append(SearchResult(
                    title=r.get("title", ""),
                    url=r.get("url", ""),
                    snippet=r.get("content", "")[:500],  # Tavily gives good content
                    relevance_score=r.get("score", 1.0 - (i * 0.1)),
                    metadata={
                        "source": "tavily",
                        "raw_content": r.get("raw_content", "")
                    }
                ))
            
            if self.verbose:
                logger.info(f"Found {len(search_results)} results")
            
            return search_results
            
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            return []


class MockSearchTool(BaseSearchTool):
    """
    Mock search tool for testing.
    
    Returns hardcoded results. Use only for development/testing.
    """
    
    def __init__(self, verbose: bool = False):
        """Initialize mock search tool."""
        self.verbose = verbose
        
        if self.verbose:
            logger.warning("Using MOCK search tool - not for production!")
    
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """
        Return mock search results.
        
        Args:
            query: Search query (ignored)
            max_results: Maximum results (ignored)
            
        Returns:
            List of mock SearchResult objects
        """
        if self.verbose:
            logger.info(f"Mock search: {query}")
        
        # Generic mock results
        mock_results = [
            SearchResult(
                title="Similar Python Project",
                url="https://github.com/example/similar-project",
                snippet="A python implementation of similar functionality with good documentation and tests.",
                relevance_score=0.9,
                metadata={"source": "mock"}
            ),
            SearchResult(
                title="Alternative Implementation",
                url="https://github.com/example/alternative",
                snippet="Different approach to the same problem using modern Python features.",
                relevance_score=0.7,
                metadata={"source": "mock"}
            ),
        ]
        
        return mock_results[:max_results]


def create_search_tool(
    api_key: Optional[str] = None,
    prefer_tavily: bool = False,
    verbose: bool = False
) -> BaseSearchTool:
    """
    Factory function to create the best available search tool.
    
    Priority:
    1. Tavily (if api_key provided and prefer_tavily=True)
    2. DuckDuckGo (free, no API key)
    3. Mock (fallback for testing)
    
    Args:
        api_key: Optional Tavily API key
        prefer_tavily: Prefer Tavily over DuckDuckGo if available
        verbose: Enable verbose logging
        
    Returns:
        Best available search tool
    """
    # Try Tavily if requested and API key provided
    if prefer_tavily and api_key:
        try:
            tool = TavilySearchTool(api_key=api_key, verbose=verbose)
            if tool.is_available():
                logger.info("Using Tavily search tool")
                return tool
        except Exception as e:
            logger.warning(f"Failed to initialize Tavily: {e}")
    
    # Try DuckDuckGo (free)
    try:
        tool = DuckDuckGoSearchTool(verbose=verbose)
        if tool.is_available():
            logger.info("Using DuckDuckGo search tool")
            return tool
    except Exception as e:
        logger.warning(f"Failed to initialize DuckDuckGo: {e}")
    
    # Fallback to mock
    logger.warning("No real search tool available, using mock data")
    return MockSearchTool(verbose=verbose)
