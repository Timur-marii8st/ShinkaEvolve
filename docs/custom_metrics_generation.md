# Custom Metrics Generation

## Overview

Architect Agent can **generate custom metrics** using LLM for unique project requirements that aren't covered by the standard metrics library.

This enables:
- Domain-specific quality measurement
- Novel quality dimensions
- Project-specific constraints
- Unique optimization targets

## How It Works

### 1. Analysis Phase

Architect Agent analyzes the PRD to identify:
- Unique requirements not covered by standard metrics
- Domain-specific quality dimensions
- Novel constraints or targets
- Project-specific success criteria

### 2. Generation Phase

Using LLM, generates custom metric specifications:
- **Name**: Unique identifier (e.g., `sync_latency_p95`)
- **Description**: What the metric measures
- **Category**: visual, usability, performance, security, custom
- **Target**: Desired value or range
- **Weight**: Importance (0.0-1.0)
- **Calculation Code**: Python function to compute metric
- **Dependencies**: Required libraries
- **Rationale**: Why this metric matters

### 3. Integration Phase

Custom metrics are:
- Converted to Metric class instances
- Added to Quality Contract
- Used in test generation (Predator Agent)
- Evaluated in fitness calculation

## Example

### Input: Unique Requirements

```markdown
## Real-time Collaborative Code Editor

Requirements:
- Changes must propagate within 100ms
- Support 50+ concurrent users
- Auto-completion within 50ms
- Network resilience (handle 500ms latency)
```

### Output: Custom Metrics

```python
[
  {
    "name": "sync_latency_p95",
    "description": "95th percentile latency for sync operations",
    "category": "performance",
    "target_range": [0, 0.1],  # 0-100ms
    "target_operator": "<",
    "weight": 0.25,
    "calculation_code": """
def calculate(data):
    import numpy as np
    latencies = data.get('sync_latencies', [])
    if not latencies:
        return 0.0
    return np.percentile(latencies, 95)
""",
    "dependencies": ["numpy"],
    "rationale": "Critical for real-time collaboration UX"
  },
  
  {
    "name": "concurrent_user_capacity",
    "description": "Maximum concurrent users before degradation",
    "category": "performance",
    "target_range": [50, 1000],
    "target_operator": ">=",
    "weight": 0.20,
    "calculation_code": """
def calculate(data):
    users = data.get('concurrent_users', 0)
    response_time = data.get('avg_response_time', 0)
    # Capacity = users where response_time < 200ms
    if response_time < 0.2:
        return users
    return 0
""",
    "dependencies": [],
    "rationale": "Must support 50+ users per document"
  },
  
  {
    "name": "network_resilience_score",
    "description": "Ability to handle poor network conditions",
    "category": "custom",
    "target_range": [0.8, 1.0],
    "target_operator": "range",
    "weight": 0.15,
    "calculation_code": """
def calculate(data):
    recovery_time = data.get('recovery_time', 10)
    data_loss = data.get('data_loss_rate', 1.0)
    
    # Score based on recovery time and data loss
    recovery_score = max(0, 1 - recovery_time / 10)
    data_score = 1 - data_loss
    
    return (recovery_score + data_score) / 2
""",
    "dependencies": [],
    "rationale": "Must handle network issues gracefully"
  }
]
```

## Usage

### Basic Usage

```python
from shinka.agents import ArchitectAgent
from shinka.llm import LLMClient

# Initialize with LLM
llm_client = LLMClient(model_name="gpt-4o-mini")

architect = ArchitectAgent(
    llm_client=llm_client,
    auto_detect_metrics=True
)

# Generate contract (includes custom metrics)
contract = architect.define_quality_contract(
    prd=prd_text,
    project_language="javascript",
    project_domain="web"
)

# Custom metrics are automatically included!
all_metrics = contract.get_all_metrics()
```

### Standalone Generation

```python
from shinka.agents.metric_generator import MetricGenerator

generator = MetricGenerator(llm_client)

# Generate custom metrics
custom_specs = generator.generate_custom_metrics(
    prd=prd_text,
    project_type="web_realtime",
    existing_metrics=["response_time", "visual_entropy"],
    max_metrics=3
)

# Inspect specifications
for spec in custom_specs:
    print(f"{spec.name}: {spec.description}")
    print(f"Target: {spec.target_operator} {spec.target_range}")
    print(f"Rationale: {spec.rationale}")
```

### Create Metric Class

```python
from shinka.agents.metric_generator import create_dynamic_metric_class

# Convert spec to Metric instance
metric = create_dynamic_metric_class(custom_specs[0])

# Evaluate
data = {"sync_latencies": [0.05, 0.08, 0.12, 0.09]}
result = metric.evaluate(data)

print(f"Value: {result.value:.3f}")
print(f"Passed: {result.passed}")
```

## LLM Prompt

The system uses this prompt structure:

```
You are an expert software architect defining quality metrics.

PROJECT TYPE: {project_type}

PRD SUMMARY:
{prd_excerpt}

EXISTING METRICS:
{existing_metric_names}

TASK: Generate {N} CUSTOM quality metrics that are:
1. Specific to this project's unique requirements
2. NOT covered by existing metrics
3. Measurable and quantifiable
4. Relevant to project success

For each metric, provide:
- name: snake_case identifier
- description: Clear explanation
- category: [visual, usability, engagement, game, performance, security, custom]
- target_range: (min, max) or (threshold,)
- target_operator: ["range", ">", "<", ">=", "<=", "=="]
- weight: 0.0-1.0
- calculation_code: Python function
- dependencies: Required libraries
- rationale: Why it matters

RESPOND WITH VALID JSON ARRAY: [...]
```

## Validation

Generated metrics are validated for:
- **Name**: Valid Python identifier
- **Weight**: Between 0.0 and 1.0
- **Target Range**: Non-empty tuple
- **Operator**: Valid comparison operator
- **Calculation Code**: Contains function definition
- **Syntax**: Valid Python code

Invalid metrics are rejected with warnings.

## Integration with Workflow

```
PRD
 ↓
Architect Agent
 ↓
1. Select standard metrics (from registry)
 ↓
2. Generate custom metrics (with LLM)
 ↓
3. Combine into Quality Contract
 ↓
Predator Agent
 ↓
Generate tests for ALL metrics (standard + custom)
 ↓
Evaluation
 ↓
Fitness includes custom metrics
```

## Benefits

### 1. Domain-Specific Optimization

**E-commerce**:
- `checkout_click_count` - Minimize clicks to purchase
- `cart_abandonment_rate` - Reduce cart abandonment
- `product_discovery_time` - Improve findability

**Real-time Collaboration**:
- `sync_latency_p95` - Sub-100ms synchronization
- `conflict_resolution_rate` - Automatic conflict handling
- `presence_update_latency` - Cursor position updates

**Video Games**:
- `frame_time_consistency` - Smooth frame pacing
- `input_lag_p99` - Responsive controls
- `loading_screen_ratio` - Minimize loading time

### 2. Novel Quality Dimensions

Capture aspects not in standard library:
- Network resilience
- Concurrent user capacity
- Data consistency under load
- Recovery time from failures

### 3. Project-Specific Constraints

Enforce unique requirements:
- "Must support 50+ concurrent users"
- "Sync latency < 100ms"
- "Auto-completion < 50ms"
- "Memory usage < 500MB per user"

### 4. Actionable Targets

Provides clear optimization goals:
- Developer knows what to optimize
- Measurable progress
- Concrete success criteria

## Limitations

### Current Limitations

1. **Calculation Code**: Simple functions only (no complex ML)
2. **Dependencies**: Standard libraries only (numpy, scipy, statistics)
3. **Validation**: Basic syntax checking (not execution)
4. **Language**: Python only (for now)

### Future Enhancements

1. **Multi-Language**: Generate metrics for JavaScript, Rust, etc.
2. **Complex Calculations**: Support ML models, computer vision
3. **Automatic Testing**: Validate calculation code execution
4. **Metric Evolution**: Refine metrics based on usage
5. **Community Sharing**: Share successful custom metrics

## Best Practices

### 1. Clear Requirements

Provide detailed, specific requirements in PRD:
```markdown
❌ Bad: "Should be fast"
✅ Good: "Sync latency must be < 100ms for 95% of operations"

❌ Bad: "Support many users"
✅ Good: "Must support 50+ concurrent users per document"
```

### 2. Measurable Targets

Define concrete, measurable targets:
```markdown
❌ Bad: "Good performance"
✅ Good: "Response time < 200ms, CPU < 30%, Memory < 500MB"
```

### 3. Unique Aspects

Focus on what makes your project special:
```markdown
❌ Bad: Generic metrics (already in library)
✅ Good: Domain-specific constraints (real-time sync, concurrent users)
```

### 4. Simple Calculations

Keep calculation code simple:
```python
❌ Bad: Complex ML model, external API calls
✅ Good: Simple math, statistics, percentiles
```

## Examples

### Example 1: Real-time Collaboration

```python
prd = """
Real-time collaborative code editor:
- Sync latency < 100ms
- Support 50+ concurrent users
- Auto-completion < 50ms
- Network resilience (500ms latency)
"""

# Generates:
# - sync_latency_p95
# - concurrent_user_capacity
# - autocomplete_response_time
# - network_resilience_score
```

### Example 2: E-commerce Platform

```python
prd = """
E-commerce platform:
- Checkout in < 3 clicks
- Product discovery < 5 seconds
- Cart abandonment < 20%
- Mobile-first (< 3s load time)
"""

# Generates:
# - checkout_click_count
# - product_discovery_time
# - cart_abandonment_rate
# - mobile_load_time
```

### Example 3: Video Game

```python
prd = """
Action game:
- Frame time consistency (< 2ms variance)
- Input lag < 50ms (99th percentile)
- Loading screens < 10% of playtime
- Smooth difficulty curve
"""

# Generates:
# - frame_time_variance
# - input_lag_p99
# - loading_screen_ratio
# - difficulty_progression_smoothness
```

## Troubleshooting

### No Custom Metrics Generated

**Cause**: LLM not available or requirements not unique enough

**Solution**:
1. Check LLM client initialization
2. Provide more specific, unique requirements
3. Ensure requirements aren't covered by standard metrics

### Invalid Calculation Code

**Cause**: LLM generated invalid Python syntax

**Solution**:
1. Check logs for validation errors
2. Manually fix calculation code
3. Use simpler requirements (LLM generates simpler code)

### Metrics Not Evaluated

**Cause**: Missing data in evaluation

**Solution**:
1. Ensure test data includes required fields
2. Check metric dependencies are installed
3. Add error handling in calculation code

## Conclusion

Custom metrics generation enables:
- ✅ Domain-specific optimization
- ✅ Novel quality dimensions
- ✅ Project-specific constraints
- ✅ Actionable targets

This makes Architect Agent truly adaptive to any project's unique needs!

---

**Try it**: `python examples/custom_metrics_demo.py`
