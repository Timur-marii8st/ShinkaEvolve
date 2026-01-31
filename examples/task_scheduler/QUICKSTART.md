# Task Scheduler - Quick Start Guide

Get started with task scheduler evolution in 5 minutes!

## Prerequisites

```bash
# Ensure you have API keys in .env file
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

## Step 1: Test Baseline (Instant - No LLM)

```bash
cd examples/task_scheduler
python evaluate.py --program_path initial.py --results_dir test_results
```

**Expected output:**
```
✓ Evaluation and Validation completed successfully.
Metrics:
  combined_score: -5.18
  makespan: 22.0
  efficiency: 1.68
```

**Why so fast?** This only runs Python code - no LLM calls!

The baseline achieves **makespan of 22** time units.

## Step 2: Quick Demo Evolution (5-10 min, $0.50-1)

For a quick test of the evolution system:

```bash
python run_evo_quick.py
```

This runs a **fast demo** with:
- 10 generations (instead of 100)
- 2 judges (instead of 3)
- 2 parallel jobs (instead of 4)
- **Still uses ensemble judge!**

**Expected runtime:** ~5-10 minutes
**Expected cost:** ~$0.50-1.00

## Step 3: Full Evolution (30-60 min, $4-6)

For the complete experience:

```bash
python run_evo.py
```

This will:
1. Initialize 3 islands with the baseline algorithm
2. Evolve for 100 generations using ensemble judge
3. Save results to `results_task_scheduler/`

**Expected runtime:** ~30-60 minutes (depends on API speed)
**Expected cost:** ~$4-6

## Understanding Runtime

| Command | What it does | LLM Calls | Time | Cost |
|---------|-------------|-----------|------|------|
| `evaluate.py` | Test one solution | ❌ None | ~0 sec | $0 |
| `run_evo_quick.py` | 10 generations | ✅ ~50-80 | 5-10 min | $0.50-1 |
| `run_evo.py` | 100 generations | ✅ ~400-500 | 30-60 min | $4-6 |

**Why evaluate.py is instant:**
- Only runs Python code (no LLM)
- Just validates the schedule
- Calculates metrics
- No API calls needed

**Why run_evo.py takes time:**
- Each generation needs LLM to mutate code
- Ensemble judge uses 3 LLMs per novelty check
- 100 generations × 4 parallel jobs = lots of API calls
- But produces much better solutions!

## Step 3: Monitor Progress

Watch the console output:

```
Generation 10/100: Best makespan: 20.5 (improvement: 7%)
Generation 20/100: Best makespan: 19.0 (improvement: 14%)
Generation 30/100: Best makespan: 18.0 (improvement: 18%)
...
```

## Step 4: View Results

```bash
# Open web visualization
shinka_visualize results_task_scheduler
```

Or check the best solution:

```bash
# Best solution is in results_task_scheduler/best/main.py
python evaluate.py --program_path results_task_scheduler/best/main.py
```

## Understanding the Output

### Metrics Explained

- **makespan**: Total time to complete all tasks (lower is better)
- **efficiency**: Total work / makespan (higher is better)
- **combined_score**: -makespan + efficiency * 10 (higher is better)
- **avg_waiting_time**: Average time tasks wait after dependencies complete

### Ensemble Judge Output

During evolution, you'll see:

```
NOVELTY CHECK: Ensemble decision: NOVEL (confidence: 0.85, cost: $0.0023)
Judge Votes:
  [gpt-4o-mini] ✓ NOVEL (weight: 0.30)
  [gpt-4o] ✓ NOVEL (weight: 0.40)
  [claude-sonnet-4] ✓ NOVEL (weight: 0.30)
```

This shows:
- All 3 judges agreed the solution is novel
- High confidence (0.85) due to unanimous agreement
- Low cost ($0.0023) for the novelty check

## Customization

### Quick Tweaks

**Faster evolution (fewer generations):**
```python
num_generations=50  # Instead of 100
```

**More parallel jobs:**
```python
max_parallel_jobs=8  # Instead of 4
```

**Cheaper ensemble judge:**
```python
novelty_llm_models=["gpt-4o-mini", "gpt-4o-mini", "gpt-4o-mini"]
```

### Voting Strategies

**Try majority voting:**
```python
novelty_voting_strategy="majority"
```

**Try unanimous (strict):**
```python
novelty_voting_strategy="unanimous"
```

## Troubleshooting

### "No module named 'shinka'"

```bash
# Install in development mode
pip install -e .
```

### "API key not found"

Create `.env` file in project root:
```bash
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

### Evolution is slow

Enable async judges (should be default):
```python
use_async_judges=True
```

### High API costs

Use only cheap models:
```python
novelty_llm_models=["gpt-4o-mini"]
use_ensemble_judge=False
```

## Next Steps

1. **Experiment with strategies**: Try different voting strategies
2. **Tune parameters**: Adjust weights, thresholds, number of judges
3. **Compare results**: Run with/without ensemble judge
4. **Analyze costs**: Check `evolution_run.log` for detailed cost breakdown
5. **Read full docs**: See [README.md](README.md) for detailed documentation

## Expected Results Timeline

| Generation | Makespan | Improvement | Strategy |
|-----------|----------|-------------|----------|
| 0 (baseline) | 22.0 | 0% | Greedy longest-first |
| 25 | 19-20 | 10-15% | Priority-based |
| 50 | 18-19 | 15-20% | Resource-aware |
| 75 | 17-18 | 20-25% | Look-ahead heuristics |
| 100 | 16-17 | 25-30% | Near-optimal! |

**Theoretical lower bound**: ~15-16 time units

Good luck evolving! 🚀
