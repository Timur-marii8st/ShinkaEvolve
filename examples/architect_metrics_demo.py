"""
Architect Agent + Metrics Integration Demo.

Demonstrates the complete workflow:
1. Research Agent generates PRD
2. Architect Agent defines quality metrics
3. Predator Agent generates tests (including metrics)
4. Fitness Calculator evaluates with metrics
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shinka.agents import ResearchAgent, ArchitectAgent, PredatorAgent
from shinka.core import FitnessCalculator, FitnessWeights
from shinka.metrics import get_metrics_registry


def demo_1_metrics_registry():
    """Demo 1: Explore metrics registry."""
    print("=" * 80)
    print("DEMO 1: Metrics Registry")
    print("=" * 80)
    
    registry = get_metrics_registry()
    
    print(f"\nTotal metrics: {registry.count()}")
    print(f"\nAvailable metrics:")
    for name in sorted(registry.list_names()):
        metric = registry.get(name)
        print(f"  - {name:30s} ({metric.category.value})")
    
    print("\n" + "=" * 80)


def demo_2_architect_basic():
    """Demo 2: Basic Architect Agent usage."""
    print("\n" + "=" * 80)
    print("DEMO 2: Architect Agent - Basic Usage")
    print("=" * 80)
    
    # Simple PRD
    prd = """
    # Task Scheduler Web App
    
    ## Functional Requirements
    - [ ] Create tasks with title and description
    - [ ] Mark tasks as complete
    - [ ] Delete tasks
    - [ ] Filter tasks by status
    
    ## UI Requirements
    - Clean, modern interface
    - Easy to use
    - Fast response times
    """
    
    # Initialize Architect
    architect = ArchitectAgent(auto_detect_metrics=True)
    
    # Define quality contract
    contract = architect.define_quality_contract(
        prd=prd,
        project_language="javascript",
        project_domain="web"
    )
    
    print(f"\nProject Type: {contract.project_type}")
    print(f"\nPrimary Metrics ({len(contract.primary_metrics)}):")
    for metric in contract.primary_metrics:
        print(f"  - {metric['name']:30s} Target: {metric['target']}")
    
    print(f"\nSecondary Metrics ({len(contract.secondary_metrics)}):")
    for metric in contract.secondary_metrics:
        print(f"  - {metric['name']:30s} Target: {metric['target']}")
    
    print("\n" + "=" * 80)
    
    return contract


def demo_3_predator_with_metrics(contract):
    """Demo 3: Predator generates tests for metrics."""
    print("\n" + "=" * 80)
    print("DEMO 3: Predator Agent - Metrics Tests")
    print("=" * 80)
    
    prd = """
    # Task Scheduler Web App
    
    ## Functional Requirements
    - [ ] Create tasks
    - [ ] Complete tasks
    - [ ] Delete tasks
    """
    
    # Initialize Predator
    predator = PredatorAgent(verbose=False)
    
    # Generate tests including metrics
    result = predator.generate_tests(
        prd=prd,
        target_language="python",
        test_types=["unit"],
        quality_contract=contract.to_dict()
    )
    
    print(f"\nGeneration Status: {'✓ Success' if result.success else '✗ Failed'}")
    print(f"Total Test Suites: {len(result.test_suites)}")
    print(f"Total Tests: {result.total_tests}")
    
    # Show metrics test suite
    for suite in result.test_suites:
        if suite.test_type == "metrics":
            print(f"\n{suite.name}:")
            print(f"  Description: {suite.description}")
            print(f"  Tests: {predator._count_tests_in_suite(suite)}")
            print(f"\n  Preview (first 30 lines):")
            lines = suite.test_code.split("\n")[:30]
            for line in lines:
                print(f"    {line}")
            print("    ...")
    
    print("\n" + "=" * 80)
    
    return result


def demo_4_fitness_with_metrics():
    """Demo 4: Fitness calculation with quality metrics."""
    print("\n" + "=" * 80)
    print("DEMO 4: Fitness Calculator - With Quality Metrics")
    print("=" * 80)
    
    # Custom weights emphasizing quality
    weights = FitnessWeights(
        test_pass_rate=0.25,
        test_improvement=0.15,
        code_coverage=0.10,
        syntax_valid=0.10,
        complexity_penalty=0.10,
        quality_metrics=0.30  # High weight on quality!
    )
    
    calculator = FitnessCalculator(weights=weights)
    
    # Scenario 1: Good tests, good metrics
    print("\nScenario 1: Good tests + Good metrics")
    fitness1, components1 = calculator.calculate(
        test_results={'passed': 8, 'failed': 2, 'total': 10},
        quality_metrics_results={'passed': 4, 'failed': 1, 'total': 5}
    )
    print(f"  Fitness: {fitness1:.3f}")
    print(f"  Test Pass Rate: {components1.test_pass_rate:.3f}")
    print(f"  Quality Metrics: {components1.quality_metrics:.3f}")
    
    # Scenario 2: Poor tests, good metrics
    print("\nScenario 2: Poor tests + Good metrics")
    fitness2, components2 = calculator.calculate(
        test_results={'passed': 3, 'failed': 7, 'total': 10},
        quality_metrics_results={'passed': 4, 'failed': 1, 'total': 5}
    )
    print(f"  Fitness: {fitness2:.3f}")
    print(f"  Test Pass Rate: {components2.test_pass_rate:.3f}")
    print(f"  Quality Metrics: {components2.quality_metrics:.3f}")
    print(f"  → Quality metrics provide gradient even when tests fail!")
    
    # Scenario 3: Good tests, poor metrics
    print("\nScenario 3: Good tests + Poor metrics")
    fitness3, components3 = calculator.calculate(
        test_results={'passed': 8, 'failed': 2, 'total': 10},
        quality_metrics_results={'passed': 1, 'failed': 4, 'total': 5}
    )
    print(f"  Fitness: {fitness3:.3f}")
    print(f"  Test Pass Rate: {components3.test_pass_rate:.3f}")
    print(f"  Quality Metrics: {components3.quality_metrics:.3f}")
    print(f"  → Poor quality penalizes fitness even with passing tests!")
    
    # Scenario 4: Improvement over parent
    print("\nScenario 4: Improvement over parent")
    fitness4, components4 = calculator.calculate(
        test_results={'passed': 5, 'failed': 5, 'total': 10},
        parent_test_results={'passed': 2, 'failed': 8, 'total': 10},
        quality_metrics_results={'passed': 3, 'failed': 2, 'total': 5}
    )
    print(f"  Fitness: {fitness4:.3f}")
    print(f"  Test Pass Rate: {components4.test_pass_rate:.3f}")
    print(f"  Test Improvement: {components4.test_improvement:.3f}")
    print(f"  Quality Metrics: {components4.quality_metrics:.3f}")
    print(f"  → Improvement rewarded even at 50% pass rate!")
    
    print("\n" + "=" * 80)


def demo_5_full_workflow():
    """Demo 5: Complete workflow."""
    print("\n" + "=" * 80)
    print("DEMO 5: Complete Workflow")
    print("=" * 80)
    
    project_idea = "Build a beautiful task scheduler web app with great UX"
    
    print(f"\nProject Idea: {project_idea}")
    
    # Step 1: Research (simplified)
    print("\n[1/4] Research Agent...")
    research = ResearchAgent(llm_client=None, verbose=False)  # Template mode
    research_result = research.research_project(
        project_idea=project_idea,
        target_language="javascript",
        domain="web"
    )
    print(f"  ✓ PRD generated ({len(research_result.prd)} chars)")
    
    # Step 2: Architect
    print("\n[2/4] Architect Agent...")
    architect = ArchitectAgent(auto_detect_metrics=True)
    contract = architect.define_quality_contract(
        prd=research_result.prd,
        project_language="javascript",
        project_domain="web"
    )
    print(f"  ✓ Quality contract defined")
    print(f"    - Primary metrics: {len(contract.primary_metrics)}")
    print(f"    - Secondary metrics: {len(contract.secondary_metrics)}")
    
    # Step 3: Predator
    print("\n[3/4] Predator Agent...")
    predator = PredatorAgent(verbose=False)
    test_result = predator.generate_tests(
        prd=research_result.prd,
        target_language="python",  # For demo
        test_types=["unit"],
        quality_contract=contract.to_dict()
    )
    print(f"  ✓ Tests generated")
    print(f"    - Test suites: {len(test_result.test_suites)}")
    print(f"    - Total tests: {test_result.total_tests}")
    
    # Step 4: Fitness (simulated)
    print("\n[4/4] Fitness Calculator...")
    calculator = FitnessCalculator()
    
    # Simulate test results
    simulated_test_results = {'passed': 7, 'failed': 3, 'total': 10}
    simulated_metrics_results = {'passed': 4, 'failed': 1, 'total': 5}
    
    fitness, components = calculator.calculate(
        test_results=simulated_test_results,
        quality_metrics_results=simulated_metrics_results
    )
    
    print(f"  ✓ Fitness calculated: {fitness:.3f}")
    print(f"    - Test pass rate: {components.test_pass_rate:.3f}")
    print(f"    - Quality metrics: {components.quality_metrics:.3f}")
    
    print("\n✓ Complete workflow executed successfully!")
    print("\n" + "=" * 80)


def main():
    """Run all demos."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 20 + "ARCHITECT AGENT + METRICS DEMO" + " " * 28 + "║")
    print("╚" + "=" * 78 + "╝")
    
    # Demo 1: Registry
    demo_1_metrics_registry()
    
    # Demo 2: Architect
    contract = demo_2_architect_basic()
    
    # Demo 3: Predator with metrics
    demo_3_predator_with_metrics(contract)
    
    # Demo 4: Fitness with metrics
    demo_4_fitness_with_metrics()
    
    # Demo 5: Full workflow
    demo_5_full_workflow()
    
    print("\n" + "=" * 80)
    print("All demos completed successfully!")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
