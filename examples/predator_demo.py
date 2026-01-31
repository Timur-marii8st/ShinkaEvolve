"""
Demo: Predator Agent for Adversarial Test Generation

This example demonstrates how to use the Predator Agent to:
1. Read a PRD (Product Requirements Document)
2. Generate adversarial tests WITHOUT seeing the code
3. Create comprehensive test suites
4. Find edge cases and vulnerabilities
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shinka.agents import PredatorAgent


# Sample PRD for demonstration
SAMPLE_PRD = """
# Product Requirements Document (PRD)

## 1. Project Overview

Create a Python library for calculating mathematical operations.
The library should support basic arithmetic and advanced functions.

## 2. Objectives

- Implement core mathematical operations
- Ensure accuracy and performance
- Handle edge cases gracefully
- Provide clear error messages

## 3. Functional Requirements

### Core Features
- [ ] Addition, subtraction, multiplication, division
- [ ] Power and square root operations
- [ ] Trigonometric functions (sin, cos, tan)
- [ ] Logarithmic functions
- [ ] Input validation

### Quality Requirements
- [ ] Code coverage > 80%
- [ ] All tests passing
- [ ] Handle division by zero
- [ ] Handle negative numbers in sqrt
- [ ] Handle invalid inputs

## 4. Success Criteria

The project will be considered successful when:
1. All functional requirements are implemented
2. Test coverage exceeds 80%
3. All edge cases are handled
4. Performance is acceptable (< 1ms per operation)
"""


def demo_basic_test_generation():
    """Demonstrate basic test generation."""
    print("\n" + "="*80)
    print("DEMO 1: Basic Test Generation")
    print("="*80 + "\n")
    
    # Initialize predator agent
    agent = PredatorAgent(verbose=True)
    
    # Generate tests from PRD
    result = agent.generate_tests(
        prd=SAMPLE_PRD,
        target_language="python",
        test_types=["unit"],
        coverage_target=0.8
    )
    
    if result.success:
        print("\n✅ Test generation successful!\n")
        
        print(f"📊 Generated {len(result.test_suites)} test suite(s)")
        print(f"📝 Total tests: {result.total_tests}")
        print(f"🎯 Coverage target: {result.coverage_target * 100}%")
        
        for suite in result.test_suites:
            print(f"\n📦 Test Suite: {suite.name}")
            print(f"   Type: {suite.test_type}")
            print(f"   Framework: {suite.framework}")
            print(f"   Expected coverage: {suite.expected_coverage * 100}%")
            
            # Show preview of test code
            lines = suite.test_code.split("\n")
            print(f"\n   Preview (first 20 lines):")
            print("   " + "-" * 70)
            for line in lines[:20]:
                print(f"   {line}")
            print("   " + "-" * 70)
            print(f"   ... ({len(lines)} total lines)")
        
        # Save test suites
        output_dir = Path("./test_output")
        for suite in result.test_suites:
            test_file = agent.save_test_suite(suite, str(output_dir))
            print(f"\n💾 Saved: {test_file}")
    
    else:
        print(f"\n❌ Test generation failed: {result.error_message}")


def demo_multiple_test_types():
    """Demonstrate generating multiple test types."""
    print("\n" + "="*80)
    print("DEMO 2: Multiple Test Types")
    print("="*80 + "\n")
    
    agent = PredatorAgent(verbose=True)
    
    # Generate multiple test types
    result = agent.generate_tests(
        prd=SAMPLE_PRD,
        target_language="python",
        test_types=["unit", "integration", "e2e", "security"],
        coverage_target=0.85
    )
    
    if result.success:
        print("\n✅ Generated multiple test types!\n")
        
        for suite in result.test_suites:
            test_count = agent._count_tests_in_suite(suite)
            print(f"📦 {suite.test_type.upper()} Tests:")
            print(f"   Suite: {suite.name}")
            print(f"   Tests: ~{test_count}")
            print(f"   Framework: {suite.framework}")
            print()
        
        # Save all suites
        output_dir = Path("./test_output/multi_type")
        for suite in result.test_suites:
            agent.save_test_suite(suite, str(output_dir))
        
        print(f"💾 All test suites saved to: {output_dir}")


def demo_javascript_tests():
    """Demonstrate JavaScript test generation."""
    print("\n" + "="*80)
    print("DEMO 3: JavaScript Test Generation")
    print("="*80 + "\n")
    
    agent = PredatorAgent(verbose=True)
    
    js_prd = """
# Product Requirements Document

## Functional Requirements

- [ ] Implement user authentication
- [ ] Handle JWT tokens
- [ ] Validate email addresses
- [ ] Hash passwords securely
- [ ] Rate limiting for API calls

## Edge Cases

- Handle null/undefined inputs
- Handle malformed JWT tokens
- Handle SQL injection attempts
- Handle XSS attacks
"""
    
    result = agent.generate_tests(
        prd=js_prd,
        target_language="javascript",
        test_types=["unit", "security"],
        coverage_target=0.8
    )
    
    if result.success:
        print("\n✅ JavaScript tests generated!\n")
        
        for suite in result.test_suites:
            print(f"📦 {suite.name}")
            print(f"   Language: {suite.language}")
            print(f"   Framework: {suite.framework}")
            
            # Show preview
            lines = suite.test_code.split("\n")
            print(f"\n   Preview:")
            print("   " + "-" * 70)
            for line in lines[:15]:
                print(f"   {line}")
            print("   " + "-" * 70)
            print()
        
        # Save
        output_dir = Path("./test_output/javascript")
        for suite in result.test_suites:
            agent.save_test_suite(suite, str(output_dir))
        
        print(f"💾 Saved to: {output_dir}")


def demo_from_file():
    """Demonstrate loading PRD from file."""
    print("\n" + "="*80)
    print("DEMO 4: Load PRD from File")
    print("="*80 + "\n")
    
    # Check if we have a PRD file from researcher demo
    prd_file = Path("./research_output/validation_library_PRD.md")
    
    if prd_file.exists():
        print(f"📄 Loading PRD from: {prd_file}")
        prd_content = prd_file.read_text(encoding="utf-8")
        
        agent = PredatorAgent(verbose=True)
        
        result = agent.generate_tests(
            prd=prd_content,
            target_language="python",
            test_types=["unit", "integration"],
            coverage_target=0.85
        )
        
        if result.success:
            print("\n✅ Tests generated from file PRD!\n")
            
            print(f"📊 Statistics:")
            print(f"   Test suites: {len(result.test_suites)}")
            print(f"   Total tests: {result.total_tests}")
            print(f"   Coverage target: {result.coverage_target * 100}%")
            
            # Save
            output_dir = Path("./test_output/from_file")
            for suite in result.test_suites:
                test_file = agent.save_test_suite(suite, str(output_dir))
                print(f"   💾 {test_file.name}")
    else:
        print(f"⚠️  PRD file not found: {prd_file}")
        print("   Run researcher_demo.py first to generate a PRD.")
        print("\n   Using sample PRD instead...")
        demo_basic_test_generation()


def main():
    """Main entry point."""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                    Predator Agent Demo                                       ║
║                    Adversarial Test Generation                               ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

This demo shows how to use the Predator Agent to:
- Generate adversarial tests from PRD
- Create comprehensive test suites
- Find edge cases and vulnerabilities
- Generate tests for multiple languages

KEY PRINCIPLE: The Predator NEVER sees the implementation code!
It only knows the requirements and tries to break them.

This creates true adversarial testing where:
- Predator tries to find weaknesses
- Developer must handle all edge cases
- Evolution favors robust implementations
""")
    
    print("\nSelect a demo:")
    print("1. Basic Test Generation (Python)")
    print("2. Multiple Test Types (Unit, Integration, E2E, Security)")
    print("3. JavaScript Test Generation")
    print("4. Load PRD from File")
    print("5. All Demos")
    print("6. Exit")
    
    choice = input("\nEnter choice (1-6): ").strip()
    
    if choice == "1":
        demo_basic_test_generation()
    elif choice == "2":
        demo_multiple_test_types()
    elif choice == "3":
        demo_javascript_tests()
    elif choice == "4":
        demo_from_file()
    elif choice == "5":
        demo_basic_test_generation()
        demo_multiple_test_types()
        demo_javascript_tests()
        demo_from_file()
    elif choice == "6":
        print("\nGoodbye!")
        return
    else:
        print("\nInvalid choice. Running basic demo...")
        demo_basic_test_generation()
    
    print("\n" + "="*80)
    print("Demo completed! Check ./test_output/ for generated tests.")
    print("="*80 + "\n")


if __name__ == "__main__":
    main()
