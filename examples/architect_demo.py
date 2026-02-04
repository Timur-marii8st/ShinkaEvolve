"""
Architect Agent Demo - Quality Metrics Definition

Demonstrates how Architect Agent analyzes PRDs and defines measurable quality metrics.
"""

import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

from shinka.agents import ArchitectAgent, ResearchAgent
from shinka.metrics import get_metrics_registry
from shinka.llm import LLMClient


def demo_metrics_registry():
    """Demo 1: Explore available metrics."""
    print("\n" + "="*80)
    print("DEMO 1: Available Metrics Registry")
    print("="*80 + "\n")
    
    registry = get_metrics_registry()
    
    print(f"Total metrics available: {len(registry.list_all())}\n")
    
    # Group by category
    from shinka.metrics.base import MetricCategory
    for category in MetricCategory:
        metrics = registry.get_by_category(category)
        if metrics:
            print(f"\n{category.value.upper()} Metrics ({len(metrics)}):")
            for metric in metrics:
                print(f"  - {metric.name}: {metric.description}")
                if metric.target_range:
                    print(f"    Target: {metric.target_range} ({metric.target_operator})")


def demo_architect_basic():
    """Demo 2: Basic Architect Agent usage (no LLM)."""
    print("\n" + "="*80)
    print("DEMO 2: Architect Agent - Rule-Based Selection")
    print("="*80 + "\n")
    
    # Create architect without LLM (rule-based only)
    architect = ArchitectAgent(
        llm_client=None,
        auto_detect_metrics=True
    )
    
    # Example PRD for a web UI project
    prd = """
    # Task Scheduler Web Application
    
    ## Overview
    Build a modern web-based task scheduler with drag-and-drop interface.
    
    ## Features
    - Visual calendar view
    - Drag-and-drop task management
    - Real-time updates
    - Mobile responsive design
    
    ## Technical Requirements
    - React frontend
    - REST API backend
    - PostgreSQL database
    """
    
    # Define quality contract
    contract = architect.define_quality_contract(
        prd=prd,
        project_language="javascript",
        project_domain="web"
    )
    
    print(f"Project Type: {contract.project_type}")
    print(f"\nPrimary Metrics ({len(contract.primary_metrics)}):")
    for metric in contract.primary_metrics:
        print(f"  - {metric['name']}: {metric['description']}")
        print(f"    Target: {metric['target']}, Weight: {metric['weight']}")
    
    print(f"\nSecondary Metrics ({len(contract.secondary_metrics)}):")
    for metric in contract.secondary_metrics:
        print(f"  - {metric['name']}: {metric['target']}")
    
    print("\n--- Quality Contract Markdown ---\n")
    print(contract.to_markdown())


def demo_architect_game():
    """Demo 3: Game project metrics."""
    print("\n" + "="*80)
    print("DEMO 3: Architect Agent - Game Project")
    print("="*80 + "\n")
    
    architect = ArchitectAgent(auto_detect_metrics=True)
    
    prd = """
    # Action Platformer Game
    
    ## Overview
    Fast-paced 2D platformer with combat and exploration.
    
    ## Gameplay
    - Dynamic combat system
    - Challenging boss fights
    - Exploration and secrets
    - Smooth movement mechanics
    
    ## Target Audience
    Hardcore gamers who enjoy challenging gameplay.
    """
    
    contract = architect.define_quality_contract(
        prd=prd,
        project_language="python",
        project_domain="game"
    )
    
    print(f"Project Type: {contract.project_type}")
    print(f"\nSelected Metrics:")
    for metric in contract.get_all_metrics():
        print(f"  - {metric['name']} ({metric['category']})")
        print(f"    {metric['description']}")
        print(f"    Target: {metric['target']}\n")


def demo_architect_with_llm():
    """Demo 4: Architect with LLM refinement."""
    print("\n" + "="*80)
    print("DEMO 4: Architect Agent - LLM-Enhanced Selection")
    print("="*80 + "\n")
    
    try:
        # Initialize LLM client
        llm_client = LLMClient(
            model_name="gpt-4o-mini",
            temperature=0.3
        )
        
        architect = ArchitectAgent(
            llm_client=llm_client,
            auto_detect_metrics=True
        )
        
        prd = """
        # AI-Powered Code Review Tool
        
        ## Overview
        CLI tool that uses LLMs to review code and suggest improvements.
        
        ## Features
        - Static analysis integration
        - LLM-powered suggestions
        - Multiple language support
        - CI/CD integration
        
        ## Quality Focus
        - Fast response times
        - Accurate suggestions
        - Easy to use
        """
        
        contract = architect.define_quality_contract(
            prd=prd,
            project_language="python",
            project_domain="cli"
        )
        
        print(f"Project Type: {contract.project_type}")
        print(f"\nLLM-Enhanced Metrics:")
        for metric in contract.get_all_metrics():
            print(f"  - {metric['name']}: {metric['description']}")
        
        print("\n✓ LLM successfully refined metric selection")
    
    except Exception as e:
        print(f"⚠ LLM demo skipped: {e}")
        print("  (Requires API key in .env)")


def demo_custom_metrics():
    """Demo 5: Custom metric selection."""
    print("\n" + "="*80)
    print("DEMO 5: Custom Metric Selection")
    print("="*80 + "\n")
    
    # Force specific metrics
    architect = ArchitectAgent(
        auto_detect_metrics=False,
        force_metrics=[
            "visual_entropy",
            "symmetry_vertical",
            "response_time",
            "goms_task_time"
        ]
    )
    
    prd = "Simple web dashboard"
    
    contract = architect.define_quality_contract(
        prd=prd,
        project_language="javascript"
    )
    
    print("Forced Metrics:")
    for metric in contract.get_all_metrics():
        print(f"  - {metric['name']}")


def demo_integration_with_research():
    """Demo 6: Full Research + Architect workflow."""
    print("\n" + "="*80)
    print("DEMO 6: Research Agent + Architect Agent Integration")
    print("="*80 + "\n")
    
    try:
        # Step 1: Research Agent generates PRD
        research_agent = ResearchAgent(use_llm=False)  # Template mode
        
        result = research_agent.research_project(
            project_idea="Email validation library",
            target_language="python",
            domain="library"
        )
        
        print("✓ Research Agent generated PRD")
        print(f"  PRD length: {len(result.prd)} characters\n")
        
        # Step 2: Architect Agent defines metrics
        architect = ArchitectAgent(auto_detect_metrics=True)
        
        contract = architect.define_quality_contract(
            prd=result.prd,
            project_language="python",
            project_domain="library"
        )
        
        print("✓ Architect Agent defined metrics")
        print(f"  Total metrics: {len(contract.get_all_metrics())}")
        
        # Step 3: Combine PRD + Metrics
        enhanced_prd = result.prd + "\n\n" + contract.to_markdown()
        
        print(f"\n✓ Enhanced PRD created")
        print(f"  Total length: {len(enhanced_prd)} characters")
        print(f"  Includes {len(contract.primary_metrics)} primary metrics")
        
        # Save to file
        output_path = Path("./architect_demo_output.md")
        output_path.write_text(enhanced_prd, encoding="utf-8")
        print(f"\n✓ Saved to: {output_path}")
    
    except Exception as e:
        print(f"⚠ Integration demo failed: {e}")


def main():
    """Run all demos."""
    print("\n" + "="*80)
    print("ARCHITECT AGENT DEMONSTRATION")
    print("Quality Metrics Definition for Evo-Software-Factory")
    print("="*80)
    
    demos = [
        ("Metrics Registry", demo_metrics_registry),
        ("Basic Usage", demo_architect_basic),
        ("Game Project", demo_architect_game),
        ("LLM Enhancement", demo_architect_with_llm),
        ("Custom Selection", demo_custom_metrics),
        ("Research Integration", demo_integration_with_research),
    ]
    
    for name, demo_func in demos:
        try:
            demo_func()
        except Exception as e:
            print(f"\n⚠ Demo '{name}' failed: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*80)
    print("DEMONSTRATION COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
