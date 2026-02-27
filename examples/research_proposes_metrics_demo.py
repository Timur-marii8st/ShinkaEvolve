"""
Research Proposes Metrics Demo.

Demonstrates the new workflow where:
1. Research Agent proposes metrics based on research
2. Architect Agent validates and finalizes metrics
"""

import logging
from pathlib import Path
import shutil

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def demo_research_proposes_metrics():
    """Demonstrate Research Agent proposing metrics."""
    
    print("=" * 80)
    print("RESEARCH PROPOSES METRICS - NEW WORKFLOW")
    print("=" * 80)
    print()
    
    # Import components
    from shinka.agents import ResearchAgent, ArchitectAgent
    from shinka.core import ProjectOrchestrator, FitnessWeights
    from shinka.utils import GitManager
    
    # Setup paths
    results_dir = Path("./demo_output/research_proposes_metrics")
    if results_dir.exists():
        shutil.rmtree(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    
    print("📁 Results directory:", results_dir)
    print()
    
    # Project idea with unique requirements
    project_idea = """
    Create a real-time collaborative code editor (like Google Docs for code).
    
    Key Requirements:
    - Multiple developers can edit simultaneously
    - Changes sync in real-time (< 100ms latency)
    - Support 50+ concurrent users per document
    - Auto-completion appears within 50ms
    - Handles network issues gracefully
    - Cursor positions visible for all users
    """
    
    print("💡 Project Idea:")
    print(project_idea)
    print()
    
    # Step 1: Research Agent (proposes metrics)
    print("=" * 80)
    print("STEP 1: RESEARCH AGENT (Proposes Metrics)")
    print("=" * 80)
    print()
    
    research_agent = ResearchAgent(
        llm_client=None,  # Template mode for demo
        search_tool=None
    )
    
    print("🔍 Researching project...")
    print()
    
    research_result = research_agent.research_project(
        project_idea=project_idea,
        target_language="javascript",
        domain="web"
    )
    
    if not research_result.success:
        print(f"❌ Research failed: {research_result.error_message}")
        return
    
    print("✅ Research completed")
    print()
    
    # Show proposed metrics
    proposed_metrics = research_result.proposed_metrics
    
    if proposed_metrics:
        print("=" * 80)
        print(f"📊 RESEARCH AGENT PROPOSED {len(proposed_metrics)} METRICS")
        print("=" * 80)
        print()
        
        # Group by source
        by_source = {}
        for metric in proposed_metrics:
            source = metric.get('source', 'unknown')
            if source not in by_source:
                by_source[source] = []
            by_source[source].append(metric)
        
        for source, metrics in sorted(by_source.items()):
            print(f"From {source}:")
            for metric in metrics:
                print(f"  • {metric['name']}")
                print(f"    Description: {metric['description']}")
                print(f"    Target: {metric['suggested_target']}")
                print(f"    Priority: {metric.get('priority', 'medium')}")
                print(f"    Rationale: {metric.get('rationale', 'N/A')}")
                print()
        
        print(f"Total proposed: {len(proposed_metrics)} metrics")
        print()
    else:
        print("⚠️  No metrics proposed (template mode)")
        print()
    
    # Show PRD with metrics
    print("=" * 80)
    print("PRD WITH METRICS SECTION")
    print("=" * 80)
    print()
    print(research_result.prd[:2000])
    print("...")
    print()
    
    # Step 2: Architect Agent (validates metrics)
    print("=" * 80)
    print("STEP 2: ARCHITECT AGENT (Validates & Finalizes)")
    print("=" * 80)
    print()
    
    architect_agent = ArchitectAgent(
        llm_client=None,  # Rule-based mode
        auto_detect_metrics=True
    )
    
    print("🏗️  Validating proposed metrics...")
    print()
    
    quality_contract = architect_agent.define_quality_contract(
        prd=research_result.prd,
        project_language="javascript",
        project_domain="web",
        proposed_metrics=proposed_metrics  # Pass proposed metrics!
    )
    
    print("✅ Quality Contract created")
    print()
    
    # Show validation results
    all_metrics = quality_contract.get_all_metrics()
    
    print("=" * 80)
    print(f"📋 FINAL QUALITY CONTRACT ({len(all_metrics)} metrics)")
    print("=" * 80)
    print()
    
    # Identify which metrics came from where
    proposed_names = {m['name'] for m in (proposed_metrics or [])}
    
    validated_from_research = []
    added_by_architect = []
    
    for metric in all_metrics:
        if metric['name'] in proposed_names:
            validated_from_research.append(metric)
        else:
            added_by_architect.append(metric)
    
    if validated_from_research:
        print(f"✅ Validated from Research ({len(validated_from_research)}):")
        for metric in validated_from_research:
            print(f"  • {metric['name']}: {metric['target']}")
        print()
    
    if added_by_architect:
        print(f"➕ Added by Architect ({len(added_by_architect)}):")
        for metric in added_by_architect:
            print(f"  • {metric['name']}: {metric['target']}")
        print()
    
    # Show full contract
    print("=" * 80)
    print("COMPLETE QUALITY CONTRACT")
    print("=" * 80)
    print()
    print(quality_contract.to_markdown())
    print()
    
    # Step 3: Full workflow with orchestrator
    print("=" * 80)
    print("STEP 3: FULL WORKFLOW WITH ORCHESTRATOR")
    print("=" * 80)
    print()
    
    git_manager = GitManager(repo_path=str(results_dir / "repo"))
    
    orchestrator = ProjectOrchestrator(
        git_manager=git_manager,
        research_agent=research_agent,
        architect_agent=architect_agent,
        results_dir=str(results_dir),
        use_quality_metrics=True,
        verbose=True
    )
    
    print("🚀 Running full workflow...")
    print()
    
    result = orchestrator.initialize_generation_zero(
        project_idea=project_idea,
        project_language="javascript",
        project_domain="web"
    )
    
    if result.success:
        print("✅ Generation 0 initialized")
        print()
        print("📋 Generation Log:")
        print(result.generation_log)
        print()
        
        # Show final quality contract
        final_contract = result.new_program.artifacts.get("quality_contract")
        if final_contract:
            print("=" * 80)
            print("FINAL QUALITY CONTRACT IN DATABASE")
            print("=" * 80)
            print()
            print(f"Project Type: {final_contract['project_type']}")
            print(f"Total Metrics: {len(final_contract['primary_metrics']) + len(final_contract['secondary_metrics'])}")
            print()
    else:
        print(f"❌ Failed: {result.error_message}")
    
    # Summary
    print("=" * 80)
    print("WORKFLOW SUMMARY")
    print("=" * 80)
    print()
    print("✅ New Workflow:")
    print("   1. Research Agent analyzes domain and competitors")
    print("   2. Research Agent PROPOSES metrics based on findings")
    print("   3. Architect Agent VALIDATES proposed metrics")
    print("   4. Architect Agent ADDS standard metrics from registry")
    print("   5. Architect Agent CREATES final Quality Contract")
    print()
    print("🎯 Benefits:")
    print("   • Research Agent has richer context (competitors, best practices)")
    print("   • Architect Agent focuses on validation and technical details")
    print("   • No duplication of analysis")
    print("   • Better separation of concerns")
    print()
    print("📊 Results:")
    if proposed_metrics:
        print(f"   • Research proposed: {len(proposed_metrics)} metrics")
    print(f"   • Architect validated: {len(validated_from_research)} metrics")
    print(f"   • Architect added: {len(added_by_architect)} metrics")
    print(f"   • Total in contract: {len(all_metrics)} metrics")
    print()


def demo_comparison():
    """Compare old vs new workflow."""
    
    print("=" * 80)
    print("OLD VS NEW WORKFLOW COMPARISON")
    print("=" * 80)
    print()
    
    print("OLD WORKFLOW:")
    print("  Research Agent → PRD")
    print("  Architect Agent → Analyzes PRD + Selects metrics")
    print()
    print("  Problems:")
    print("  ❌ Architect repeats analysis Research already did")
    print("  ❌ Architect doesn't see competitor/best practice context")
    print("  ❌ Duplication of LLM calls")
    print()
    
    print("NEW WORKFLOW:")
    print("  Research Agent → PRD + Proposed Metrics")
    print("  Architect Agent → Validates + Finalizes metrics")
    print()
    print("  Benefits:")
    print("  ✅ Research has full context (competitors, practices)")
    print("  ✅ Architect focuses on validation")
    print("  ✅ No duplication")
    print("  ✅ Better separation of concerns")
    print()
    
    print("ANALOGY:")
    print("  Research Agent = Product Manager")
    print("    → Knows WHAT to measure (business goals)")
    print()
    print("  Architect Agent = Tech Lead")
    print("    → Knows HOW to measure (technical implementation)")
    print()


if __name__ == "__main__":
    print()
    print("🎯 Research Proposes Metrics Demo")
    print()
    print("This demo shows the NEW workflow where Research Agent")
    print("proposes metrics and Architect Agent validates them.")
    print()
    
    try:
        # Run main demo
        demo_research_proposes_metrics()
        
        print()
        print("=" * 80)
        print()
        
        # Show comparison
        demo_comparison()
        
        print("=" * 80)
        print("✅ Demo completed!")
        print("=" * 80)
        
    except Exception as e:
        import traceback
        print(f"❌ Demo failed: {e}")
        print()
        print("Traceback:")
        print(traceback.format_exc())
