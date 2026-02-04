# Architect Agent - Quality Metrics Definition

## Overview

The **Architect Agent** is a specialized component of Evo-Software-Factory that analyzes Product Requirements Documents (PRDs) and defines measurable quality metrics for software projects. It bridges the gap between research and development by providing concrete optimization targets.

## Purpose

Traditional software evolution uses binary fitness (tests pass/fail), which provides no gradient for optimization. The Architect Agent solves this by:

1. **Defining Measurable Targets**: Converts qualitative requirements ("beautiful UI", "fast response") into quantitative metrics
2. **Selecting Relevant Metrics**: Chooses appropriate metrics based on project type (web, game, API, etc.)
3. **Providing Optimization Gradient**: Enables continuous improvement even when tests fail

## Architecture

```
Research Agent → PRD
       ↓
Architect Agent → Quality Contract
       ↓
Developer Agent → Code (optimizes for metrics)
       ↓
Predator Agent → Tests (validates metrics)
       ↓
Fitness Calculator → Score (includes metrics)
```

## Metrics Library

The Architect Agent has access to a comprehensive metrics library organized by category:

### Visual Aesthetics (requires OpenCV)

| Metric | Description | Target | Use Case |
|--------|-------------|--------|----------|
| `visual_entropy` | Shannon entropy of pixel intensities | 0.6-0.8 | Balanced visual complexity |
| `symmetry_vertical` | Vertical symmetry correlation | >0.7 | Professional, trustworthy UI |
| `symmetry_horizontal` | Horizontal symmetry correlation | >0.7 | Balanced layouts |
| `gini_coefficient` | Visual hierarchy strength | >0.6 | Clear focus and attention flow |
| `edge_density` | Ratio of edge pixels (clutter) | 0.05-0.15 | Clean, uncluttered design |

### Usability

| Metric | Description | Target | Use Case |
|--------|-------------|--------|----------|
| `fitts_law_index` | Difficulty of reaching UI targets | <2.5 | Easy access to primary actions |
| `goms_task_time` | Predicted task completion time | <10s | Efficient workflows |
| `response_time` | System response time | <0.2s | Smooth interactions |
| `time_to_action` | Time until first user action | <3s | Clear affordances |

### Engagement

| Metric | Description | Target | Use Case |
|--------|-------------|--------|----------|
| `product_engagement_score` | Combined adoption + stickiness + growth | >0.7 | High user engagement |
| `churn_rate` | User churn rate | <0.05 | User retention |
| `session_duration` | Average session length | >5min | Engaging content |

### Game Pacing

| Metric | Description | Target | Use Case |
|--------|-------------|--------|----------|
| `pacing_rmssd` | Emotional rollercoaster (intensity variation) | 0.3-0.5 | Dynamic gameplay |
| `threat_level` | Average danger level | 0.4-0.6 | Balanced challenge |
| `action_density` | Actions per minute | Varies | Appropriate tempo |
| `dead_zone_ratio` | Time with no player input | <0.1 | Engaging pacing |
| `flow_state` | Challenge/skill balance | 0.7-0.9 | Optimal difficulty |

## Usage

### Basic Usage

```python
from shinka.agents import ArchitectAgent

# Initialize agent
architect = ArchitectAgent(auto_detect_metrics=True)

# Define quality contract from PRD
contract = architect.define_quality_contract(
    prd=prd_text,
    project_language="python",
    project_domain="web"
)

# View selected metrics
print(f"Project Type: {contract.project_type}")
for metric in contract.primary_metrics:
    print(f"- {metric['name']}: {metric['target']}")

# Add to PRD
enhanced_prd = prd_text + "\n\n" + contract.to_markdown()
```

### With LLM Enhancement

```python
from shinka.llm import LLMClient
from shinka.agents import ArchitectAgent

# Initialize with LLM for intelligent metric selection
llm_client = LLMClient(model="gpt-4o-mini")
architect = ArchitectAgent(
    llm_client=llm_client,
    auto_detect_metrics=True
)

# LLM will refine metric selection based on PRD context
contract = architect.define_quality_contract(prd=prd_text)
```

### Custom Metric Selection

```python
# Force specific metrics
architect = ArchitectAgent(
    auto_detect_metrics=False,
    force_metrics=["visual_entropy", "response_time", "fitts_law_index"]
)

# Or exclude certain metrics
architect = ArchitectAgent(
    auto_detect_metrics=True,
    exclude_metrics=["visual_entropy"]  # Skip if no UI
)
```

### Integration with ProjectOrchestrator

```python
from shinka.core import ProjectOrchestrator
from shinka.agents import ResearchAgent, ArchitectAgent, OpenHandsDeveloper
from shinka.utils import GitManager

# Initialize orchestrator with Architect Agent
orchestrator = ProjectOrchestrator(
    git_manager=GitManager(repo_path="./project"),
    research_agent=ResearchAgent(),
    architect_agent=ArchitectAgent(auto_detect_metrics=True),
    developer_agent=OpenHandsDeveloper(),
    use_quality_metrics=True  # Enable metrics
)

# Generation 0 - Architect automatically defines metrics
result = orchestrator.initialize_generation_zero(
    project_idea="Build a task scheduler web app",
    project_language="javascript",
    project_domain="web"
)

# Quality contract is stored in program artifacts
quality_contract = result.new_program.artifacts.get("quality_contract")
```

## Quality Contract

The `QualityContract` is the output of the Architect Agent:

```python
@dataclass
class QualityContract:
    project_type: str  # e.g., "web_javascript"
    primary_metrics: List[Dict]  # Top 5 metrics by weight
    secondary_metrics: List[Dict]  # Additional metrics
    evaluation_strategy: str  # "weighted_sum"
```

### Contract Structure

```yaml
project_type: web_ui_javascript
evaluation_strategy: weighted_sum

primary_metrics:
  - name: visual_entropy
    description: Shannon entropy of pixel intensities
    target: "0.60 - 0.80"
    target_range: [0.6, 0.8]
    target_operator: "range"
    weight: 0.2
    category: visual

secondary_metrics:
  - name: edge_density
    description: Ratio of edge pixels
    target: "0.05 - 0.15"
    weight: 0.15
```

## Metric Selection Strategy

The Architect Agent uses a **hybrid approach**:

### 1. Rule-Based Selection

Fast, deterministic selection based on project type:

- **Web UI**: Visual + Usability metrics
- **Game**: Pacing + Engagement metrics
- **API**: Performance + Usability metrics
- **CLI**: Usability metrics
- **Library**: Basic usability metrics

### 2. LLM Refinement (Optional)

If LLM client is provided, the agent:
1. Gets base metrics from rules
2. Asks LLM to select 2-3 additional relevant metrics
3. Considers PRD context and unique requirements

### 3. Manual Override

Users can force or exclude specific metrics:

```python
architect = ArchitectAgent(
    force_metrics=["visual_entropy"],  # Always include
    exclude_metrics=["goms_task_time"]  # Never include
)
```

## Configuration

### In EvolutionConfig

```python
from shinka.core import EvolutionConfig

config = EvolutionConfig(
    project_mode=True,
    use_architect_agent=True,  # Enable Architect
    
    # Architect configuration
    architect_auto_detect=True,
    architect_force_metrics=[],
    architect_exclude_metrics=[],
    
    # Use quality metrics in fitness
    use_quality_metrics=True,
    quality_metrics_weight=0.3  # 30% of total fitness
)
```

### In YAML Config

```yaml
# configs/variant/project_mode_example.yaml

project_mode: true
use_architect_agent: true

architect_agent:
  auto_detect_metrics: true
  force_metrics: []
  exclude_metrics: []

fitness:
  use_quality_metrics: true
  quality_metrics_weight: 0.3
```

## Integration with Other Agents

### Research Agent → Architect Agent

```python
# 1. Research generates PRD
research_result = research_agent.research_project(
    project_idea="Email validation library"
)

# 2. Architect defines metrics
contract = architect_agent.define_quality_contract(
    prd=research_result.prd
)

# 3. Combine
enhanced_prd = research_result.prd + "\n\n" + contract.to_markdown()
```

### Architect Agent → Developer Agent

Developer Agent receives PRD with quality metrics:

```markdown
## Quality Metrics Contract

### Primary Metrics

#### visual_entropy
- **Target:** 0.60 - 0.80
- **Description:** Visual complexity should be balanced

#### response_time
- **Target:** < 0.2s
- **Description:** System should respond quickly
```

Developer optimizes code to meet these targets.

### Architect Agent → Predator Agent

Predator Agent generates tests that validate metrics:

```python
def test_visual_entropy():
    screenshot = capture_ui()
    entropy = calculate_visual_entropy(screenshot)
    assert 0.6 <= entropy <= 0.8, f"Entropy {entropy} out of range"

def test_response_time():
    start = time.time()
    response = api_call()
    duration = time.time() - start
    assert duration < 0.2, f"Response took {duration}s"
```

### Architect Agent → Fitness Calculator

Fitness Calculator uses metrics in evaluation:

```python
fitness_components = {
    'test_pass_rate': 0.3,
    'quality_metrics': 0.3,  # From Architect
    'test_improvement': 0.2,
    'code_coverage': 0.1,
    'complexity': 0.1
}
```

## Optional Dependencies

Visual metrics require OpenCV:

```bash
# Install with visual metrics support
pip install shinka[visual]

# Or install OpenCV separately
pip install opencv-python
```

If OpenCV is not installed:
- Visual metrics are still registered
- Error only occurs when trying to calculate them
- Non-visual metrics work normally

## Examples

### Example 1: Web Application

```python
prd = """
# Task Manager Web App

Modern task management with:
- Clean, intuitive interface
- Drag-and-drop functionality
- Real-time updates
"""

contract = architect.define_quality_contract(prd, "javascript", "web")

# Selected metrics:
# - visual_entropy (0.6-0.8)
# - symmetry_vertical (>0.7)
# - fitts_law_index (<2.5)
# - response_time (<0.2s)
# - gini_coefficient (>0.6)
```

### Example 2: Action Game

```python
prd = """
# Action Platformer

Fast-paced 2D platformer with:
- Dynamic combat
- Challenging boss fights
- Smooth movement
"""

contract = architect.define_quality_contract(prd, "python", "game")

# Selected metrics:
# - pacing_rmssd (0.3-0.5)
# - threat_level (0.4-0.6)
# - action_density (24-36 APM)
# - flow_state (0.7-0.9)
```

### Example 3: REST API

```python
prd = """
# REST API Service

Backend API with:
- Fast response times
- High throughput
- Reliable error handling
"""

contract = architect.define_quality_contract(prd, "python", "api")

# Selected metrics:
# - response_time (<0.2s)
# - goms_task_time (<10s)
```

## Best Practices

1. **Enable for UI-heavy projects**: Visual metrics are most valuable for web/game projects
2. **Use LLM refinement**: Provides better context-aware selection
3. **Review generated contracts**: Verify metrics align with project goals
4. **Adjust weights**: Customize metric importance in fitness calculation
5. **Combine with tests**: Metrics complement, not replace, functional tests

## Troubleshooting

### "Metric requires OpenCV"

Install OpenCV:
```bash
pip install opencv-python
# or
pip install shinka[visual]
```

### No metrics selected

Check project type classification:
```python
project_type = architect._classify_project(prd, language, domain)
print(f"Detected type: {project_type}")
```

### Wrong metrics selected

Use manual selection:
```python
architect = ArchitectAgent(
    auto_detect_metrics=False,
    force_metrics=["metric1", "metric2"]
)
```

## API Reference

### ArchitectAgent

```python
class ArchitectAgent:
    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        auto_detect_metrics: bool = True,
        force_metrics: Optional[List[str]] = None,
        exclude_metrics: Optional[List[str]] = None,
    )
    
    def define_quality_contract(
        self,
        prd: str,
        project_language: Optional[str] = None,
        project_domain: Optional[str] = None,
    ) -> QualityContract
```

### QualityContract

```python
@dataclass
class QualityContract:
    project_type: str
    primary_metrics: List[Dict[str, Any]]
    secondary_metrics: List[Dict[str, Any]]
    evaluation_strategy: str
    
    def to_dict() -> Dict[str, Any]
    def to_markdown() -> str
    def get_all_metrics() -> List[Dict[str, Any]]
```

### MetricsRegistry

```python
def get_metrics_registry() -> MetricsRegistry

class MetricsRegistry:
    def register(metric: Metric) -> None
    def get(name: str) -> Optional[Metric]
    def get_by_category(category: MetricCategory) -> List[Metric]
    def list_all() -> List[Metric]
    def list_names() -> List[str]
```

## Future Enhancements

1. **Adaptive Weights**: Learn optimal metric weights during evolution
2. **Custom Metrics**: Allow users to define project-specific metrics
3. **Multi-Objective Optimization**: Pareto frontier for conflicting metrics
4. **Metric Correlation Analysis**: Identify redundant metrics
5. **Historical Performance**: Track which metrics predict success

## Conclusion

The Architect Agent transforms qualitative requirements into quantitative optimization targets, enabling gradient-based evolution of software projects. By defining measurable quality metrics, it bridges the gap between research and development, providing clear goals for the Developer Agent and validation criteria for the Predator Agent.
