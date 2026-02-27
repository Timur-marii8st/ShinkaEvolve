"""
Custom Metrics Generation Demo.

Demonstrates how Architect Agent can generate custom metrics
for unique project requirements using LLM.
"""

import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def demo_custom_metrics_generation():
    """Demonstrate custom metric generation."""
    
    print("=" * 80)
    print("CUSTOM METRICS GENERATION DEMO")
    print("=" * 80)
    print()
    
    # Import components
    from shinka.agents import ArchitectAgent
    from shinka.agents.metric_generator import MetricGenerator
    
    # Try to import LLM client
    try:
        from shinka.llm import LLMClient
        
        # Initialize LLM client (you need API key in .env)
        llm_client = LLMClient(
            model_name="gpt-4o-mini",  # Cheap model for demo
            temperature=0.7
        )
        has_llm = True
        print("✅ LLM client initialized")
    except Exception as e:
        print(f"⚠️  LLM not available: {e}")
        print("   Using mock mode for demonstration")
        llm_client = None
        has_llm = False
    
    print()
    
    # Example PRD with unique requirements
    prd = """
# Product Requirements Document

## Project: Real-time Collaborative Code Editor

### Overview
Build a web-based code editor that allows multiple developers to edit code simultaneously,
similar to Google Docs but for programming.

### Unique Requirements

1. **Real-time Synchronization**
   - Changes must propagate to all users within 100ms
   - Conflict resolution must be automatic and intelligent
   - No data loss during concurrent edits

2. **Code Intelligence**
   - Auto-completion must appear within 50ms
   - Syntax highlighting must update in real-time
   - Error detection must be instant

3. **Collaboration Features**
   - Cursor positions of all users must be visible
   - Chat messages must appear within 200ms
   - Presence indicators must update within 500ms

4. **Performance Under Load**
   - Must support 50+ concurrent users per document
   - Memory usage must stay under 500MB per user
   - CPU usage must stay under 30% during idle

5. **Network Resilience**
   - Must handle network latency up to 500ms
   - Must recover from disconnections within 2 seconds
   - Must queue operations during offline mode

### Success Criteria
- Sub-100ms latency for all operations
- Zero data loss
- Smooth experience even with poor network
- Efficient resource usage
"""
    
    print("📋 Project: Real-time Collaborative Code Editor")
    print()
    print("Unique Requirements:")
    print("  • Real-time sync (<100ms)")
    print("  • Code intelligence (<50ms)")
    print("  • Collaboration features")
    print("  • Performance under load (50+ users)")
    print("  • Network resilience")
    print()
    
    if not has_llm:
        print("=" * 80)
        print("MOCK MODE - Showing what WOULD be generated")
        print("=" * 80)
        print()
        
        # Show mock custom metrics
        mock_metrics = [
            {
                "name": "sync_latency_p95",
                "description": "95th percentile latency for synchronization operations",
                "target": "< 100ms",
                "rationale": "Critical for real-time collaboration experience"
            },
            {
                "name": "conflict_resolution_rate",
                "description": "Percentage of conflicts resolved automatically without user intervention",
                "target": "> 95%",
                "rationale": "Ensures smooth collaborative editing"
            },
            {
                "name": "presence_update_latency",
                "description": "Time to update cursor positions and presence indicators",
                "target": "< 500ms",
                "rationale": "Important for awareness of other users"
            }
        ]
        
        print("Custom Metrics that WOULD be generated:")
        print()
        for i, metric in enumerate(mock_metrics, 1):
            print(f"{i}. {metric['name']}")
            print(f"   Description: {metric['description']}")
            print(f"   Target: {metric['target']}")
            print(f"   Rationale: {metric['rationale']}")
            print()
        
        print("=" * 80)
        print("To see REAL generation, set up LLM client with API key")
        print("=" * 80)
        return
    
    # Initialize Architect Agent with LLM
    architect = ArchitectAgent(
        llm_client=llm_client,
        auto_detect_metrics=True
    )
    
    print("=" * 80)
    print("GENERATING CUSTOM METRICS")
    print("=" * 80)
    print()
    
    # Generate quality contract (will include custom metrics)
    contract = architect.define_quality_contract(
        prd=prd,
        project_language="javascript",
        project_domain="web"
    )
    
    print("✅ Quality Contract Generated")
    print()
    
    # Display all metrics
    all_metrics = contract.get_all_metrics()
    
    # Separate standard and custom metrics
    standard_metrics = []
    custom_metrics = []
    
    for metric in all_metrics:
        # Custom metrics have specific naming or can be identified
        if any(keyword in metric['name'] for keyword in ['sync', 'conflict', 'presence', 'latency_p', 'concurrent']):
            custom_metrics.append(metric)
        else:
            standard_metrics.append(metric)
    
    print(f"📊 Total Metrics: {len(all_metrics)}")
    print(f"   Standard: {len(standard_metrics)}")
    print(f"   Custom: {len(custom_metrics)}")
    print()
    
    if custom_metrics:
        print("=" * 80)
        print("✨ CUSTOM METRICS GENERATED BY LLM")
        print("=" * 80)
        print()
        
        for i, metric in enumerate(custom_metrics, 1):
            print(f"{i}. {metric['name']}")
            print(f"   Category: {metric['category']}")
            print(f"   Description: {metric['description']}")
            print(f"   Target: {metric['target']}")
            print(f"   Weight: {metric['weight']}")
            print()
    
    if standard_metrics:
        print("=" * 80)
        print("📦 STANDARD METRICS (from registry)")
        print("=" * 80)
        print()
        
        for metric in standard_metrics[:5]:  # Show first 5
            print(f"  • {metric['name']}: {metric['target']}")
        
        if len(standard_metrics) > 5:
            print(f"  ... and {len(standard_metrics) - 5} more")
        print()
    
    # Show full contract
    print("=" * 80)
    print("COMPLETE QUALITY CONTRACT")
    print("=" * 80)
    print()
    print(contract.to_markdown())
    print()
    
    print("=" * 80)
    print("KEY INSIGHTS")
    print("=" * 80)
    print()
    print("✅ Architect Agent can:")
    print("   1. Analyze unique project requirements")
    print("   2. Generate custom metrics not in standard library")
    print("   3. Define measurable targets for novel quality dimensions")
    print("   4. Create calculation code for new metrics")
    print()
    print("🎯 Benefits:")
    print("   • Domain-specific optimization")
    print("   • Captures unique project constraints")
    print("   • Extends beyond generic metrics")
    print("   • Actionable and measurable")
    print()


def demo_metric_generator_standalone():
    """Demonstrate MetricGenerator standalone."""
    
    print("=" * 80)
    print("METRIC GENERATOR STANDALONE DEMO")
    print("=" * 80)
    print()
    
    from shinka.agents.metric_generator import MetricGenerator, create_dynamic_metric_class
    
    # Try to get LLM
    try:
        from shinka.llm import LLMClient
        llm_client = LLMClient(model_name="gpt-4o-mini")
        has_llm = True
    except:
        print("⚠️  LLM not available - skipping standalone demo")
        return
    
    # Initialize generator
    generator = MetricGenerator(llm_client)
    
    # Example: E-commerce platform
    prd = """
E-commerce platform with focus on:
- Fast checkout (< 3 clicks)
- Product discovery (personalized recommendations)
- Cart abandonment reduction
- Mobile-first design
"""
    
    print("📋 Project: E-commerce Platform")
    print()
    print("Generating custom metrics...")
    print()
    
    # Generate metrics
    custom_specs = generator.generate_custom_metrics(
        prd=prd,
        project_type="web_ecommerce",
        existing_metrics=["response_time", "visual_entropy"],
        max_metrics=3
    )
    
    if custom_specs:
        print(f"✅ Generated {len(custom_specs)} custom metrics")
        print()
        
        for i, spec in enumerate(custom_specs, 1):
            print(f"{i}. {spec.name}")
            print(f"   Description: {spec.description}")
            print(f"   Target: {spec.target_operator} {spec.target_range}")
            print(f"   Weight: {spec.weight}")
            print(f"   Rationale: {spec.rationale}")
            print()
            print(f"   Calculation Code:")
            print("   " + "\n   ".join(spec.calculation_code.split("\n")))
            print()
            
            # Try to create metric class
            try:
                metric = create_dynamic_metric_class(spec)
                print(f"   ✅ Metric class created successfully")
                
                # Try to evaluate with mock data
                mock_data = {"clicks": 2, "time": 1.5}
                result = metric.evaluate(mock_data)
                print(f"   📊 Test evaluation: {result.value:.2f} (passed: {result.passed})")
            except Exception as e:
                print(f"   ❌ Failed to create metric: {e}")
            
            print()
    else:
        print("❌ No metrics generated")
    
    print("=" * 80)


if __name__ == "__main__":
    print()
    print("🎯 Custom Metrics Generation Demo")
    print()
    print("This demo shows how Architect Agent can generate")
    print("custom metrics for unique project requirements.")
    print()
    
    try:
        # Run main demo
        demo_custom_metrics_generation()
        
        print()
        print("=" * 80)
        print()
        
        # Run standalone demo
        demo_metric_generator_standalone()
        
        print("=" * 80)
        print("✅ Demo completed!")
        print("=" * 80)
        
    except Exception as e:
        import traceback
        print(f"❌ Demo failed: {e}")
        print()
        print("Traceback:")
        print(traceback.format_exc())
