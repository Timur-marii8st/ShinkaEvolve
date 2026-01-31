"""
Demo: Research Agent for PRD Generation

This example demonstrates how to use the Research Agent to:
1. Analyze a project idea
2. Search for competitors
3. Recommend technology stack
4. Generate comprehensive PRD
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shinka.agents import ResearchAgent


def demo_basic_research():
    """Demonstrate basic research without LLM."""
    print("\n" + "="*80)
    print("DEMO 1: Basic Research (No LLM)")
    print("="*80 + "\n")
    
    # Initialize agent without LLM (uses templates)
    agent = ResearchAgent(verbose=True)
    
    # Research a project idea
    project_idea = """
    Create a Python library for efficient data validation.
    The library should support:
    - Schema definition with type hints
    - Nested object validation
    - Custom validators
    - Clear error messages
    - High performance
    """
    
    result = agent.research_project(
        project_idea=project_idea,
        target_language="python",
        domain="library",
        constraints=[
            "Must be compatible with Python 3.8+",
            "No heavy dependencies",
            "Performance critical - should handle 10k+ validations/sec"
        ]
    )
    
    if result.success:
        print("\n✅ Research completed successfully!\n")
        
        print("📊 Competitors Found:")
        for comp in result.competitors:
            print(f"  - {comp['name']}: {comp['description']}")
        
        print("\n🔧 Recommended Tech Stack:")
        for category, items in result.tech_stack.items():
            print(f"  {category}: {items}")
        
        print(f"\n📝 Best Practices: {len(result.best_practices)} identified")
        for practice in result.best_practices[:5]:
            print(f"  - {practice}")
        
        print("\n📄 PRD Preview (first 500 chars):")
        print("-" * 80)
        print(result.prd[:500] + "...")
        print("-" * 80)
        
        # Save PRD
        output_path = Path("./research_output/validation_library_PRD.md")
        agent.save_prd(result.prd, str(output_path))
        print(f"\n💾 Full PRD saved to: {output_path}")
        
    else:
        print(f"\n❌ Research failed: {result.error_message}")


def demo_web_api_research():
    """Demonstrate research for a web API project."""
    print("\n" + "="*80)
    print("DEMO 2: Web API Research")
    print("="*80 + "\n")
    
    agent = ResearchAgent(verbose=True)
    
    project_idea = """
    Build a RESTful API for a task management system.
    Features:
    - User authentication (JWT)
    - CRUD operations for tasks
    - Task assignment and collaboration
    - Real-time notifications
    - Search and filtering
    """
    
    result = agent.research_project(
        project_idea=project_idea,
        target_language="python",
        domain="web",
        constraints=[
            "Must support 1000+ concurrent users",
            "Response time < 100ms for most endpoints",
            "PostgreSQL database"
        ]
    )
    
    if result.success:
        print("\n✅ Research completed!\n")
        
        print("🔧 Tech Stack Recommendations:")
        for category, items in result.tech_stack.items():
            if isinstance(items, list):
                print(f"  {category}:")
                for item in items:
                    print(f"    - {item}")
            else:
                print(f"  {category}: {items}")
        
        # Save PRD
        output_path = Path("./research_output/task_api_PRD.md")
        agent.save_prd(result.prd, str(output_path))
        print(f"\n💾 PRD saved to: {output_path}")


def demo_ml_project_research():
    """Demonstrate research for a machine learning project."""
    print("\n" + "="*80)
    print("DEMO 3: ML Project Research")
    print("="*80 + "\n")
    
    agent = ResearchAgent(verbose=True)
    
    project_idea = """
    Develop a machine learning model for sentiment analysis.
    Requirements:
    - Support multiple languages
    - Real-time inference
    - Model versioning and A/B testing
    - Explainable predictions
    - Continuous learning pipeline
    """
    
    result = agent.research_project(
        project_idea=project_idea,
        target_language="python",
        domain="ml",
        constraints=[
            "Inference latency < 50ms",
            "Model size < 500MB",
            "Support for GPU acceleration"
        ]
    )
    
    if result.success:
        print("\n✅ Research completed!\n")
        
        print("📚 Best Practices for ML Projects:")
        ml_practices = [p for p in result.best_practices if "model" in p.lower() or "data" in p.lower()]
        for practice in ml_practices:
            print(f"  - {practice}")
        
        # Save PRD
        output_path = Path("./research_output/sentiment_ml_PRD.md")
        agent.save_prd(result.prd, str(output_path))
        print(f"\n💾 PRD saved to: {output_path}")


def demo_with_llm():
    """Demonstrate research with LLM integration."""
    print("\n" + "="*80)
    print("DEMO 4: Research with LLM (Advanced)")
    print("="*80 + "\n")
    
    print("⚠️  This demo requires LLM configuration.")
    print("To enable LLM-powered PRD generation:")
    print("  1. Set DEVELOPER_LLM_API_KEY environment variable")
    print("  2. Initialize ResearchAgent with LLMClient")
    print("\nExample:")
    print("  from shinka.llm import LLMClient")
    print("  llm = LLMClient(model_names=['gpt-4'])")
    print("  agent = ResearchAgent(llm_client=llm)")
    print("\nFor now, using template-based generation...")
    
    # For demonstration, we'll use template-based
    demo_basic_research()


def main():
    """Main entry point."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                    Research Agent Demo                                       ║
║                    PRD Generation & Analysis                                 ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

This demo shows how to use the Research Agent to:
- Analyze project ideas
- Find competitors and similar projects
- Recommend technology stacks
- Generate comprehensive Product Requirements Documents (PRDs)

The agent can work in two modes:
1. Template-based (no LLM required) - Good for quick PRDs
2. LLM-powered (requires API key) - Generates detailed, customized PRDs
""")
    
    print("\nSelect a demo:")
    print("1. Basic Research (Data Validation Library)")
    print("2. Web API Research (Task Management)")
    print("3. ML Project Research (Sentiment Analysis)")
    print("4. All Demos")
    print("5. Exit")
    
    choice = input("\nEnter choice (1-5): ").strip()
    
    if choice == "1":
        demo_basic_research()
    elif choice == "2":
        demo_web_api_research()
    elif choice == "3":
        demo_ml_project_research()
    elif choice == "4":
        demo_basic_research()
        demo_web_api_research()
        demo_ml_project_research()
    elif choice == "5":
        print("\nGoodbye!")
        return
    else:
        print("\nInvalid choice. Running basic demo...")
        demo_basic_research()
    
    print("\n" + "="*80)
    print("Demo completed! Check ./research_output/ for generated PRDs.")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
