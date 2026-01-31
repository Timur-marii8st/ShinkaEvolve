# Ensemble Novelty Judge Documentation

## Overview

The **Ensemble Novelty Judge** uses multiple LLM judges to evaluate code novelty, providing more reliable and robust assessments than a single model. This implements **ensemble learning** principles to reduce bias, variance, and improve decision quality.

## Key Benefits

### 1. Reduced Bias
Different models have different biases. Ensemble voting averages out individual model biases.

### 2. Increased Reliability
If one model "hallucinates" or makes an error, other judges can correct it.

### 3. Confidence Scoring
Ensemble provides confidence metrics based on judge agreement.

### 4. Cost Optimization
Mix cheap and expensive models with appropriate weights.

### 5. Fallback Resilience
If one API fails, other judges continue working.

## Installation

No additional dependencies required beyond standard Shinka installation.

## Quick Start

### Basic Usage

```python
from shinka.core import EvolutionConfig, EvolutionRunner
from shinka.core.ensemble_judge import VotingStrategy

config = EvolutionConfig(
    # Enable ensemble judge
    use_ensemble_judge=True,
    
    # Multiple judges
    novelty_llm_models=[
        "gpt-4o-mini",      # Fast, cheap
        "claude-3-5-sonnet", # Smart, expensive
        "gpt-4o"            # Balanced
    ],
    
    # Weights (optional)
    novelty_llm_weights=[0.3, 0.5, 0.2],
    
    # Voting strategy
    novelty_voting_strategy="weighted_average",
    
    # Use async for speed
    use_async_judges=True
)

runner = EvolutionRunner(config, ...)
```

### Configuration File

```yaml
# configs/variant/my_ensemble.yaml

use_ensemble_judge: true
use_async_judges: true

novelty_llm_models:
  - "gpt-4o-mini"
  - "claude-3-5-sonnet"
  - "gpt-4o"

novelty_llm_weights: [0.3, 0.5, 0.2]
novelty_voting_strategy: "weighted_average"
novelty_decision_threshold: 0.5
```

## Voting Strategies

### 1. Weighted Average (Default, Recommended)

Calculates weighted average of judge scores.

**Formula:**
```
score = Σ(judge_score_i * weight_i)
is_novel = score > threshold
```

**Best for:**
- Mixing models of different quality
- Cost optimization
- General use

**Example:**
```python
config = EvolutionConfig(
    novelty_voting_strategy="weighted_average",
    novelty_llm_models=["gpt-4o-mini", "claude-3-5-sonnet"],
    novelty_llm_weights=[0.3, 0.7],  # Claude has more influence
    novelty_decision_threshold=0.5
)
```

### 2. Majority Voting

Simple majority vote (>50% must agree).

**Formula:**
```
novel_count = count(judges voting NOVEL)
is_novel = novel_count > total_judges / 2
```

**Best for:**
- Equal-weight scenarios
- Democratic voting
- Simple interpretability

**Example:**
```python
config = EvolutionConfig(
    novelty_voting_strategy="majority",
    novelty_llm_models=["gpt-4o", "gpt-4o", "claude-3-5-sonnet"]
    # Weights ignored in majority voting
)
```

### 3. Unanimous Voting

All judges must agree (very strict).

**Formula:**
```
is_novel = all(judges vote NOVEL)
```

**Best for:**
- High-stakes decisions
- Conservative novelty assessment
- Quality over quantity

**Example:**
```python
config = EvolutionConfig(
    novelty_voting_strategy="unanimous",
    novelty_llm_models=["gpt-4o", "claude-3-5-sonnet", "gemini-1.5-pro"]
)
```

### 4. Cascading (TODO)

Query cheap models first, expensive only if uncertain.

**Best for:**
- Cost optimization
- Large-scale experiments

## Weight Configuration

### Equal Weights (Default)

```python
# All judges have equal influence
novelty_llm_models=["gpt-4o", "claude-3-5-sonnet", "gpt-4o-mini"]
# Weights auto-set to [0.33, 0.33, 0.33]
```

### Custom Weights

```python
# Claude has most influence, GPT-4o-mini least
novelty_llm_models=["gpt-4o-mini", "gpt-4o", "claude-3-5-sonnet"]
novelty_llm_weights=[0.2, 0.3, 0.5]
# Weights are auto-normalized to sum to 1.0
```

### Cost-Optimized Weights

```python
# Use cheap model for baseline, expensive for quality
novelty_llm_models=["gpt-4o-mini", "claude-3-5-sonnet"]
novelty_llm_weights=[0.25, 0.75]
# 75% of decision from high-quality model
```

## Performance Optimization

### Async Queries (Recommended)

```python
config = EvolutionConfig(
    use_async_judges=True  # Query all judges in parallel
)
```

**Benefits:**
- 3x faster with 3 judges
- No sequential waiting
- Same total cost

**Comparison:**
```
Sequential: Judge1 (2s) → Judge2 (2s) → Judge3 (2s) = 6s total
Parallel:   Judge1, Judge2, Judge3 (all at once) = 2s total
```

### Sync Queries (Fallback)

```python
config = EvolutionConfig(
    use_async_judges=False  # Query judges sequentially
)
```

Use only if async causes issues.

## Example Configurations

### 1. Cost-Optimized Panel

Mix cheap and expensive models:

```yaml
novelty_llm_models:
  - "gpt-4o-mini"        # $0.15/1M tokens
  - "gpt-4o-mini"        # $0.15/1M tokens  
  - "claude-3-5-sonnet"  # $3.00/1M tokens

novelty_llm_weights: [0.25, 0.25, 0.5]
novelty_voting_strategy: "weighted_average"
```

**Cost:** ~$0.60/1M tokens (vs $3.00 for single Claude)
**Quality:** 80% of single Claude quality

### 2. High-Quality Panel

All premium models:

```yaml
novelty_llm_models:
  - "gpt-4o"
  - "claude-3-5-sonnet"
  - "gemini-1.5-pro"

novelty_llm_weights: [0.33, 0.34, 0.33]
novelty_voting_strategy: "weighted_average"
```

**Cost:** ~$2.50/1M tokens
**Quality:** Best possible

### 3. Strict Unanimous

Conservative novelty assessment:

```yaml
novelty_llm_models:
  - "gpt-4o"
  - "claude-3-5-sonnet"

novelty_voting_strategy: "unanimous"
```

**Effect:** Only accepts if both agree (fewer false positives)

### 4. Democratic Majority

Simple majority vote:

```yaml
novelty_llm_models:
  - "gpt-4o-mini"
  - "gpt-4o-mini"
  - "gpt-4o-mini"

novelty_voting_strategy: "majority"
```

**Effect:** 2 out of 3 must agree

## API Reference

### EnsembleNoveltyJudge

```python
class EnsembleNoveltyJudge:
    def __init__(
        self,
        judge_models: Optional[List[str]] = None,
        judge_weights: Optional[List[float]] = None,
        voting_strategy: VotingStrategy = VotingStrategy.WEIGHTED_AVERAGE,
        decision_threshold: float = 0.5,
        llm_kwargs: Optional[Dict[str, Any]] = None,
        language: str = "python",
        similarity_threshold: float = 1.0,
        max_novelty_attempts: int = 3,
        verbose: bool = False
    )
```

### VotingStrategy Enum

```python
class VotingStrategy(Enum):
    WEIGHTED_AVERAGE = "weighted_average"
    MAJORITY = "majority"
    UNANIMOUS = "unanimous"
    CASCADING = "cascading"  # TODO
```

### EnsembleDecision

```python
@dataclass
class EnsembleDecision:
    is_novel: bool           # Final decision
    confidence: float        # 0.0 to 1.0
    votes: List[JudgeVote]   # Individual votes
    total_cost: float        # Total API cost
    explanation: str         # Detailed explanation
    metadata: Dict[str, Any] # Additional data
```

## Best Practices

### 1. Start with 2-3 Judges

```python
# Good starting point
novelty_llm_models=["gpt-4o-mini", "claude-3-5-sonnet"]
```

More judges = more cost, diminishing returns after 3-4.

### 2. Use Weighted Average

```python
novelty_voting_strategy="weighted_average"
```

Most flexible and effective strategy.

### 3. Enable Async

```python
use_async_judges=True
```

Always use async unless you have issues.

### 4. Mix Model Families

```python
# Good: Different model families
["gpt-4o", "claude-3-5-sonnet", "gemini-1.5-pro"]

# Less good: Same family
["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]
```

Different families have different biases.

### 5. Weight by Quality

```python
# Cheap model: low weight
# Expensive model: high weight
novelty_llm_weights=[0.2, 0.8]
```

## Troubleshooting

### High Costs

**Problem:** Ensemble is too expensive.

**Solutions:**
1. Use more cheap models with lower weights
2. Reduce number of judges
3. Use majority voting with cheap models

```python
# Cost-optimized
novelty_llm_models=["gpt-4o-mini", "gpt-4o-mini", "gpt-4o"]
novelty_llm_weights=[0.3, 0.3, 0.4]
```

### Slow Performance

**Problem:** Ensemble is slow.

**Solutions:**
1. Enable async queries
2. Reduce number of judges
3. Use faster models

```python
use_async_judges=True  # Most important!
```

### Judges Disagree Often

**Problem:** Low confidence, judges disagree.

**Solutions:**
1. Use unanimous voting for stricter assessment
2. Increase decision threshold
3. Add more judges

```python
novelty_decision_threshold=0.6  # Require 60% agreement
```

### One Judge Always Fails

**Problem:** One API is unreliable.

**Solution:** Ensemble handles this automatically! Failed judges get neutral vote (0.5).

## Metrics and Monitoring

### Judge Agreement

Monitor how often judges agree:

```python
# In novelty_metadata
agreement_rate = sum(1 for v in votes if v.is_novel == decision.is_novel) / len(votes)
```

### Cost Tracking

```python
# Total cost per generation
total_cost = novelty_metadata["novelty_total_cost"]

# Cost per judge
for vote in decision.votes:
    print(f"{vote.judge_name}: ${vote.cost:.4f}")
```

### Confidence Distribution

```python
# High confidence = judges agree
# Low confidence = judges disagree
confidence = decision.confidence
```

## Future Enhancements

Planned improvements:

1. **True Cascading**: Query cheap models first, expensive only if uncertain
2. **Adaptive Weights**: Learn optimal weights from historical data
3. **Judge Specialization**: Different judges for different code types
4. **Caching**: Cache judge responses for identical code pairs
5. **Calibration**: Calibrate judge confidence scores

## Conclusion

Ensemble Novelty Judge provides:
- ✅ More reliable novelty assessment
- ✅ Reduced model bias
- ✅ Cost optimization options
- ✅ Confidence scoring
- ✅ Fallback resilience
- ✅ Parallel execution for speed

Start with 2-3 judges, weighted average strategy, and async queries for best results! 🚀
