# Task Scheduler Evolution Example

This example demonstrates the evolution of a task scheduling algorithm using **Ensemble Novelty Judge** with multiple LLMs.

## Problem Description

**Goal**: Minimize the total completion time (makespan) for scheduling 10 tasks with:
- Task dependencies (some tasks must complete before others can start)
- Resource constraints (maximum 3 parallel resources)
- Variable task durations and resource requirements

**Baseline**: Simple greedy algorithm (longest task first) achieves makespan ~20-22 time units

**Target**: Theoretical lower bound is around 15-16 time units

## Key Features

### 1. Ensemble Novelty Judge
- **Multiple LLM judges**: Uses 3 different models (gpt-4o-mini, gpt-4o, claude-sonnet-4)
- **Weighted voting**: Each judge has configurable weight (0.3, 0.4, 0.3)
- **Async execution**: Parallel queries for 3x faster novelty assessment
- **Voting strategies**: Supports weighted_average, majority, unanimous, cascading

### 2. Island-Based Evolution
- **3 islands**: Diverse exploration of solution space
- **Migration**: Programs migrate between islands every 15 generations
- **Elite protection**: Best programs in each island are protected

### 3. Dynamic Model Selection
- **UCB1 algorithm**: Automatically selects best-performing LLM
- **3 models**: gpt-4o, gpt-4o-mini, claude-sonnet-4
- **Adaptive**: Learns which model works best for this problem

## Files

- `initial.py` - Baseline greedy scheduling algorithm (pure Python, no LLM)
- `evaluate.py` - Validation and metrics calculation (pure Python, no LLM)
- `run_evo.py` - Full evolution configuration with ensemble judge (uses LLM, 30-60 min)
- `run_evo_quick.py` - Quick demo evolution (uses LLM, 5-10 min, $0.50-1)
- `README.md` - This file

**Important:** Only `run_evo.py` and `run_evo_quick.py` use LLM and take time. 
The `evaluate.py` script is instant because it only runs Python code!

## Usage

### Quick Start

```bash
# Navigate to example directory
cd examples/task_scheduler

# Run evolution (requires API keys in .env)
python run_evo.py
```

### Configuration

Edit `run_evo.py` to customize:

```python
# Ensemble judge settings
use_ensemble_judge=True
novelty_llm_models=["gpt-4o-mini", "gpt-4o", "anthropic/claude-sonnet-4"]
novelty_llm_weights=[0.3, 0.4, 0.3]
novelty_voting_strategy="weighted_average"  # or "majority", "unanimous"
novelty_decision_threshold=0.5
use_async_judges=True  # Parallel queries for speed
```

### Test Initial Solution

```bash
# Test the baseline algorithm
python evaluate.py --program_path initial.py --results_dir test_results
```

Expected output:
```
✓ Evaluation and Validation completed successfully.

Metrics:
  combined_score: -12.5
  public: {'schedule': '...', 'num_tasks': 10, 'efficiency': 0.85, ...}
  private: {'makespan': 22.0, 'total_duration': 37}
```

## Evolution Process

### Phase 1: Exploration (Generations 1-30)
- Multiple islands explore different approaches
- Ensemble judge ensures diverse solutions
- Meta-learning identifies promising patterns

### Phase 2: Exploitation (Generations 31-70)
- Focus on best-performing strategies
- Island migration shares successful ideas
- Dynamic model selection optimizes LLM usage

### Phase 3: Refinement (Generations 71-100)
- Fine-tune best solutions
- Optimize edge cases
- Approach theoretical lower bound

## Expected Results

### Baseline (Initial)
- **Makespan**: ~22 time units
- **Efficiency**: ~0.85
- **Strategy**: Greedy (longest first)

### After 50 Generations
- **Makespan**: ~18-19 time units
- **Efficiency**: ~0.90-0.92
- **Strategy**: Priority-based with resource awareness

### After 100 Generations
- **Makespan**: ~16-17 time units (near optimal!)
- **Efficiency**: ~0.94-0.96
- **Strategy**: Sophisticated heuristics with look-ahead

## Visualization

After evolution completes:

```bash
# Visualize evolution progress
shinka_visualize results_task_scheduler
```

This opens a web UI showing:
- Evolution tree (lineage of solutions)
- Performance over time
- Island populations
- Judge agreement rates
- Cost analysis

## Advanced Usage

### Custom Voting Strategy

```python
# Majority voting (simple majority)
novelty_voting_strategy="majority"

# Unanimous (all judges must agree)
novelty_voting_strategy="unanimous"

# Weighted average with custom weights
novelty_llm_weights=[0.2, 0.5, 0.3]  # More weight on gpt-4o
```

### Disable Ensemble Judge

```python
# Use single judge (backward compatible)
use_ensemble_judge=False
novelty_llm_models=["gpt-4o-mini"]
```

### Adjust Novelty Threshold

```python
# More strict (fewer novel solutions accepted)
novelty_decision_threshold=0.7

# More lenient (more novel solutions accepted)
novelty_decision_threshold=0.3
```

## Performance Tips

1. **Use async judges**: Set `use_async_judges=True` for 3x speedup
2. **Balance judge quality vs cost**: Mix cheap (gpt-4o-mini) and expensive (claude) models
3. **Tune weights**: Give more weight to judges that perform better
4. **Monitor costs**: Check `results_task_scheduler/evolution_run.log` for API costs

## Troubleshooting

### High API Costs
- Reduce number of judges: `novelty_llm_models=["gpt-4o-mini"]`
- Use cheaper models: Replace claude with gpt-4o-mini
- Increase similarity threshold: `code_embed_sim_threshold=0.99`

### Slow Evolution
- Enable async: `use_async_judges=True`
- Increase parallel jobs: `max_parallel_jobs=8`
- Reduce novelty attempts: `max_novelty_attempts=2`

### Poor Results
- Increase generations: `num_generations=200`
- Adjust voting strategy: Try "majority" or "unanimous"
- Tune decision threshold: Lower to 0.3 for more diversity

## Comparison with Circle Packing

| Feature | Circle Packing | Task Scheduler |
|---------|---------------|----------------|
| Problem Type | Geometric optimization | Combinatorial optimization |
| Objective | Maximize sum of radii | Minimize makespan |
| Constraints | No overlap, inside square | Dependencies, resources |
| Baseline | Simple grid pattern | Greedy longest-first |
| Optimal | ~2.635 (known) | ~15-16 (theoretical) |
| Ensemble Judge | No | **Yes** (3 judges) |
| Async Queries | No | **Yes** (3x faster) |

## References

- [Task Scheduling Problem](https://en.wikipedia.org/wiki/Job_shop_scheduling)
- [List Scheduling Algorithms](https://en.wikipedia.org/wiki/List_scheduling)
- [Ensemble Novelty Judge Documentation](../../docs/ensemble_judge.md)
- [Shinka Evolution Framework](../../README.md)

## License

Same as parent project (see root LICENSE file)
