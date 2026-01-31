"""
Demo: Project Mode Evolution with Evo-Software-Factory

This example demonstrates how to evolve a complete software project
instead of a single file, using autonomous agents.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shinka.core.runner import EvolutionRunner, EvolutionConfig
from shinka.database import DatabaseConfig
from shinka.launch import JobConfig


def create_simple_project_template(template_dir: Path):
    """Create a simple Python project template for evolution."""
    template_dir.mkdir(parents=True, exist_ok=True)
    
    # Create main.py
    (template_dir / "main.py").write_text("""
def fibonacci(n):
    \"\"\"Calculate fibonacci number (naive implementation).\"\"\"
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


def main():
    print("Fibonacci(10):", fibonacci(10))


if __name__ == "__main__":
    main()
""".strip())
    
    # Create tests
    tests_dir = template_dir / "tests"
    tests_dir.mkdir(exist_ok=True)
    
    (tests_dir / "__init__.py").write_text("")
    
    (tests_dir / "test_fibonacci.py").write_text("""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import fibonacci


def test_fibonacci_base_cases():
    assert fibonacci(0) == 0
    assert fibonacci(1) == 1


def test_fibonacci_small_numbers():
    assert fibonacci(2) == 1
    assert fibonacci(3) == 2
    assert fibonacci(4) == 3
    assert fibonacci(5) == 5


def test_fibonacci_larger_number():
    assert fibonacci(10) == 55
""".strip())
    
    # Create README
    (template_dir / "README.md").write_text("""
# Fibonacci Calculator

A simple project to calculate Fibonacci numbers.

## Goal
Evolve this project to have:
- Faster fibonacci implementation (memoization, dynamic programming)
- More comprehensive tests
- Better code structure
- Additional utility functions

## Running Tests
```bash
pytest tests/ -v
```
""".strip())
    
    # Create requirements.txt
    (template_dir / "requirements.txt").write_text("pytest>=7.0.0\n")
    
    print(f"Created project template at: {template_dir}")


def run_project_mode_evolution():
    """Run evolution in project mode."""
    
    # Create template if it doesn't exist
    template_path = Path("./templates/fibonacci_project")
    if not template_path.exists():
        print("Creating project template...")
        create_simple_project_template(template_path)
    
    # Configure evolution for project mode
    evo_config = EvolutionConfig(
        # Enable project mode
        project_mode=True,
        project_template_path=str(template_path),
        
        # Use OpenHands agent (will fall back to mock if not installed)
        use_openhands_agent=True,
        agent_llm_config={
            "model": os.getenv("DEVELOPER_MODEL", "anthropic/claude-sonnet-4-5-20250929"),
            "api_key": os.getenv("DEVELOPER_LLM_API_KEY", "mock-key"),
            "base_url": os.getenv("DEVELOPER_LLM_BASE_URL"),
        },
        
        # Evolution parameters
        num_generations=5,
        max_parallel_jobs=1,  # Start with 1 for demo
        max_patch_attempts=3,
        
        # Language
        language="python",
        
        # LLM for meta-recommendations
        llm_models=["azure-gpt-4.1-mini"],
        llm_kwargs={
            "temperature": 0.7,
            "max_tokens": 2000,
        },
        
        # Results
        results_dir="results_project_demo",
    )
    
    # Database configuration
    db_config = DatabaseConfig(
        db_path="evolution_db.sqlite",
        num_islands=2,  # Small for demo
        archive_size=10,
    )
    
    # Job configuration
    job_config = JobConfig(
        job_type="local",
    )
    
    print("\n" + "="*80)
    print("Starting Project Mode Evolution")
    print("="*80)
    print(f"Template: {template_path}")
    print(f"Generations: {evo_config.num_generations}")
    print(f"Results: {evo_config.results_dir}")
    print("="*80 + "\n")
    
    # Create and run evolution
    runner = EvolutionRunner(
        evo_config=evo_config,
        job_config=job_config,
        db_config=db_config,
        verbose=True
    )
    
    try:
        runner.run()
        
        print("\n" + "="*80)
        print("Evolution Complete!")
        print("="*80)
        print(f"Results saved to: {evo_config.results_dir}")
        print(f"Database: {evo_config.results_dir}/{db_config.db_path}")
        print("\nBest solution can be found in: results_project_demo/best/")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\nEvolution failed with error: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main entry point."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                    Evo-Software-Factory Demo                                 ║
║                    Project Mode Evolution                                    ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

This demo shows how to evolve a complete software project using autonomous agents.

NOTE: This demo requires OpenHands SDK for full functionality.
      Without it, the system will run in mock mode for demonstration.

To install OpenHands SDK:
    pip install openhands-sdk

To use real LLMs, set environment variables:
    export DEVELOPER_LLM_API_KEY="your-api-key"
    export DEVELOPER_MODEL="anthropic/claude-sonnet-4-5-20250929"
    
For OpenRouter support:
    export DEVELOPER_LLM_BASE_URL="https://openrouter.ai/api/v1"
""")
    
    response = input("Press Enter to start evolution (or Ctrl+C to cancel)...")
    
    run_project_mode_evolution()


if __name__ == "__main__":
    main()
