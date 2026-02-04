#!/usr/bin/env python3
"""
Task Scheduler Evolution with Ensemble Novelty Judge

This example demonstrates:
1. Evolution of a task scheduling algorithm
2. Use of ensemble novelty judge with multiple LLMs
3. Different voting strategies for novelty assessment
4. Async parallel queries for faster execution
"""

from shinka.core import EvolutionRunner, EvolutionConfig
from shinka.database import DatabaseConfig
from shinka.launch import LocalJobConfig

# Job configuration
job_config = LocalJobConfig(eval_program_path="evaluate.py")

# Database configuration with island-based evolution
db_config = DatabaseConfig(
    db_path="evolution_db.sqlite",
    num_islands=3,  # 3 islands for diverse exploration
    archive_size=50,
    # Inspiration parameters
    elite_selection_ratio=0.3,
    num_archive_inspirations=3,
    num_top_k_inspirations=2,
    # Parent selection
    parent_selection_strategy="weighted",
    parent_selection_lambda=8.0,
    # Island migration
    migration_interval=15,
    migration_rate=0.15,
    island_elitism=True,
)

# Task description for the LLM
task_sys_msg = """You are an expert in algorithm design and optimization, specializing in task scheduling problems.

Your goal is to create an efficient task scheduling algorithm that minimizes the total completion time (makespan) while respecting:
1. Task dependencies (a task can only start after all its dependencies complete)
2. Resource constraints (max 3 parallel resources)
3. Task durations and resource requirements

Key optimization strategies to explore:
1. **Priority-based scheduling**: Assign priorities based on critical path, slack time, or resource requirements
2. **List scheduling heuristics**: Longest Processing Time (LPT), Shortest Processing Time (SPT), Critical Path Method (CPM)
3. **Resource-aware scheduling**: Balance resource utilization to avoid bottlenecks
4. **Dependency-aware ordering**: Schedule tasks on critical paths first
5. **Look-ahead strategies**: Consider future task availability when making scheduling decisions
6. **Backfilling**: Fill idle time slots with smaller tasks
7. **Dynamic programming**: Use memoization for optimal subproblem solutions
8. **Greedy with local search**: Start with greedy, then improve with local optimization

The current baseline uses a simple greedy approach (longest task first). 
Your evolved algorithms should significantly outperform this baseline.

Best known theoretical lower bound for this problem instance is around 15-16 time units.
Try to get as close as possible to this bound!

Make sure your solution:
- Respects all task dependencies
- Never exceeds resource constraints
- Assigns valid start/end times to all tasks
- Correctly calculates the makespan
"""

# Evolution configuration with ensemble judge
evo_config = EvolutionConfig(
    task_sys_msg=task_sys_msg,
    
    # Patch types and probabilities
    patch_types=["diff", "full", "cross"],
    patch_type_probs=[0.5, 0.4, 0.1],
    
    # Evolution parameters
    num_generations=100,
    max_parallel_jobs=4,
    max_patch_resamples=3,
    max_patch_attempts=5,
    
    # Job type
    job_type="local",
    language="python",
    
    # LLM models for code generation
    llm_models=[
        "deepseek/deepseek-v3.2",
        "anthropic/claude-sonnet-4.5",
        "moonshotai/kimi-k2.5",
        "minimax/minimax-m2.1",
        "z-ai/glm-4.7",
        "google/gemini-3-flash-preview"
    ],
    llm_kwargs=dict(
        temperature=0.5,
        max_tokens=10000,
    ),
    
    # Dynamic model selection
    llm_dynamic_selection="ucb1",
    llm_dynamic_selection_kwargs=dict(exploration_coef=1.5),
    
    # Meta-learning for recommendations
    meta_rec_interval=10,
    meta_llm_models=["google/gemini-3-flash-preview"],
    meta_llm_kwargs=dict(temperature=0.5, max_tokens=5000),
    
    # Embedding for code similarity
    # Note: Set to None if you don't have OpenAI API key
    # embedding_model=None,  # Disables embedding-based similarity
    embedding_model="qwen/qwen3-embedding-8b",
    code_embed_sim_threshold=0.98,
    
    # ========================================
    # ENSEMBLE NOVELTY JUDGE CONFIGURATION
    # ========================================
    use_ensemble_judge=True,  # Enable ensemble judge
    
    # Multiple LLM judges for novelty assessment
    novelty_llm_models=[
        "google/gemini-3-flash-preview",           # Fast and cheap
        "moonshotai/kimi-k2.5",                # Balanced
        "anthropic/claude-sonnet-4.5",  # High quality
    ],
    
    # Weights for each judge (auto-normalized)
    # Higher weight = more influence on final decision
    novelty_llm_weights=[0.3, 0.4, 0.3],
    
    # Voting strategy options:
    # - "weighted_average": Weighted average of judge scores (default)
    # - "majority": Simple majority vote
    # - "unanimous": All judges must agree
    # - "cascading": Cheap models first, expensive if uncertain (TODO)
    novelty_voting_strategy="weighted_average",
    
    # Decision threshold (0.0-1.0)
    # Higher = more strict novelty requirement
    novelty_decision_threshold=0.5,
    
    # Use async queries for parallel execution (3x faster!)
    use_async_judges=True,
    
    # LLM kwargs for novelty judges
    novelty_llm_kwargs=dict(temperature=0.3, max_tokens=2000),
    
    # Maximum novelty check attempts
    max_novelty_attempts=3,
    
    # Initial program
    init_program_path="initial.py",
    
    # Results directory
    results_dir="results_task_scheduler",
)


def main():
    """Run the evolution with ensemble novelty judge."""
    print("=" * 80)
    print("Task Scheduler Evolution with Ensemble Novelty Judge")
    print("=" * 80)
    print(f"\nConfiguration:")
    print(f"  Generations: {evo_config.num_generations}")
    print(f"  Parallel jobs: {evo_config.max_parallel_jobs}")
    print(f"  Islands: {db_config.num_islands}")
    print(f"\nEnsemble Judge:")
    print(f"  Enabled: {evo_config.use_ensemble_judge}")
    print(f"  Judges: {len(evo_config.novelty_llm_models)}")
    print(f"  Models: {evo_config.novelty_llm_models}")
    print(f"  Weights: {evo_config.novelty_llm_weights}")
    print(f"  Strategy: {evo_config.novelty_voting_strategy}")
    print(f"  Threshold: {evo_config.novelty_decision_threshold}")
    print(f"  Async: {evo_config.use_async_judges}")
    print("=" * 80)
    print()
    
    evo_runner = EvolutionRunner(
        evo_config=evo_config,
        job_config=job_config,
        db_config=db_config,
        verbose=True,
    )
    
    evo_runner.run()
    
    print("\n" + "=" * 80)
    print("Evolution completed!")
    print("=" * 80)
    print(f"\nResults saved to: {evo_config.results_dir}")
    print(f"Database: {evo_config.results_dir}/evolution_db.sqlite")
    print("\nTo visualize results, run:")
    print(f"  shinka_visualize {evo_config.results_dir}")


if __name__ == "__main__":
    main()
