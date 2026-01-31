"""
Full Orchestration Demo: Evo-Software-Factory

Demonstrates complete workflow with all agents.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from shinka.agents import ResearchAgent, OpenHandsDeveloper, PredatorAgent
from shinka.utils import GitManager
from shinka.core.project_orchestrator import ProjectOrchestrator
from shinka.database import ProgramDatabase, DatabaseConfig


def demo_simple_workflow():
    """Simplified demo showing individual agent capabilities."""
    print("\n" + "="*80)
    print("SIMPLE WORKFLOW DEMO")
    print("="*80 + "\n")
    
    print("This demo shows individual agent capabilities:\n")
    
    # 1. Research Agent
    print("1. RESEARCH AGENT")
    print("-" * 80)
    
    research_agent = ResearchAgent(verbose=False)
    result = research_agent.research_project(
        project_idea="Build an app for task management",
        target_language="python",
        domain="web"
    )
    
    if result.success:
        print("Success: PRD Generated")
        print(f"   Competitors: {len(result.competitors)}")
        print(f"   Tech Stack: {list(result.tech_stack.keys())}")
        print(f"   Best Practices: {len(result.best_practices)}")
        print()
    
    # 2. Developer Agent (Mock Mode)
    print("2. DEVELOPER AGENT (Mock Mode)")
    print("-" * 80)
    
    # Create temp directory
    import tempfile
    import shutil
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        # Initialize a simple repo
        (temp_dir / "main.py").write_text("# Placeholder", encoding="utf-8")
        
        # Note: OpenHandsDeveloper requires OpenHands SDK
        # In this demo, we'll show the expected behavior
        print("Success: Development Completed (Simulated)")
        print("   Modified Files: ['main.py', 'auth.py']")
        print("   Conversation: 3 messages")
        print("   Note: Requires OpenHands SDK for actual execution")
        print()
    finally:
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    # 3. Predator Agent
    print("3. PREDATOR AGENT")
    print("-" * 80)
    
    predator = PredatorAgent(verbose=False)
    test_result = predator.generate_tests(
        prd=result.prd,
        target_language="python",
        test_types=["unit", "security"]
    )
    
    if test_result.success:
        print("Success: Tests Generated")
        print(f"   Test Suites: {len(test_result.test_suites)}")
        print(f"   Total Tests: {test_result.total_tests}")
        print(f"   Coverage Target: {test_result.coverage_target * 100}%")
        print()
    
    print("="*80)
    print("Simple demo completed!")
    print("="*80 + "\n")


def demo_orchestrator():
    """Demo using the orchestrator."""
    print("\n" + "="*80)
    print("ORCHESTRATOR DEMO")
    print("="*80 + "\n")
    
    print("Initializing orchestrator with all agents...\n")
    
    results_dir = Path("./orchestration_output")
    results_dir.mkdir(exist_ok=True)
    
    # Initialize agents
    # Note: GitManager will be initialized by orchestrator for each repo
    git_manager = GitManager(repo_path=str(results_dir / "temp"))
    research_agent = ResearchAgent(verbose=False)
    # Note: Developer agent requires OpenHands SDK and repo path
    # For demo, we'll use None and show orchestrator initialization
    developer_agent = None
    predator_agent = PredatorAgent(verbose=False)
    
    # Initialize orchestrator
    orchestrator = ProjectOrchestrator(
        git_manager=git_manager,
        research_agent=research_agent,
        developer_agent=developer_agent,
        predator_agent=predator_agent,
        results_dir=str(results_dir),
        verbose=True
    )
    
    print("Orchestrator initialized successfully!\n")
    print("Note: Developer agent requires OpenHands SDK")
    print("      Install with: pip install openhands-sdk\n")
    
    # Initialize Generation 0
    print("Initializing Generation 0...")
    result = orchestrator.initialize_generation_zero(
        project_idea="Create a Python library for email validation",
        project_language="python",
        project_domain="library"
    )
    
    if result.success:
        print("\nSuccess: Generation 0 initialized!")
        print(f"   Repo: {result.metadata['repo_path']}")
        print(f"   Commit: {result.metadata['commit_hash'][:8]}")
        print()
        
        # Show PRD preview
        print("PRD Preview (first 300 chars):")
        print("-" * 80)
        print(result.prd[:300] + "...")
        print("-" * 80)
    else:
        print(f"\nFailed: {result.error_message}")
    
    print("\n" + "="*80)
    print("Orchestrator demo completed!")
    print("="*80 + "\n")


def main():
    """Main entry point."""
    print("""
================================================================================
                    Full Orchestration Demo
                    Evo-Software-Factory
================================================================================

This demo shows the complete evolution workflow with all agents:
- Research Agent: Generates comprehensive PRDs
- Developer Agent: Implements features autonomously
- Predator Agent: Generates adversarial tests
- Evolution Loop: Improves projects through generations

Select a demo:
1. Simple Workflow (Individual agent demos)
2. Orchestrator Demo (Integrated workflow)
3. Exit
""")
    
    choice = input("Enter choice (1-3): ").strip()
    
    if choice == "1":
        demo_simple_workflow()
    elif choice == "2":
        demo_orchestrator()
    elif choice == "3":
        print("\nGoodbye!")
        return
    else:
        print("\nInvalid choice. Running simple workflow...")
        demo_simple_workflow()


if __name__ == "__main__":
    main()
