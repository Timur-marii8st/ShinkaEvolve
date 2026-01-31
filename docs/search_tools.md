# Search Tools Documentation

## Overview

The Research Agent now supports **real web search** through multiple backends:
- **DuckDuckGo** (free, no API key required)
- **Tavily** (premium, optimized for AI agents)
- **Mock** (fallback for testing)

This eliminates the need for hardcoded mock data and provides actual, up-to-date information about competitor projects and technologies.

## Installation

### Basic (DuckDuckGo - Free)

```bash
pip install duckduckgo-search
```

### Premium (Tavily - Optional)

```bash
pip install tavily-python
```

Set environment variable:
```bash
export TAVILY_API_KEY="your-api-key"
```

## Usage

### Automatic (Recommended)

The Research Agent will automatically create the best available search tool:

```python
from shinka.agents import ResearchAgent

# Auto-creates DuckDuckGo search tool
agent = ResearchAgent(verbose=True)

result = agent.research_project(
    project_idea="email validation library",
    target_language="python"
)

# Competitors will be from real search results!
print(f"Found {len(result.competitors)} competitors")
```

### Manual (Advanced)

Create and configure search tool manually:

```python
from shinka.agents import ResearchAgent
from shinka.tools.search import DuckDuckGoSearchTool, TavilySearchTool

# Option 1: DuckDuckGo (free)
search_tool = DuckDuckGoSearchTool(verbose=True)

# Option 2: Tavily (premium)
search_tool = TavilySearchTool(
    api_key="your-tavily-key",
    verbose=True
)

# Use with Research Agent
agent = ResearchAgent(
    search_tool=search_tool,
    verbose=True
)
```

### Factory Function

Use the factory to get the best available tool:

```python
from shinka.tools.search import create_search_tool

# Auto-selects best available
tool = create_search_tool(verbose=True)

# Prefer Tavily if available
tool = create_search_tool(
    api_key="your-tavily-key",
    prefer_tavily=True,
    verbose=True
)
```

## Search Backends

### DuckDuckGo

**Pros:**
- Free, no API key required
- No rate limits
- Good for development/testing

**Cons:**
- Results may be less relevant
- No advanced filtering
- Slower than premium options

**Example:**
```python
from shinka.tools.search import DuckDuckGoSearchTool

tool = DuckDuckGoSearchTool()
results = tool.search("python email validation", max_results=5)

for result in results:
    print(f"{result.title}: {result.url}")
```

### Tavily

**Pros:**
- Optimized for AI agents
- Better content extraction
- Advanced search depth
- Relevance scoring

**Cons:**
- Requires API key
- Paid service
- Rate limits apply

**Example:**
```python
from shinka.tools.search import TavilySearchTool

tool = TavilySearchTool(api_key="your-key")
results = tool.search("python email validation", max_results=5)

for result in results:
    print(f"{result.title} (score: {result.relevance_score})")
```

### Mock (Testing Only)

**Use only for testing when no real search is available.**

```python
from shinka.tools.search import MockSearchTool

tool = MockSearchTool()
results = tool.search("anything")  # Returns hardcoded results
```

## SearchResult Object

All search tools return `SearchResult` objects:

```python
@dataclass
class SearchResult:
    title: str              # Page title
    url: str                # Page URL
    snippet: str            # Content snippet
    relevance_score: float  # 0.0 to 1.0
    metadata: Dict          # Additional data
```

## Integration with Research Agent

The Research Agent uses search tools in `_search_competitors()`:

```python
def _search_competitors(self, project_idea, target_language):
    # Auto-creates search tool if not provided
    if not self._search_tool_initialized:
        from shinka.tools.search import create_search_tool
        self.search_tool = create_search_tool(verbose=self.verbose)
    
    # Craft intelligent query
    query = f"top {target_language} libraries for {project_idea} github"
    
    # Search
    results = self.search_tool.search(query, max_results=5)
    
    # Process results
    competitors = []
    for result in results:
        competitors.append({
            "name": result.title,
            "url": result.url,
            "description": result.snippet,
            "relevance": "high" if result.relevance_score > 0.7 else "medium"
        })
    
    return competitors
```

## Best Practices

### 1. Use DuckDuckGo for Development

```python
# Quick setup for development
agent = ResearchAgent()  # Auto-creates DuckDuckGo
```

### 2. Use Tavily for Production

```python
# Production setup with Tavily
from shinka.tools.search import TavilySearchTool

tool = TavilySearchTool(api_key=os.getenv("TAVILY_API_KEY"))
agent = ResearchAgent(search_tool=tool)
```

### 3. Handle Search Failures Gracefully

The Research Agent automatically falls back to mock data if search fails:

```python
try:
    results = tool.search(query)
except Exception as e:
    logger.warning(f"Search failed: {e}")
    # Falls back to mock data
```

### 4. Craft Better Queries

```python
# Good queries
"top python email validation libraries github"
"best javascript testing frameworks 2024"
"rust web framework alternatives"

# Bad queries
"email"  # Too vague
"python"  # Too broad
```

## Troubleshooting

### DuckDuckGo Not Working

```bash
# Reinstall
pip uninstall duckduckgo-search
pip install duckduckgo-search>=5.0.0
```

### Tavily API Errors

```python
# Check API key
import os
print(os.getenv("TAVILY_API_KEY"))

# Test directly
from tavily import TavilyClient
client = TavilyClient(api_key="your-key")
response = client.search("test query")
```

### No Results Returned

```python
# Enable verbose logging
tool = DuckDuckGoSearchTool(verbose=True)
results = tool.search("your query")

# Check if tool is available
if not tool.is_available():
    print("Search tool not available!")
```

## Future Enhancements

Planned improvements:

1. **Google Search API**: Integration with Google Custom Search
2. **Bing Search API**: Microsoft Bing Web Search
3. **GitHub API**: Direct GitHub repository search
4. **Caching**: Cache search results to reduce API calls
5. **Result Filtering**: LLM-based relevance filtering
6. **Content Extraction**: Fetch and parse full page content

## Example: Complete Workflow

```python
from shinka.agents import ResearchAgent
from shinka.tools.search import create_search_tool

# 1. Create search tool
search_tool = create_search_tool(verbose=True)

# 2. Create research agent
agent = ResearchAgent(
    search_tool=search_tool,
    verbose=True
)

# 3. Research project
result = agent.research_project(
    project_idea="Build a REST API for task management",
    target_language="python",
    domain="web"
)

# 4. Analyze results
if result.success:
    print(f"Found {len(result.competitors)} real competitors:")
    for comp in result.competitors:
        print(f"  - {comp['name']}")
        print(f"    URL: {comp['url']}")
        print(f"    Source: {comp.get('source', 'unknown')}")
```

## Conclusion

Real web search transforms the Research Agent from a demo tool into a production-ready system that provides actual, up-to-date information about technologies and competitors.

**Key Benefits:**
- ✅ Real, current data (not training cutoff limited)
- ✅ Actual competitor projects
- ✅ Up-to-date technology recommendations
- ✅ Reduced LLM hallucinations
- ✅ Free option available (DuckDuckGo)
- ✅ Premium option for better results (Tavily)

Start using real search today! 🚀
