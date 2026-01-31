#!/usr/bin/env python3
"""
Quick Demo: Task Scheduler Evolution with Ensemble Judge

Faster version for testing (10 generations instead of 100)
Runtime: ~5-10 minutes
Cost: ~$0.50-1.00
"""

from shinka.core import EvolutionRunner, EvolutionConfig
from shinka.database import DatabaseConfig
from shinka.launch import LocalJobConfig

# Job configuration
job_config = LocalJobConfig(eval_program_path="examples/task_scheduler/evaluate.py")

# Database configuration (simpler for quick demo)
db_config = DatabaseConfig(
    db_path="evolution_db_quick.sqlite",
    num_islands=2,  # Fewer islands
    archive_size=20,  # Smaller archive
    elite_selection_ratio=0.3,
    num_archive_inspirations=2,
    num_top_k_inspirations=1,
    parent_selection_strategy="weighted",
    parent_selection_lambda=8.0,
    migration_interval=5,
    migration_rate=0.15,
)

# Simplified task description
task_sys_msg = """You are an expert in task scheduling algorithms.

Goal: Minimize makespan (total completion time) for 10 tasks with dependencies and resource constraints.

Current baseline: makespan = 22 time units
Target: Get below 20 time units

Try these strategies:
1. Priority-based scheduling (critical path first)
2. Resource-aware scheduling (balance utilization)
3. Look-ahead strategies (consider future tasks)

Make sure to respect all dependencies and resource constraints!"""

# Quick evolution configuration
evo_config = EvolutionConfig(
    task_sys_msg=task_sys_msg,
    
    # Simpler patch strategy
    patch_types=["diff", "full"],
    patch_type_probs=[0.7, 0.3],
    
    # QUICK DEMO: Only 10 generations!
    num_generations=10,
    max_parallel_jobs=2,  # Fewer parallel jobs
    max_patch_resamples=2,
    max_patch_attempts=3,
    
    job_type="local",
    language="python",
    
    # Fewer, cheaper models (OpenRouter compatible)
    llm_models=[
        "x-ai/grok-4.1-fast",  # Cheap and fast
        "moonshotai/kimi-k2.5",  # Better quality
        "deepseek/deepseek-v3.2",  # Open source
    ],
    llm_kwargs=dict(
        temperatures=0.7,
        max_tokens=4000,  # Shorter responses
    ),
    
    # No dynamic selection for speed
    llm_dynamic_selection=None,
    
    # Simpler meta-learning
    meta_rec_interval=5,
    meta_llm_models=["deepseek/deepseek-v3.2"],
    meta_llm_kwargs=dict(temperatures=0.5, max_tokens=2000),
    
    # Embedding (disabled for quick demo - not critical)
    embedding_model=None,  # Disabled to avoid model compatibility issues
    code_embed_sim_threshold=0.98,
    
    # ========================================
    # ENSEMBLE JUDGE (Still enabled!)
    # ========================================
    use_ensemble_judge=True,
    
    # Only 2 judges for speed (instead of 3)
    novelty_llm_models=[
        "z-ai/glm-4.7-flash",
        "xiaomi/mimo-v2-flash",
    ],
    
    novelty_llm_weights=[0.4, 0.6],
    novelty_voting_strategy="weighted_average",
    novelty_decision_threshold=0.5,
    use_async_judges=True,  # Still use async!
    novelty_llm_kwargs=dict(temperatures=0.3, max_tokens=1500),
    max_novelty_attempts=2,
    
    init_program_path="examples/task_scheduler/initial.py",
    results_dir="results_task_scheduler_quick",
)


def main():
    """Run quick demo evolution."""
    print("=" * 80)
    print("QUICK DEMO: Task Scheduler Evolution")
    print("=" * 80)
    print(f"\n⚡ Fast Configuration:")
    print(f"  Generations: {evo_config.num_generations} (instead of 100)")
    print(f"  Parallel jobs: {evo_config.max_parallel_jobs} (instead of 4)")
    print(f"  Islands: {db_config.num_islands} (instead of 3)")
    print(f"  Judges: {len(evo_config.novelty_llm_models)} (instead of 3)")
    print(f"\n⏱️  Expected runtime: 5-10 minutes")
    print(f"💰 Expected cost: $0.50-1.00")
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
    print("Quick demo completed!")
    print("=" * 80)
    print(f"\nResults: {evo_config.results_dir}")
    print(f"Database: {evo_config.results_dir}/evolution_db_quick.sqlite")
    print("\nTo see full evolution (100 generations), run:")
    print("  python run_evo.py")


if __name__ == "__main__":
    main()
