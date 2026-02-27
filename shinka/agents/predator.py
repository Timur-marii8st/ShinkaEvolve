"""
Predator Agent for Evo-Software-Factory.

Generates adversarial tests based on PRD (without seeing the code).
"""

import logging
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class TestSuite:
    """Represents a generated test suite."""

    __test__ = False  # Prevent pytest from collecting this dataclass as a test class

    name: str
    description: str
    test_code: str
    test_type: str  # "unit", "integration", "e2e", "security"
    language: str
    framework: str
    expected_coverage: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PredatorResult:
    """Result from predator agent execution."""
    
    success: bool
    test_suites: List[TestSuite] = field(default_factory=list)
    total_tests: int = 0
    coverage_target: float = 0.8
    error_message: Optional[str] = None
    generation_log: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class PredatorAgent:
    """
    Predator agent that generates adversarial tests.
    
    Key principle: NEVER sees the implementation code.
    Only knows requirements from PRD.
    """

    def __init__(self, llm_client=None, verbose: bool = True):
        """Initialize the predator agent."""
        self.llm_client = llm_client
        self.verbose = verbose
        
        if self.verbose:
            logger.info("Predator agent initialized")

    def generate_tests(
        self,
        prd: str,
        target_language: str = "python",
        test_types: Optional[List[str]] = None,
        coverage_target: float = 0.8,
        quality_contract: Optional[Dict[str, Any]] = None
    ) -> PredatorResult:
        """
        Generate adversarial test suite based on PRD.
        
        Args:
            prd: Product Requirements Document
            target_language: Target programming language
            test_types: Types of tests to generate
            coverage_target: Target code coverage
            quality_contract: Quality metrics contract from Architect Agent
        
        Returns:
            PredatorResult with generated test suites
        """
        
        if self.verbose:
            logger.info("Generating adversarial tests from PRD...")
        
        if test_types is None:
            test_types = ["unit"]
        
        generation_log = []
        test_suites = []
        
        try:
            # Parse PRD
            requirements = self._parse_prd_requirements(prd)
            generation_log.append(f"Extracted {len(requirements)} requirements")
            
            # Identify edge cases
            edge_cases = self._identify_edge_cases(requirements, target_language)
            generation_log.append(f"Identified {len(edge_cases)} edge cases")
            
            # Generate test suites
            for test_type in test_types:
                suite = self._generate_test_suite(
                    requirements, edge_cases, test_type, target_language
                )
                test_suites.append(suite)
                generation_log.append(f"Generated {test_type} suite")
            
            # Generate quality metrics tests if contract provided
            if quality_contract:
                metrics_suite = self._generate_metrics_tests(
                    quality_contract, target_language
                )
                if metrics_suite:
                    test_suites.append(metrics_suite)
                    generation_log.append("Generated quality metrics tests")
            
            total_tests = sum(
                self._count_tests_in_suite(suite) for suite in test_suites
            )
            
            return PredatorResult(
                success=True,
                test_suites=test_suites,
                total_tests=total_tests,
                coverage_target=coverage_target,
                generation_log="\n".join(generation_log),
                metadata={
                    "test_types": test_types,
                    "language": target_language,
                    "has_metrics": quality_contract is not None
                }
            )
            
        except Exception as e:
            logger.error(f"Test generation failed: {e}")
            return PredatorResult(
                success=False,
                error_message=str(e),
                generation_log="\n".join(generation_log)
            )

    def _parse_prd_requirements(self, prd: str) -> List[Dict[str, Any]]:
        """Parse PRD to extract testable requirements."""
        requirements = []
        lines = prd.split("\n")
        in_requirements = False
        
        for line in lines:
            if "functional requirement" in line.lower() or "core feature" in line.lower():
                in_requirements = True
                continue
            
            if in_requirements and line.startswith("##"):
                in_requirements = False
            
            if in_requirements:
                if line.strip().startswith("- [ ]") or line.strip().startswith("- [x]"):
                    req_text = line.strip()[5:].strip()
                    if req_text:
                        requirements.append({
                            "text": req_text,
                            "type": "functional",
                            "priority": "high"
                        })
        
        if not requirements:
            requirements = [
                {"text": "Implement core functionality", "type": "generic", "priority": "high"},
                {"text": "Handle errors gracefully", "type": "generic", "priority": "high"},
                {"text": "Validate inputs", "type": "generic", "priority": "medium"}
            ]
        
        return requirements

    def _identify_edge_cases(
        self, requirements: List[Dict[str, Any]], target_language: str
    ) -> List[Dict[str, Any]]:
        """Identify edge cases and vulnerabilities."""
        edge_cases = [
            {"category": "input", "case": "null/None input", "severity": "high"},
            {"category": "input", "case": "empty input", "severity": "high"},
            {"category": "input", "case": "very large input", "severity": "medium"},
            {"category": "boundary", "case": "minimum boundary", "severity": "high"},
            {"category": "boundary", "case": "maximum boundary", "severity": "high"},
            {"category": "type", "case": "wrong type", "severity": "high"},
            {"category": "error", "case": "exception handling", "severity": "high"}
        ]
        
        if target_language.lower() == "python":
            edge_cases.extend([
                {"category": "type", "case": "duck typing issues", "severity": "medium"},
                {"category": "encoding", "case": "unicode strings", "severity": "medium"}
            ])
        
        return edge_cases

    def _generate_test_suite(
        self,
        requirements: List[Dict[str, Any]],
        edge_cases: List[Dict[str, Any]],
        test_type: str,
        target_language: str
    ) -> TestSuite:
        """Generate a test suite."""
        framework = self._get_test_framework(target_language)
        
        if test_type == "unit":
            test_code = self._generate_unit_tests(
                requirements, edge_cases, target_language, framework
            )
        else:
            test_code = f"# {test_type.upper()} Tests\n# TODO: Implement {test_type} tests\n"
        
        return TestSuite(
            name=f"{test_type}_test_suite",
            description=f"Adversarial {test_type} tests",
            test_code=test_code,
            test_type=test_type,
            language=target_language,
            framework=framework,
            expected_coverage=0.8 if test_type == "unit" else 0.6
        )

    def _get_test_framework(self, language: str) -> str:
        """Get test framework for language."""
        frameworks = {
            "python": "pytest",
            "javascript": "jest",
            "rust": "cargo test",
            "cpp": "gtest"
        }
        return frameworks.get(language.lower(), "unittest")

    def _generate_unit_tests(
        self,
        requirements: List[Dict[str, Any]],
        edge_cases: List[Dict[str, Any]],
        language: str,
        framework: str
    ) -> str:
        """Generate unit tests, using LLM when available."""
        if self.llm_client:
            llm_code = self._generate_tests_via_llm(requirements, edge_cases, language, framework)
            if llm_code:
                return llm_code

        if language.lower() == "python":
            return self._generate_python_unit_tests(requirements, edge_cases)
        elif language.lower() in ["javascript", "typescript"]:
            return self._generate_js_unit_tests(requirements, edge_cases)
        else:
            return f"// Unit tests for {language}\n// No LLM available — add tests manually\n"

    def _generate_tests_via_llm(
        self,
        requirements: List[Dict[str, Any]],
        edge_cases: List[Dict[str, Any]],
        language: str,
        framework: str,
    ) -> Optional[str]:
        """Ask the LLM to write real test assertions for the given requirements."""
        req_lines = "\n".join(f"- {r['text']}" for r in requirements[:10])
        edge_lines = "\n".join(f"- {e['case']} ({e['severity']})" for e in edge_cases[:10])

        prompt = (
            f"Write {framework} unit tests in {language} for the following requirements.\n\n"
            f"Requirements:\n{req_lines}\n\n"
            f"Edge cases to cover:\n{edge_lines}\n\n"
            "Rules:\n"
            "- Every test must have a real assertion (no `assert True`).\n"
            "- Use `pytest.raises` or similar for error cases.\n"
            "- Import the module under test as `from main import *`.\n"
            "- Return ONLY the raw Python/JS code, no markdown fences.\n"
        )

        try:
            response = self.llm_client.query(prompt, max_tokens=2000, temperature=0.3)
            code = response.strip() if isinstance(response, str) else str(response)
            # Sanity check: must contain at least one test function
            if "def test_" in code or "test(" in code:
                return code
        except Exception as e:
            logger.warning(f"LLM test generation failed, falling back to stubs: {e}")

        return None

    def _generate_python_unit_tests(
        self, requirements: List[Dict[str, Any]], edge_cases: List[Dict[str, Any]]
    ) -> str:
        """Generate Python unit tests."""
        lines = [
            '''"""Adversarial Unit Tests - Generated by Predator Agent"""''',
            "",
            "import pytest",
            "from main import *",
            "",
            ""
        ]
        
        # Requirement tests
        for i, req in enumerate(requirements[:5]):
            lines.append(f"def test_requirement_{i+1}():")
            lines.append(f'''    """Test: {req["text"]}"""''')
            lines.append('    pytest.skip("Provide an LLM client to generate real assertions")')
            lines.append("")
        
        # Edge case tests
        lines.append("# Edge Case Tests")
        lines.append("")
        
        for edge_case in edge_cases[:10]:
            test_name = edge_case["case"].replace(" ", "_").replace("/", "_")
            lines.append(f"def test_edge_{test_name}():")
            lines.append(f'''    """Test: {edge_case["case"]}"""''')
            
            if "null" in edge_case["case"].lower():
                lines.append("    with pytest.raises(Exception):")
                lines.append("        result = main_function(None)")
            elif "empty" in edge_case["case"].lower():
                lines.append("    result = main_function('')")
                lines.append("    assert result is not None")
            else:
                lines.append('    pytest.skip("Provide an LLM client to generate real assertions")')

            lines.append("")

        # Stress test
        lines.append("def test_large_input():")
        lines.append('''    """Stress test with large input"""''')
        lines.append("    large_input = 'x' * 10000")
        lines.append("    result = main_function(large_input)")
        lines.append("    assert result is not None")
        
        return "\n".join(lines)

    def _generate_js_unit_tests(
        self, requirements: List[Dict[str, Any]], edge_cases: List[Dict[str, Any]]
    ) -> str:
        """Generate JavaScript unit tests."""
        lines = [
            "/** Adversarial Unit Tests - Generated by Predator Agent */",
            "",
            "const { mainFunction } = require('./main');",
            "",
            "describe('Requirements Tests', () => {"
        ]
        
        for i, req in enumerate(requirements[:5]):
            lines.append(f"  test.skip('Requirement {i+1} - provide LLM client for real assertions', () => {{")
            lines.append("  });")
        
        lines.append("});")
        lines.append("")
        lines.append("describe('Edge Cases', () => {")
        
        for edge_case in edge_cases[:10]:
            case_name = edge_case["case"]
            lines.append(f"  test('{case_name}', () => {{")
            if "null" in case_name.lower():
                lines.append("    expect(() => mainFunction(null)).toThrow();")
            else:
                lines.append("    // TODO: add real assertion (provide LLM client)")
            lines.append("  });")
        
        lines.append("});")
        
        return "\n".join(lines)

    def _count_tests_in_suite(self, suite: TestSuite) -> int:
        """Count tests in suite."""
        if suite.language.lower() == "python":
            return suite.test_code.count("def test_")
        elif suite.language.lower() in ["javascript", "typescript"]:
            return suite.test_code.count("test(")
        return 0

    def save_test_suite(self, suite: TestSuite, output_dir: str) -> Path:
        """Save test suite to file."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        extensions = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts"
        }
        ext = extensions.get(suite.language.lower(), ".txt")
        
        test_file = output_path / f"{suite.name}{ext}"
        test_file.write_text(suite.test_code, encoding="utf-8")
        
        if self.verbose:
            logger.info(f"Test suite saved to: {test_file}")
        
        return test_file
    
    def _generate_metrics_tests(
        self,
        quality_contract: Dict[str, Any],
        target_language: str
    ) -> Optional[TestSuite]:
        """
        Generate tests for quality metrics.
        
        Args:
            quality_contract: Quality contract from Architect Agent
            target_language: Target programming language
        
        Returns:
            TestSuite for metrics or None
        """
        if target_language.lower() != "python":
            logger.warning(f"Metrics tests only supported for Python, not {target_language}")
            return None
        
        # Get all metrics from contract
        primary_metrics = quality_contract.get("primary_metrics", [])
        secondary_metrics = quality_contract.get("secondary_metrics", [])
        all_metrics = primary_metrics + secondary_metrics
        
        if not all_metrics:
            return None
        
        lines = [
            '''"""Quality Metrics Tests - Generated by Predator Agent"""''',
            "",
            "import pytest",
            "import numpy as np",
            "from pathlib import Path",
            "",
            "# Import metrics library",
            "try:",
            "    from shinka.metrics import get_metrics_registry",
            "    HAS_METRICS = True",
            "except ImportError:",
            "    HAS_METRICS = False",
            "",
            "",
            "# Skip all tests if metrics not available",
            "pytestmark = pytest.mark.skipif(not HAS_METRICS, reason='Metrics library not available')",
            "",
            ""
        ]
        
        # Generate test for each metric
        for metric in all_metrics:
            metric_name = metric.get("name", "unknown")
            description = metric.get("description", "")
            target = metric.get("target", "")
            category = metric.get("category", "")
            
            # Sanitize test name
            test_name = metric_name.replace("-", "_")
            
            lines.append(f"def test_metric_{test_name}():")
            lines.append(f'    """Test quality metric: {metric_name}"""')
            lines.append(f'    # Description: {description}')
            lines.append(f'    # Target: {target}')
            lines.append(f'    # Category: {category}')
            lines.append("")
            
            # Generate test based on category
            if category == "visual":
                lines.extend(self._generate_visual_metric_test(metric))
            elif category == "usability":
                lines.extend(self._generate_usability_metric_test(metric))
            elif category == "engagement":
                lines.extend(self._generate_engagement_metric_test(metric))
            elif category == "game":
                lines.extend(self._generate_game_metric_test(metric))
            else:
                lines.append(f'    pytest.skip("No test template for category \'{category}\'")')
            
            lines.append("")
            lines.append("")
        
        test_code = "\n".join(lines)
        
        return TestSuite(
            name="quality_metrics_tests",
            description="Quality metrics validation tests",
            test_code=test_code,
            test_type="metrics",
            language="python",
            framework="pytest",
            expected_coverage=1.0,
            metadata={"metrics_count": len(all_metrics)}
        )
    
    def _generate_visual_metric_test(self, metric: Dict[str, Any]) -> List[str]:
        """Generate test for visual metric."""
        metric_name = metric["name"]
        target_range = metric.get("target_range")
        
        lines = [
            "    # Visual metrics require screenshot/image",
            "    # This is a placeholder - implement actual screenshot capture",
            "    ",
            "    # Example: Capture UI screenshot",
            "    # screenshot = capture_screenshot()",
            "    # ",
            "    # registry = get_metrics_registry()",
            f"    # metric = registry.get('{metric_name}')",
            "    # result = metric.evaluate(screenshot)",
            "    # ",
            "    # assert result.passed, f'Metric {metric_name} failed: {{result.value}}'",
            "    ",
            "    # Placeholder assertion",
            "    pytest.skip('Visual metrics require UI screenshot')"
        ]
        return lines
    
    def _generate_usability_metric_test(self, metric: Dict[str, Any]) -> List[str]:
        """Generate test for usability metric."""
        metric_name = metric["name"]
        
        lines = [
            "    # Usability metrics require interaction data",
            "    registry = get_metrics_registry()",
            f"    metric = registry.get('{metric_name}')",
            "    ",
            "    # Mock interaction data",
        ]
        
        if "fitts" in metric_name:
            lines.extend([
                "    data = {",
                "        'targets': [",
                "            {'distance': 100, 'width': 50},",
                "            {'distance': 200, 'width': 40},",
                "        ]",
                "    }",
            ])
        elif "goms" in metric_name:
            lines.extend([
                "    data = {",
                "        'operators': ['M', 'P', 'K', 'K']",
                "    }",
            ])
        elif "response_time" in metric_name:
            lines.extend([
                "    data = {",
                "        'response_times': [0.1, 0.15, 0.12, 0.18]",
                "    }",
            ])
        else:
            lines.extend([
                "    data = {'time': 2.5}",
            ])
        
        lines.extend([
            "    ",
            "    result = metric.evaluate(data)",
            f"    assert result.passed, f'Metric {metric_name} failed: {{result.value}}'"
        ])
        
        return lines
    
    def _generate_engagement_metric_test(self, metric: Dict[str, Any]) -> List[str]:
        """Generate test for engagement metric."""
        metric_name = metric["name"]
        
        lines = [
            "    # Engagement metrics require usage data",
            "    registry = get_metrics_registry()",
            f"    metric = registry.get('{metric_name}')",
            "    ",
            "    # Mock engagement data",
        ]
        
        if "pes" in metric_name or "engagement" in metric_name:
            lines.extend([
                "    data = {",
                "        'adoption': 0.8,",
                "        'stickiness': 0.7,",
                "        'growth': 0.75",
                "    }",
            ])
        elif "churn" in metric_name:
            lines.extend([
                "    data = {",
                "        'churned_users': 10,",
                "        'total_users': 100",
                "    }",
            ])
        elif "session" in metric_name:
            lines.extend([
                "    data = {",
                "        'session_durations': [300, 420, 360, 480]  # seconds",
                "    }",
            ])
        else:
            lines.extend([
                "    data = {",
                "        'retained_users': 80,",
                "        'total_users': 100",
                "    }",
            ])
        
        lines.extend([
            "    ",
            "    result = metric.evaluate(data)",
            f"    assert result.passed, f'Metric {metric_name} failed: {{result.value}}'"
        ])
        
        return lines
    
    def _generate_game_metric_test(self, metric: Dict[str, Any]) -> List[str]:
        """Generate test for game metric."""
        metric_name = metric["name"]
        
        lines = [
            "    # Game metrics require gameplay data",
            "    registry = get_metrics_registry()",
            f"    metric = registry.get('{metric_name}')",
            "    ",
            "    # Mock gameplay data",
        ]
        
        if "pacing" in metric_name or "rmssd" in metric_name:
            lines.extend([
                "    data = {",
                "        'intensity_levels': [0.3, 0.7, 0.5, 0.9, 0.4, 0.8]",
                "    }",
            ])
        elif "threat" in metric_name:
            lines.extend([
                "    data = {",
                "        'threat_levels': [0.5, 0.6, 0.4, 0.7]",
                "    }",
            ])
        elif "action_density" in metric_name:
            lines.extend([
                "    data = {",
                "        'actions': 45,",
                "        'duration': 60  # 45 APM",
                "    }",
            ])
        elif "dead_zone" in metric_name:
            lines.extend([
                "    data = {",
                "        'input_timestamps': [0, 1, 2, 8, 9, 15, 16]  # gaps at 2-8, 9-15",
                "    }",
            ])
        elif "flow" in metric_name:
            lines.extend([
                "    data = {",
                "        'challenge': 0.7,",
                "        'skill': 0.65",
                "    }",
            ])
        else:
            lines.extend([
                "    data = {",
                "        'tension_levels': [0.4, 0.5, 0.3, 0.6]",
                "    }",
            ])
        
        lines.extend([
            "    ",
            "    result = metric.evaluate(data)",
            f"    assert result.passed, f'Metric {metric_name} failed: {{result.value}}'"
        ])
        
        return lines
