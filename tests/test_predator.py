"""
Tests for Predator Agent (Adversarial Test Generation).

Tests the agent's ability to generate adversarial tests from PRD
without seeing the implementation code.
"""

import pytest
from pathlib import Path
import tempfile
import shutil

from shinka.agents import PredatorAgent, PredatorResult, TestSuite


# Sample PRD for testing
SAMPLE_PRD = """
# Product Requirements Document

## 1. Project Overview
Create a Python library for mathematical operations.

## 2. Functional Requirements

### Core Features
- [ ] Addition and subtraction
- [ ] Multiplication and division
- [ ] Power and square root
- [ ] Input validation
- [ ] Error handling

### Quality Requirements
- [ ] Handle division by zero
- [ ] Handle negative numbers in sqrt
- [ ] Handle invalid inputs
- [ ] Code coverage > 80%
"""


class TestPredatorResult:
    """Test PredatorResult dataclass."""
    
    def test_predator_result_init(self):
        """Test PredatorResult initialization."""
        result = PredatorResult(
            success=True,
            total_tests=10,
            coverage_target=0.8
        )
        
        assert result.success is True
        assert result.total_tests == 10
        assert result.coverage_target == 0.8
        assert result.test_suites == []
        assert result.error_message is None
    
    def test_predator_result_with_error(self):
        """Test PredatorResult with error."""
        result = PredatorResult(
            success=False,
            error_message="Test generation failed"
        )
        
        assert result.success is False
        assert result.error_message == "Test generation failed"
        assert result.total_tests == 0


class TestTestSuite:
    """Test TestSuite dataclass."""
    
    def test_test_suite_init(self):
        """Test TestSuite initialization."""
        suite = TestSuite(
            name="unit_tests",
            description="Unit test suite",
            test_code="def test_example(): pass",
            test_type="unit",
            language="python",
            framework="pytest"
        )
        
        assert suite.name == "unit_tests"
        assert suite.test_type == "unit"
        assert suite.language == "python"
        assert suite.framework == "pytest"
        assert suite.expected_coverage == 0.0
    
    def test_test_suite_with_coverage(self):
        """Test TestSuite with coverage target."""
        suite = TestSuite(
            name="integration_tests",
            description="Integration tests",
            test_code="# tests",
            test_type="integration",
            language="python",
            framework="pytest",
            expected_coverage=0.85
        )
        
        assert suite.expected_coverage == 0.85


class TestPredatorAgent:
    """Test PredatorAgent functionality."""
    
    def test_agent_init(self):
        """Test agent initialization."""
        agent = PredatorAgent(verbose=False)
        
        assert agent.llm_client is None
        assert agent.verbose is False
    
    def test_agent_init_with_llm(self):
        """Test agent initialization with LLM client."""
        mock_llm = object()
        agent = PredatorAgent(llm_client=mock_llm, verbose=True)
        
        assert agent.llm_client is mock_llm
        assert agent.verbose is True
    
    def test_generate_tests_basic(self):
        """Test basic test generation."""
        agent = PredatorAgent(verbose=False)
        
        result = agent.generate_tests(
            prd=SAMPLE_PRD,
            target_language="python",
            test_types=["unit"]
        )
        
        assert result.success is True
        assert len(result.test_suites) == 1
        assert result.total_tests > 0
        assert result.coverage_target == 0.8
    
    def test_generate_tests_multiple_types(self):
        """Test generating multiple test types."""
        agent = PredatorAgent(verbose=False)
        
        result = agent.generate_tests(
            prd=SAMPLE_PRD,
            target_language="python",
            test_types=["unit", "integration", "e2e"]
        )
        
        assert result.success is True
        assert len(result.test_suites) == 3
        
        suite_types = [s.test_type for s in result.test_suites]
        assert "unit" in suite_types
        assert "integration" in suite_types
        assert "e2e" in suite_types
    
    def test_generate_tests_custom_coverage(self):
        """Test with custom coverage target."""
        agent = PredatorAgent(verbose=False)
        
        result = agent.generate_tests(
            prd=SAMPLE_PRD,
            target_language="python",
            coverage_target=0.9
        )
        
        assert result.success is True
        assert result.coverage_target == 0.9
    
    def test_parse_prd_requirements(self):
        """Test PRD requirement parsing."""
        agent = PredatorAgent(verbose=False)
        
        requirements = agent._parse_prd_requirements(SAMPLE_PRD)
        
        assert len(requirements) > 0
        assert all("text" in req for req in requirements)
        assert all("type" in req for req in requirements)
    
    def test_parse_prd_empty(self):
        """Test parsing empty PRD."""
        agent = PredatorAgent(verbose=False)
        
        requirements = agent._parse_prd_requirements("")
        
        # Should return generic requirements
        assert len(requirements) > 0
        assert any("core functionality" in req["text"].lower() for req in requirements)
    
    def test_identify_edge_cases_python(self):
        """Test edge case identification for Python."""
        agent = PredatorAgent(verbose=False)
        
        edge_cases = agent._identify_edge_cases([], "python")
        
        assert len(edge_cases) > 0
        assert any("null" in case["case"].lower() for case in edge_cases)
        assert any("empty" in case["case"].lower() for case in edge_cases)
        assert any("boundary" in case["category"] for case in edge_cases)
    
    def test_identify_edge_cases_javascript(self):
        """Test edge case identification for JavaScript."""
        agent = PredatorAgent(verbose=False)
        
        edge_cases = agent._identify_edge_cases([], "javascript")
        
        assert len(edge_cases) > 0
        # Should have common edge cases
        assert any("null" in case["case"].lower() for case in edge_cases)
    
    def test_get_test_framework_python(self):
        """Test framework selection for Python."""
        agent = PredatorAgent(verbose=False)
        
        framework = agent._get_test_framework("python")
        
        assert framework == "pytest"
    
    def test_get_test_framework_javascript(self):
        """Test framework selection for JavaScript."""
        agent = PredatorAgent(verbose=False)
        
        framework = agent._get_test_framework("javascript")
        
        assert framework == "jest"
    
    def test_get_test_framework_unknown(self):
        """Test framework selection for unknown language."""
        agent = PredatorAgent(verbose=False)
        
        framework = agent._get_test_framework("unknown")
        
        assert framework == "unittest"
    
    def test_generate_python_unit_tests(self):
        """Test Python unit test generation."""
        agent = PredatorAgent(verbose=False)
        
        requirements = [
            {"text": "Implement addition", "type": "functional", "priority": "high"},
            {"text": "Handle errors", "type": "functional", "priority": "high"}
        ]
        edge_cases = [
            {"category": "input", "case": "null input", "severity": "high"},
            {"category": "input", "case": "empty input", "severity": "high"}
        ]
        
        test_code = agent._generate_python_unit_tests(requirements, edge_cases)
        
        assert "import pytest" in test_code
        assert "def test_" in test_code
        assert "assert" in test_code
        assert test_code.count("def test_") > 0
    
    def test_generate_js_unit_tests(self):
        """Test JavaScript unit test generation."""
        agent = PredatorAgent(verbose=False)
        
        requirements = [
            {"text": "Implement feature", "type": "functional", "priority": "high"}
        ]
        edge_cases = [
            {"category": "input", "case": "null input", "severity": "high"}
        ]
        
        test_code = agent._generate_js_unit_tests(requirements, edge_cases)
        
        assert "describe(" in test_code
        assert "test(" in test_code
        assert "expect(" in test_code
    
    def test_count_tests_python(self):
        """Test counting tests in Python suite."""
        agent = PredatorAgent(verbose=False)
        
        suite = TestSuite(
            name="test",
            description="test",
            test_code="def test_one(): pass\ndef test_two(): pass\ndef test_three(): pass",
            test_type="unit",
            language="python",
            framework="pytest"
        )
        
        count = agent._count_tests_in_suite(suite)
        
        assert count == 3
    
    def test_count_tests_javascript(self):
        """Test counting tests in JavaScript suite."""
        agent = PredatorAgent(verbose=False)
        
        suite = TestSuite(
            name="test",
            description="test",
            test_code="test('one', () => {}); test('two', () => {});",
            test_type="unit",
            language="javascript",
            framework="jest"
        )
        
        count = agent._count_tests_in_suite(suite)
        
        assert count == 2
    
    def test_save_test_suite_python(self):
        """Test saving Python test suite."""
        agent = PredatorAgent(verbose=False)
        
        suite = TestSuite(
            name="unit_test_suite",
            description="Unit tests",
            test_code="def test_example(): pass",
            test_type="unit",
            language="python",
            framework="pytest"
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = agent.save_test_suite(suite, tmpdir)
            
            assert test_file.exists()
            assert test_file.suffix == ".py"
            assert test_file.name == "unit_test_suite.py"
            
            content = test_file.read_text()
            assert "def test_example(): pass" in content
    
    def test_save_test_suite_javascript(self):
        """Test saving JavaScript test suite."""
        agent = PredatorAgent(verbose=False)
        
        suite = TestSuite(
            name="integration_tests",
            description="Integration tests",
            test_code="test('example', () => {});",
            test_type="integration",
            language="javascript",
            framework="jest"
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = agent.save_test_suite(suite, tmpdir)
            
            assert test_file.exists()
            assert test_file.suffix == ".js"
            assert test_file.name == "integration_tests.js"
    
    def test_save_test_suite_creates_directory(self):
        """Test that save_test_suite creates output directory."""
        agent = PredatorAgent(verbose=False)
        
        suite = TestSuite(
            name="test",
            description="test",
            test_code="# test",
            test_type="unit",
            language="python",
            framework="pytest"
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "nested" / "dir"
            test_file = agent.save_test_suite(suite, str(output_dir))
            
            assert output_dir.exists()
            assert test_file.exists()
    
    def test_generation_log(self):
        """Test that generation log is populated."""
        agent = PredatorAgent(verbose=False)
        
        result = agent.generate_tests(
            prd=SAMPLE_PRD,
            target_language="python"
        )
        
        assert result.generation_log is not None
        assert len(result.generation_log) > 0
        assert "requirements" in result.generation_log.lower()
    
    def test_metadata_population(self):
        """Test that metadata is populated."""
        agent = PredatorAgent(verbose=False)
        
        result = agent.generate_tests(
            prd=SAMPLE_PRD,
            target_language="python",
            test_types=["unit", "integration"]
        )
        
        assert "test_types" in result.metadata
        assert "language" in result.metadata
        assert result.metadata["test_types"] == ["unit", "integration"]
        assert result.metadata["language"] == "python"
    
    def test_javascript_test_generation(self):
        """Test full JavaScript test generation."""
        agent = PredatorAgent(verbose=False)
        
        result = agent.generate_tests(
            prd=SAMPLE_PRD,
            target_language="javascript",
            test_types=["unit"]
        )
        
        assert result.success is True
        assert len(result.test_suites) == 1
        
        suite = result.test_suites[0]
        assert suite.language == "javascript"
        assert suite.framework == "jest"
        assert "describe(" in suite.test_code
    
    def test_error_handling(self):
        """Test error handling in test generation."""
        agent = PredatorAgent(verbose=False)
        
        # This should not raise an exception
        result = agent.generate_tests(
            prd="",
            target_language="python"
        )
        
        # Should succeed with generic tests
        assert result.success is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
