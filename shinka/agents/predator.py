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
        coverage_target: float = 0.8
    ) -> PredatorResult:
        """Generate adversarial test suite based on PRD."""
        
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
            
            total_tests = sum(
                self._count_tests_in_suite(suite) for suite in test_suites
            )
            
            return PredatorResult(
                success=True,
                test_suites=test_suites,
                total_tests=total_tests,
                coverage_target=coverage_target,
                generation_log="\n".join(generation_log),
                metadata={"test_types": test_types, "language": target_language}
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
        """Generate unit tests."""
        
        if language.lower() == "python":
            return self._generate_python_unit_tests(requirements, edge_cases)
        elif language.lower() in ["javascript", "typescript"]:
            return self._generate_js_unit_tests(requirements, edge_cases)
        else:
            return f"// Unit tests for {language}\n// TODO: Implement tests\n"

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
            lines.append("    assert True  # TODO: Implement")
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
                lines.append("    assert True  # TODO: Implement")
            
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
            lines.append(f"  test('Requirement {i+1}', () => {{")
            lines.append("    expect(true).toBe(true); // TODO")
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
                lines.append("    expect(true).toBe(true); // TODO")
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
