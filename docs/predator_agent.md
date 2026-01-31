# Predator Agent Documentation

## Overview

The **Predator Agent** is an adversarial testing component of Evo-Software-Factory that generates comprehensive test suites based solely on Product Requirements Documents (PRDs). The key principle is that the Predator **NEVER sees the implementation code** - it only knows the requirements and tries to break them.

This creates true adversarial testing where:
- The Predator tries to find weaknesses and edge cases
- The Developer must handle all identified scenarios
- Evolution favors robust, well-tested implementations

## Key Features

- **PRD-Based Test Generation**: Generates tests from requirements without seeing code
- **Multiple Test Types**: Supports unit, integration, E2E, and security tests
- **Multi-Language Support**: Python, JavaScript/TypeScript, and extensible to others
- **Edge Case Identification**: Automatically identifies common vulnerabilities
- **Framework-Aware**: Generates tests using appropriate frameworks (pytest, jest, etc.)
- **Adversarial Mindset**: Focuses on breaking the implementation

## Installation

The Predator Agent is included in the Shinka package:

```bash
pip install -e .
```

No additional dependencies required for basic functionality.

## Quick Start

### Basic Usage

```python
from shinka.agents import PredatorAgent

# Initialize agent
agent = PredatorAgent(verbose=True)

# Generate tests from PRD
result = agent.generate_tests(
    prd=prd_content,
    target_language="python",
    test_types=["unit"],
    coverage_target=0.8
)

if result.success:
    print(f"Generated {result.total_tests} tests")
    
    # Save test suites
    for suite in result.test_suites:
        agent.save_test_suite(suite, "./tests")
```

### With Multiple Test Types

```python
result = agent.generate_tests(
    prd=prd_content,
    target_language="python",
    test_types=["unit", "integration", "e2e", "security"],
    coverage_target=0.85
)
```

### JavaScript Tests

```python
result = agent.generate_tests(
    prd=prd_content,
    target_language="javascript",
    test_types=["unit"],
    coverage_target=0.8
)
```

## API Reference

### PredatorAgent

Main class for adversarial test generation.

#### Constructor

```python
PredatorAgent(llm_client=None, verbose: bool = True)
```

**Parameters:**
- `llm_client` (optional): LLM client for enhanced test generation
- `verbose` (bool): Enable logging output

#### Methods

##### generate_tests()

```python
generate_tests(
    prd: str,
    target_language: str = "python",
    test_types: Optional[List[str]] = None,
    coverage_target: float = 0.8
) -> PredatorResult
```

Generate adversarial test suite based on PRD.

**Parameters:**
- `prd` (str): Product Requirements Document content
- `target_language` (str): Target programming language ("python", "javascript", etc.)
- `test_types` (List[str]): Types of tests to generate (["unit"], ["integration"], etc.)
- `coverage_target` (float): Target code coverage (0.0 to 1.0)

**Returns:**
- `PredatorResult`: Result object containing test suites and metadata

##### save_test_suite()

```python
save_test_suite(suite: TestSuite, output_dir: str) -> Path
```

Save a test suite to file.

**Parameters:**
- `suite` (TestSuite): Test suite to save
- `output_dir` (str): Output directory path

**Returns:**
- `Path`: Path to saved test file

### PredatorResult

Result from predator agent execution.

**Attributes:**
- `success` (bool): Whether test generation succeeded
- `test_suites` (List[TestSuite]): Generated test suites
- `total_tests` (int): Total number of tests generated
- `coverage_target` (float): Target coverage
- `error_message` (Optional[str]): Error message if failed
- `generation_log` (Optional[str]): Log of generation process
- `metadata` (Dict[str, Any]): Additional metadata

### TestSuite

Represents a generated test suite.

**Attributes:**
- `name` (str): Suite name
- `description` (str): Suite description
- `test_code` (str): Generated test code
- `test_type` (str): Type of tests ("unit", "integration", "e2e", "security")
- `language` (str): Programming language
- `framework` (str): Test framework ("pytest", "jest", etc.)
- `expected_coverage` (float): Expected coverage for this suite
- `metadata` (Dict[str, Any]): Additional metadata

## Supported Languages

### Python
- **Framework**: pytest
- **Features**: Full support with edge case detection
- **Edge Cases**: None/null inputs, empty inputs, type errors, duck typing issues

### JavaScript/TypeScript
- **Framework**: jest
- **Features**: Full support for modern JS testing
- **Edge Cases**: null/undefined, type coercion, async issues

### Extensible
- Easy to add new languages by implementing test generation methods
- Framework detection is automatic

## Test Types

### Unit Tests
- Test individual functions and methods
- Focus on edge cases and boundary conditions
- High coverage target (80%+)

### Integration Tests
- Test component interactions
- Verify data flow between modules
- Medium coverage target (60%+)

### End-to-End (E2E) Tests
- Test complete user workflows
- Verify system behavior
- Lower coverage target (40%+)

### Security Tests
- Test for common vulnerabilities
- Input validation and sanitization
- Authentication and authorization

## Edge Case Detection

The Predator automatically identifies common edge cases:

### Input Edge Cases
- Null/None inputs
- Empty inputs (empty strings, empty arrays)
- Very large inputs (stress testing)
- Invalid type inputs

### Boundary Edge Cases
- Minimum boundary values
- Maximum boundary values
- Off-by-one errors

### Error Handling
- Exception handling
- Error recovery
- Graceful degradation

### Language-Specific
- **Python**: Duck typing issues, unicode handling
- **JavaScript**: Type coercion, undefined vs null
- **Rust**: Ownership and borrowing edge cases

## Integration with Evolution

### Workflow

```python
from shinka.agents import ResearchAgent, OpenHandsDeveloper, PredatorAgent
from shinka.core.runner import EvolutionRunner

# 1. Research: Generate PRD
research_agent = ResearchAgent()
research_result = research_agent.research_project(
    project_idea="Build a calculator library"
)

# 2. Develop: Implement features
developer = OpenHandsDeveloper()
dev_result = developer.execute(
    repo_path="./project",
    task_description="Implement features from PRD",
    context=research_result.prd
)

# 3. Attack: Generate adversarial tests
predator = PredatorAgent()
test_result = predator.generate_tests(
    prd=research_result.prd,
    target_language="python",
    test_types=["unit", "integration"]
)

# 4. Evaluate: Run tests
for suite in test_result.test_suites:
    predator.save_test_suite(suite, "./project/tests")

# Run tests and measure fitness
# Fitness = % tests passing * complexity
```

### Evolution Loop

```
Generation N:
  ├─ Developer implements features
  ├─ Predator generates tests (from PRD only!)
  ├─ Tests run → Fitness score
  └─ Best individuals survive

Generation N+1:
  ├─ Mutate: Developer improves code
  ├─ Predator generates NEW tests (same PRD)
  ├─ Tests run → New fitness score
  └─ Evolution continues...
```

## Examples

### Example 1: Basic Math Library

```python
PRD = """
# Math Library PRD

## Functional Requirements
- [ ] Addition and subtraction
- [ ] Multiplication and division
- [ ] Handle division by zero
- [ ] Support negative numbers
"""

agent = PredatorAgent()
result = agent.generate_tests(prd=PRD, target_language="python")

# Generated tests will include:
# - test_addition()
# - test_subtraction()
# - test_division_by_zero()  # Edge case!
# - test_negative_numbers()  # Edge case!
```

### Example 2: Web API

```python
PRD = """
# Task Management API PRD

## Functional Requirements
- [ ] Create, read, update, delete tasks
- [ ] User authentication with JWT
- [ ] Input validation
- [ ] Rate limiting
"""

agent = PredatorAgent()
result = agent.generate_tests(
    prd=PRD,
    target_language="python",
    test_types=["unit", "integration", "security"]
)

# Generated tests will include:
# - test_create_task()
# - test_invalid_jwt()  # Security!
# - test_sql_injection()  # Security!
# - test_rate_limiting()  # Integration!
```

### Example 3: From File

```python
# Load PRD from file
with open("PRD.md", "r") as f:
    prd_content = f.read()

agent = PredatorAgent()
result = agent.generate_tests(
    prd=prd_content,
    target_language="python",
    test_types=["unit", "integration"],
    coverage_target=0.85
)

# Save all test suites
for suite in result.test_suites:
    test_file = agent.save_test_suite(suite, "./tests")
    print(f"Saved: {test_file}")
```

## Best Practices

### 1. Write Clear PRDs
- Be specific about requirements
- Include edge cases in requirements
- Specify error handling expectations

### 2. Use Multiple Test Types
- Start with unit tests for core functionality
- Add integration tests for component interactions
- Include security tests for user-facing features

### 3. Iterate on Coverage
- Start with 80% coverage target
- Increase for critical components
- Balance coverage with test quality

### 4. Review Generated Tests
- Generated tests are templates
- Add specific assertions
- Customize for your use case

### 5. Combine with Manual Tests
- Use Predator for comprehensive coverage
- Add manual tests for complex scenarios
- Keep both in your test suite

## Troubleshooting

### Issue: No Requirements Found

**Problem**: PRD doesn't contain recognizable requirements.

**Solution**: Ensure PRD has sections like "Functional Requirements" with checkbox items:
```markdown
## Functional Requirements
- [ ] Feature 1
- [ ] Feature 2
```

### Issue: Tests Too Generic

**Problem**: Generated tests have many TODOs.

**Solution**: 
1. Provide more detailed PRD
2. Use LLM-powered mode (pass `llm_client`)
3. Manually refine generated tests

### Issue: Wrong Test Framework

**Problem**: Tests generated for wrong framework.

**Solution**: Check `target_language` parameter matches your project.

## Future Enhancements

Planned features for future versions:

1. **LLM-Powered Generation**: More sophisticated test generation using LLMs
2. **Property-Based Testing**: Generate property tests (Hypothesis, fast-check)
3. **Mutation Testing**: Verify test quality through mutation testing
4. **Coverage Analysis**: Integrate with coverage tools
5. **Test Prioritization**: Rank tests by importance
6. **Continuous Evolution**: Tests evolve alongside code

## Contributing

To add support for a new language:

1. Add framework mapping in `_get_test_framework()`
2. Implement `_generate_<language>_unit_tests()`
3. Add language-specific edge cases in `_identify_edge_cases()`
4. Update tests and documentation

## See Also

- [Research Agent Documentation](./researcher_agent.md)
- [Developer Agent Documentation](./project_mode.md)
- [Project Mode Guide](./project_mode.md)
- [Getting Started](./getting_started.md)

## License

Part of the Shinka/Evo-Software-Factory project.
