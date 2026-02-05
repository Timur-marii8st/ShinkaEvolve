"""
Architect Agent - Dynamic Metric Discovery Demo

Demonstrates how Architect Agent can discover domain-specific metrics
from internet research and generate evaluation code automatically.
"""

import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def demo_metric_discovery():
    """Demonstrate dynamic metric discovery."""
    
    print("=" * 80)
    print("ARCHITECT AGENT - DYNAMIC METRIC DISCOVERY DEMO")
    print("=" * 80)
    print()
    
    # Import agents
    try:
        from shinka.agents import ArchitectAgent
        from shinka.llm import LLMClient
        from shinka.tools import SearchTool
    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure shinka is installed: pip install -e .")
        return
    
    # Example PRDs for different domains
    prds = {
        "RPG Game": """
# Product Requirements Document - Fantasy RPG Game

## 1. Project Overview
Create an immersive fantasy RPG with deep character progression,
engaging combat, and rich storytelling.

## 2. Core Features
- Character creation and customization
- Turn-based combat system
- Quest and storyline progression
- Inventory and equipment management
- Skill tree and leveling system

## 3. Success Criteria
- Player retention > 40% after 7 days
- Average session length > 30 minutes
- Quest completion rate > 60%
""",
        
        "E-commerce Website": """
# Product Requirements Document - E-commerce Platform

## 1. Project Overview
Build a modern e-commerce platform with seamless shopping experience
and secure payment processing.

## 2. Core Features
- Product catalog and search
- Shopping cart and checkout
- User accounts and order history
- Payment gateway integration
- Product recommendations

## 3. Success Criteria
- Conversion rate > 3%
- Cart abandonment < 70%
- Page load time < 2 seconds
""",
        
        "Mobile Fitness App": """
# Product Requirements Document - Fitness Tracking App

## 1. Project Overview
Create a mobile fitness app that helps users track workouts,
nutrition, and achieve their health goals.

## 2. Core Features
- Workout tracking and logging
- Nutrition diary and calorie counting
- Progress visualization and charts
- Social features and challenges
- Personalized workout plans

## 3. Success Criteria
- Daily active users > 30%
- Workout completion rate > 70%
- User engagement score > 0.6
"""
    }
    
    # Initialize LLM client
    print("Initializing LLM client...")
    try:
        llm_client = LLMClient(
            model_name="deepseek/deepseek-chat",  # Cheap model for demo
            api_key=None  # Will use env var
        )
    except Exception as e:
        print(f"Warning: LLM client initialization failed: {e}")
        print("Metric discovery requires LLM. Using mock mode.")
        llm_client = None
    
    # Initialize search tool
    print("Initializing search tool...")
    try:
        search_tool = SearchTool()
    except Exception as e:
        print(f"Warning: Search tool initialization failed: {e}")
        print("Metric discovery requires search. Using mock mode.")
        search_tool = None
    
    # Initialize Architect Agent with discovery enabled
    print("Initializing Architect Agent with metric discovery...")
    architect = ArchitectAgent(
        llm_client=llm_client,
        auto_detect_metrics=True,
        enable_metric_discovery=True,  # Enable discovery!
        search_tool=search_tool
    )
    
    print()
    print("=" * 80)
    print()
    
    # Test each PRD
    for project_name, prd in prds.items():
        print(f"\n{'=' * 80}")
        print(f"PROJECT: {project_name}")
        print(f"{'=' * 80}\n")
        
        # Determine domain
        if "game" in project_name.lower():
            domain = "game"
        elif "commerce" in project_name.lower():
            domain = "web"
        elif "mobile" in project_name.lower():
            domain = "mobile"
        else:
            domain = "general"
        
        # Define quality contract
        print(f"Defining quality contract for {project_name}...")
        print(f"Domain: {domain}")
        print()
        
        try:
            contract = architect.define_quality_contract(
                prd=prd,
                project_language="python",
                project_domain=domain
            )
            
            # Display results
            print(f"\n✓ Quality Contract Generated")
            print(f"  Project Type: {contract.project_type}")
            print(f"  Primary Metrics: {len(contract.primary_metrics)}")
            print(f"  Secondary Metrics: {len(contract.secondary_metrics)}")
            print()
            
            # Show discovered metrics
            all_metrics = contract.get_all_metrics()
            discovered = [m for m in all_metrics if m.get('metadata', {}).get('source') == 'discovered']
            
            if discovered:
                print(f"🔍 DISCOVERED METRICS ({len(discovered)}):")
                print()
                for metric in discovered:
                    print(f"  • {metric['name']}")
                    print(f"    Description: {metric['description']}")
                    print(f"    Category: {metric['category']}")
                    print(f"    Target: {metric['target']}")
                    print(f"    Weight: {metric['weight']}")
                    print(f"    Method: {metric.get('metadata', {}).get('measurement_method', 'N/A')}")
                    print()
            else:
                print("  (No metrics discovered - using predefined metrics only)")
                print()
            
            # Show all metrics
            print(f"📊 ALL METRICS ({len(all_metrics)}):")
            print()
            for i, metric in enumerate(all_metrics, 1):
                source = "🔍 Discovered" if metric.get('metadata', {}).get('source') == 'discovered' else "📚 Predefined"
                print(f"  {i}. {metric['name']} ({source})")
                print(f"     {metric['description']}")
                print(f"     Target: {metric['target']} | Weight: {metric['weight']}")
                print()
            
            # Show markdown output
            print("\n" + "─" * 80)
            print("QUALITY CONTRACT (Markdown for PRD):")
            print("─" * 80)
            print(contract.to_markdown())
            print()
            
        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()
        
        print("\n" + "=" * 80)
        input("\nPress Enter to continue to next project...")


def demo_manual_discovery():
    """Demonstrate manual metric discovery for specific domain."""
    
    print("\n" + "=" * 80)
    print("MANUAL METRIC DISCOVERY")
    print("=" * 80)
    print()
    
    try:
        from shinka.agents import ArchitectAgent
        from shinka.llm import LLMClient
        from shinka.tools import SearchTool
    except ImportError as e:
        print(f"Error: {e}")
        return
    
    # Initialize
    llm_client = LLMClient(model_name="deepseek/deepseek-chat")
    search_tool = SearchTool()
    architect = ArchitectAgent(
        llm_client=llm_client,
        enable_metric_discovery=True,
        search_tool=search_tool
    )
    
    # Test discovery directly
    project_type = "game_rpg"
    prd = "Fantasy RPG with character progression and combat"
    
    print(f"Discovering metrics for: {project_type}")
    print(f"PRD: {prd}")
    print()
    
    try:
        discovered_metrics = architect.discover_domain_metrics(project_type, prd)
        
        print(f"\n✓ Discovered {len(discovered_metrics)} metrics:")
        print()
        
        for metric in discovered_metrics:
            print(f"  • {metric.name}")
            print(f"    Category: {metric.category.value}")
            print(f"    Description: {metric.description}")
            print(f"    Target: {metric.target_operator} {metric.target_range}")
            print(f"    Weight: {metric.weight}")
            print()
            
            # Test evaluation
            print(f"    Testing evaluation function...")
            test_data = {'value': 0.75}
            result = metric.evaluate_func(test_data)
            print(f"    Result: {result.message}")
            print()
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main demo function."""
    
    print("\n" + "=" * 80)
    print("ARCHITECT AGENT - METRIC DISCOVERY DEMO")
    print("=" * 80)
    print()
    print("This demo shows how Architect Agent can:")
    print("1. Search the internet for domain-specific quality metrics")
    print("2. Extract metric definitions using LLM")
    print("3. Generate Python evaluation functions automatically")
    print("4. Integrate discovered metrics with predefined ones")
    print()
    print("=" * 80)
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    
    try:
        from shinka.agents import ArchitectAgent
        print("✓ Architect Agent available")
    except ImportError:
        print("✗ Architect Agent not available")
        return
    
    try:
        from shinka.llm import LLMClient
        print("✓ LLM Client available")
    except ImportError:
        print("✗ LLM Client not available (required for discovery)")
        print("  Install with: pip install openai anthropic")
        return
    
    try:
        from shinka.tools import SearchTool
        print("✓ Search Tool available")
    except ImportError:
        print("✗ Search Tool not available (required for discovery)")
        print("  Make sure search tool is implemented")
        return
    
    print()
    print("All dependencies available!")
    print()
    
    # Menu
    while True:
        print("\n" + "=" * 80)
        print("MENU")
        print("=" * 80)
        print()
        print("1. Demo: Automatic metric discovery for multiple projects")
        print("2. Demo: Manual metric discovery for specific domain")
        print("3. Exit")
        print()
        
        choice = input("Select option (1-3): ").strip()
        
        if choice == "1":
            demo_metric_discovery()
        elif choice == "2":
            demo_manual_discovery()
        elif choice == "3":
            print("\nGoodbye!")
            break
        else:
            print("\nInvalid choice. Please select 1-3.")


if __name__ == "__main__":
    main()
