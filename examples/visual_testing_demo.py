"""
Visual Testing Demo.

Demonstrates VLM-based visual quality assessment for web applications.
"""

import asyncio
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def demo_basic_visual_test():
    """Basic visual testing demo."""
    from shinka.visual_testing import VisualTester
    
    print("=" * 80)
    print("BASIC VISUAL TESTING DEMO")
    print("=" * 80)
    print()
    
    # Configuration
    app_url = "http://localhost:3000"
    routes = ["/", "/about", "/contact"]
    
    print(f"📱 Application URL: {app_url}")
    print(f"📄 Routes to test: {', '.join(routes)}")
    print()
    
    # Create tester
    tester = VisualTester(
        app_url=app_url,
        routes=routes,
        vlm_provider="openai",  # or "anthropic", "google"
        test_buttons=True,
        test_responsive=True,
        max_buttons_per_page=5
    )
    
    # Run audit
    print("🚀 Starting visual audit...")
    print()
    
    results = await tester.run_full_audit()
    
    # Display results
    print()
    print("=" * 80)
    print("RESULTS")
    print("=" * 80)
    print()
    
    overall = results["overall_scores"]
    summary = results["summary"]
    
    print(f"📊 Overall Score: {overall['average']:.1f}/10 (Grade: {summary['grade']})")
    print(f"   Desktop Average: {overall['desktop_avg']:.1f}/10")
    print(f"   Responsive Average: {overall['responsive_avg']:.1f}/10")
    print(f"   Button Success Rate: {overall['button_success_rate']*100:.0f}%")
    print()
    
    print(f"📄 Pages Tested: {overall['pages_tested']}")
    print(f"❌ Pages Failed: {overall['pages_failed']}")
    print()
    
    if summary['top_issues']:
        print("⚠️  Top Issues:")
        for i, issue in enumerate(summary['top_issues'], 1):
            print(f"   {i}. {issue}")
        print()
    
    if summary['top_recommendations']:
        print("💡 Top Recommendations:")
        for i, rec in enumerate(summary['top_recommendations'], 1):
            print(f"   {i}. {rec}")
        print()
    
    print(f"📁 Artifacts saved: {results['artifacts_dir']}")
    print()


async def demo_quick_test():
    """Quick test with minimal configuration."""
    from shinka.visual_testing import quick_test
    
    print("=" * 80)
    print("QUICK TEST DEMO")
    print("=" * 80)
    print()
    
    results = await quick_test(
        app_url="http://localhost:3000",
        routes=["/"],
        vlm_provider="openai"
    )
    
    print(f"✅ Quick test complete!")
    print(f"   Score: {results['overall_scores']['average']:.1f}/10")
    print()


async def demo_with_metrics():
    """Demo integration with metrics system."""
    from shinka.metrics.visual_vlm import VLMVisualQualityMetric
    
    print("=" * 80)
    print("METRICS INTEGRATION DEMO")
    print("=" * 80)
    print()
    
    # Create metric
    metric = VLMVisualQualityMetric(
        app_port=3000,
        routes=["/", "/dashboard"],
        vlm_provider="openai",
        test_buttons=True,
        test_responsive=True
    )
    
    print(f"📊 Metric: {metric.name}")
    print(f"   Description: {metric.description}")
    print(f"   Target: {metric.target_range}")
    print(f"   Weight: {metric.weight}")
    print()
    
    # Evaluate (requires running application)
    print("🔍 Evaluating...")
    
    data = {
        "project_dir": "./my_project",
        "artifacts_dir": "./artifacts",
        "routes": ["/", "/dashboard"]
    }
    
    try:
        result = metric.evaluate(data)
        
        print()
        print(f"✅ Evaluation complete!")
        print(f"   Value: {result.value:.2f}")
        print(f"   Passed: {result.passed}")
        print(f"   Message: {result.message}")
        print()
    
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        print("   (Make sure application is running on port 3000)")
        print()


def demo_docker_compose():
    """Show Docker Compose usage."""
    print("=" * 80)
    print("DOCKER COMPOSE USAGE")
    print("=" * 80)
    print()
    
    print("To run visual testing with Docker Compose:")
    print()
    print("1. Set environment variables:")
    print("   export OPENAI_API_KEY='your-key'")
    print("   export PROJECT_DIR='./my_project'")
    print("   export ROUTES='/, /login, /dashboard'")
    print()
    print("2. Run Docker Compose:")
    print("   docker-compose -f docker/docker-compose.visual-test.yml up")
    print()
    print("3. Results will be saved to ./artifacts/visual_testing/")
    print()
    print("Configuration options:")
    print("   VLM_PROVIDER - openai, anthropic, or google (default: openai)")
    print("   VLM_MODEL - model name (default: gpt-4o)")
    print("   TEST_BUTTONS - true/false (default: true)")
    print("   TEST_RESPONSIVE - true/false (default: true)")
    print("   MAX_BUTTONS_PER_PAGE - number (default: 10)")
    print()


async def main():
    """Run all demos."""
    print()
    print("🎨 VISUAL TESTING DEMOS")
    print()
    
    # Demo 1: Basic visual test
    # Uncomment to run (requires running application):
    # await demo_basic_visual_test()
    
    # Demo 2: Quick test
    # Uncomment to run (requires running application):
    # await demo_quick_test()
    
    # Demo 3: Metrics integration
    # Uncomment to run (requires running application):
    # await demo_with_metrics()
    
    # Demo 4: Docker Compose usage (info only)
    demo_docker_compose()
    
    print("=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print()
    print("To run the actual tests, uncomment the demo functions")
    print("and make sure your application is running on port 3000.")
    print()


if __name__ == "__main__":
    asyncio.run(main())
