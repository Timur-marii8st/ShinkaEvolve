# Research Agent Documentation

## Overview

The Research Agent is a key component of Evo-Software-Factory that performs deep analysis before code implementation. It generates comprehensive Product Requirements Documents (PRDs) by analyzing project ideas, researching competitors, and recommending technology stacks.

## Features

### 1. Competitor Analysis
- Searches for similar projects and implementations
- Analyzes competitor features and approaches
- Identifies market gaps and opportunities

### 2. Technology Stack Recommendation
- Recommends appropriate languages and frameworks
- Suggests testing and linting tools
- Identifies necessary dependencies

### 3. Best Practices Identification
- General software engineering practices
- Language-specific conventions
- Domain-specific guidelines (web, ML, CLI, etc.)

### 4. PRD Generation
- Comprehensive product requirements
- Success criteria and acceptance tests
- Implementation roadmap
- Quality requirements

## Usage

### Basic Usage (Template Mode)

```python
from shinka.agents import ResearchAgent

# Initialize agent (no LLM required)
agent = ResearchAgent(verbose=True)

# Research a project
result = agent.research_project(
    project_idea="Create a Python library for data validation",
    target_language="python",
    domain="library",
    constraints=[
        "Must support Python 3.8+",
        "High performance (10k+ validations/sec)"
    ]
)

if result.success:
    print(f"Competitors found: {len(result.competitors)}")
    print(f"Tech stack: {result.tech_stack}")
    
    # Save PRD
    agent.save_prd(result.prd, "output/PRD.md")
```

### Advanced Usage (LLM Mode)

```python
from shinka.agents import ResearchAgent
from shinka.llm import LLMClient

# Initialize with LLM for enhanced PRD generation
llm = LLMClient(model_names=["gpt-4"])
agent = ResearchAgent(llm_client=llm, verbose=True)

# Research with LLM-powered analysis
result = agent.research_project(
    project_idea="Build a REST API for task management",
    target_language="python",
    domain="web"
)

# LLM will generate more detailed and customized PRD
agent.save_prd(result.prd, "output/detailed_PRD.md")
```

### With Search Tool

```python
from shinka.agents import ResearchAgent

# Custom search tool (e.g., Google Search API)
class MySearchTool:
    def search(self, query, max_results=5):
        # Implement search logic
        return [{"title": "...", "url": "...", "snippet": "..."}]

search_tool = MySearchTool()
agent = ResearchAgent(search_tool=search_tool)

# Agent will use real search results
result = agent.research_project(
    project_idea="Machine learning sentiment analysis",
    target_language="python",
    domain="ml"
)
```

## ResearchResult Object

The `research_project()` method returns a `ResearchResult` object:

```python
@dataclass
class ResearchResult:
    success: bool                      # Whether research succeeded
    prd: Optional[str]                 # Generated PRD (markdown)
    competitors: List[Dict]            # Competitor information
    tech_stack: Dict[str, Any]         # Recommended tech stack
    best_practices: List[str]          # Best practices list
    error_message: Optional[str]       # Error if failed
    research_log: Optional[str]        # Research process log
    metadata: Dict[str, Any]           # Additional metadata
```

### Example Result

```python
result = agent.research_project(...)

if result.success:
    # Access competitors
    for comp in result.competitors:
        print(f"{comp['name']}: {comp['url']}")
    
    # Access tech stack
    print(f"Language: {result.tech_stack['language']}")
    print(f"Testing: {result.tech_stack['testing']}")
    
    # Access best practices
    for practice in result.best_practices:
        print(f"- {practice}")
    
    # Save PRD
    agent.save_prd(result.prd, "PRD.md")
```

## PRD Structure

Generated PRDs include the following sections:

1. **Project Overview** - High-level description
2. **Objectives** - Goals and targets
3. **Constraints** - Limitations and requirements
4. **Competitive Analysis** - Similar projects
5. **Technology Stack** - Recommended tools
6. **Functional Requirements** - Features to implement
7. **Best Practices** - Guidelines to follow
8. **Success Criteria** - Definition of done
9. **Implementation Plan** - Phased approach

## Language Support

The Research Agent supports multiple programming languages:

- **Python** - Full support with Python-specific recommendations
- **JavaScript/TypeScript** - Web and Node.js projects
- **Rust** - Systems programming
- **C++** - High-performance applications
- **Go** - Cloud and microservices
- **Java** - Enterprise applications

Each language gets tailored recommendations for:
- Testing frameworks
- Linting tools
- Package managers
- Best practices

## Domain-Specific Features

### Web Applications
- Authentication/authorization practices
- API design guidelines
- Security best practices
- Performance optimization

### Machine Learning
- Model versioning
- Dataset management
- Reproducibility guidelines
- Model validation

### CLI Tools
- Argument parsing
- User experience
- Error handling
- Documentation

### Libraries
- API design
- Backward compatibility
- Versioning strategy
- Documentation

## Integration with Evolution

The Research Agent integrates with the evolution pipeline:

```python
from shinka.agents import ResearchAgent
from shinka.core.runner import EvolutionRunner, EvolutionConfig

# Step 1: Research
agent = ResearchAgent()
result = agent.research_project(
    project_idea="Build a calculator library",
    target_language="python"
)

# Save PRD as artifact
agent.save_prd(result.prd, "project_template/PRD.md")

# Step 2: Evolve
config = EvolutionConfig(
    project_mode=True,
    project_template_path="project_template",
    use_openhands_agent=True
)

runner = EvolutionRunner(config, ...)
runner.run()
```

## Configuration Options

### ResearchAgent Parameters

```python
ResearchAgent(
    llm_client=None,      # Optional LLM for enhanced PRD
    search_tool=None,     # Optional search API
    verbose=True          # Enable logging
)
```

### research_project Parameters

```python
agent.research_project(
    project_idea: str,              # Required: Project description
    target_language: str = "python", # Programming language
    domain: Optional[str] = None,    # Project domain (web, ml, cli)
    constraints: Optional[List[str]] = None  # Requirements/limitations
)
```

## Examples

### Example 1: Data Validation Library

```python
agent = ResearchAgent()

result = agent.research_project(
    project_idea="""
    Create a Python library for efficient data validation.
    Support schema definition, nested objects, custom validators.
    """,
    target_language="python",
    domain="library",
    constraints=[
        "Python 3.8+ compatibility",
        "No heavy dependencies",
        "10k+ validations/sec performance"
    ]
)

agent.save_prd(result.prd, "validation_lib_PRD.md")
```

### Example 2: REST API

```python
agent = ResearchAgent()

result = agent.research_project(
    project_idea="""
    Build a RESTful API for task management.
    Features: JWT auth, CRUD operations, real-time notifications.
    """,
    target_language="python",
    domain="web",
    constraints=[
        "Support 1000+ concurrent users",
        "Response time < 100ms",
        "PostgreSQL database"
    ]
)

agent.save_prd(result.prd, "task_api_PRD.md")
```

### Example 3: ML Model

```python
agent = ResearchAgent()

result = agent.research_project(
    project_idea="""
    Develop ML model for sentiment analysis.
    Multi-language support, real-time inference, explainable predictions.
    """,
    target_language="python",
    domain="ml",
    constraints=[
        "Inference latency < 50ms",
        "Model size < 500MB",
        "GPU acceleration support"
    ]
)

agent.save_prd(result.prd, "sentiment_ml_PRD.md")
```

## Best Practices

### 1. Provide Clear Project Ideas
- Be specific about features and requirements
- Include target users and use cases
- Mention any technical constraints

### 2. Specify Domain
- Helps agent provide domain-specific recommendations
- Influences best practices and tech stack
- Improves PRD relevance

### 3. List Constraints Early
- Performance requirements
- Compatibility needs
- Resource limitations
- Regulatory requirements

### 4. Review Generated PRD
- Verify technical recommendations
- Adjust for your specific context
- Add project-specific details

### 5. Iterate on PRD
- Use PRD as living document
- Update as requirements evolve
- Share with team for feedback

## Troubleshooting

### Issue: Generic PRD

**Problem:** PRD is too generic and not specific to your project.

**Solution:**
- Provide more detailed project_idea
- Specify domain explicitly
- Add specific constraints
- Use LLM mode for customization

### Issue: Wrong Tech Stack

**Problem:** Recommended tech stack doesn't fit your needs.

**Solution:**
- Review and modify PRD manually
- Provide more context in project_idea
- Specify constraints about required technologies

### Issue: Missing Best Practices

**Problem:** Important practices not included.

**Solution:**
- Add domain-specific practices manually
- Contribute to agent's practice database
- Use LLM mode for comprehensive analysis

## API Reference

### ResearchAgent

```python
class ResearchAgent:
    def __init__(
        self,
        llm_client=None,
        search_tool=None,
        verbose: bool = True
    )
    
    def research_project(
        self,
        project_idea: str,
        target_language: str = "python",
        domain: Optional[str] = None,
        constraints: Optional[List[str]] = None
    ) -> ResearchResult
    
    def save_prd(self, prd: str, output_path: str) -> None
```

### ResearchResult

```python
@dataclass
class ResearchResult:
    success: bool
    prd: Optional[str] = None
    competitors: List[Dict[str, Any]] = None
    tech_stack: Dict[str, Any] = None
    best_practices: List[str] = None
    error_message: Optional[str] = None
    research_log: Optional[str] = None
    metadata: Dict[str, Any] = None
```

## Future Enhancements

Planned features for future versions:

1. **Real Search Integration** - Google/Bing API support
2. **GitHub Analysis** - Analyze popular repositories
3. **Trend Analysis** - Identify emerging technologies
4. **Cost Estimation** - Estimate development effort
5. **Risk Assessment** - Identify potential challenges
6. **Team Recommendations** - Suggest team composition

## Contributing

To extend the Research Agent:

1. Add new language support in `_analyze_tech_stack()`
2. Add domain-specific practices in `_identify_best_practices()`
3. Enhance PRD template in `_generate_prd()`
4. Integrate new search tools via `search_tool` parameter

## See Also

- [Project Mode Documentation](project_mode.md)
- [Developer Agent](developer.md)
- [Evolution Runner](../shinka/core/runner.py)
