"""
Tests for Research Agent functionality.
"""

import pytest
from pathlib import Path
import tempfile
import shutil

from shinka.agents import ResearchAgent, ResearchResult


def test_research_result_dataclass():
    """Test ResearchResult dataclass initialization."""
    result = ResearchResult(
        success=True,
        prd="# Test PRD",
        competitors=[{"name": "Test"}],
        tech_stack={"language": "Python"},
        best_practices=["Practice 1"]
    )
    
    assert result.success is True
    assert result.prd == "# Test PRD"
    assert len(result.competitors) == 1
    assert result.tech_stack["language"] == "Python"
    assert len(result.best_practices) == 1


def test_research_result_defaults():
    """Test ResearchResult default values."""
    result = ResearchResult(success=False)
    
    assert result.success is False
    assert result.competitors == []
    assert result.tech_stack == {}
    assert result.best_practices == []
    assert result.metadata == {}


def test_research_agent_init():
    """Test ResearchAgent initialization."""
    agent = ResearchAgent(verbose=True)
    
    assert agent.verbose is True
    assert agent.llm_client is None
    assert agent.search_tool is None


def test_research_project_basic():
    """Test basic project research without LLM."""
    agent = ResearchAgent(verbose=False)
    
    result = agent.research_project(
        project_idea="Create a simple calculator library",
        target_language="python"
    )
    
    assert result.success is True
    assert result.prd is not None
    assert len(result.prd) > 100  # Should have substantial content
    assert "# Product Requirements Document" in result.prd
    assert "python" in result.prd.lower()


def test_research_project_with_constraints():
    """Test research with constraints."""
    agent = ResearchAgent(verbose=False)
    
    constraints = [
        "Must support Python 3.8+",
        "No external dependencies"
    ]
    
    result = agent.research_project(
        project_idea="Build a JSON parser",
        target_language="python",
        constraints=constraints
    )
    
    assert result.success is True
    assert "Constraints" in result.prd
    for constraint in constraints:
        assert constraint in result.prd


def test_research_project_with_domain():
    """Test research with specific domain."""
    agent = ResearchAgent(verbose=False)
    
    result = agent.research_project(
        project_idea="Create a REST API",
        target_language="python",
        domain="web"
    )
    
    assert result.success is True
    assert result.metadata["domain"] == "web"
    # Should include web-specific best practices
    web_practices = [p for p in result.best_practices if "auth" in p.lower() or "https" in p.lower()]
    assert len(web_practices) > 0


def test_search_competitors():
    """Test competitor search (mock mode)."""
    agent = ResearchAgent(verbose=False)
    
    competitors = agent._search_competitors(
        "data validation library",
        "python"
    )
    
    assert isinstance(competitors, list)
    assert len(competitors) > 0
    assert "name" in competitors[0]
    assert "url" in competitors[0]
    assert "description" in competitors[0]


def test_analyze_tech_stack_python():
    """Test tech stack analysis for Python."""
    agent = ResearchAgent(verbose=False)
    
    tech_stack = agent._analyze_tech_stack(
        "web API project",
        "python",
        []
    )
    
    assert "language" in tech_stack
    assert "Python" in tech_stack["language"]
    assert "testing" in tech_stack
    assert "pytest" in tech_stack["testing"]
    # Should include web frameworks for web project
    assert "frameworks" in tech_stack


def test_analyze_tech_stack_javascript():
    """Test tech stack analysis for JavaScript."""
    agent = ResearchAgent(verbose=False)
    
    tech_stack = agent._analyze_tech_stack(
        "frontend application",
        "javascript",
        []
    )
    
    assert "language" in tech_stack
    assert "JavaScript" in tech_stack["language"]
    assert "testing" in tech_stack
    assert "jest" in tech_stack["testing"] or "vitest" in tech_stack["testing"]


def test_analyze_tech_stack_rust():
    """Test tech stack analysis for Rust."""
    agent = ResearchAgent(verbose=False)
    
    tech_stack = agent._analyze_tech_stack(
        "CLI tool",
        "rust",
        []
    )
    
    assert "language" in tech_stack
    assert "Rust" in tech_stack["language"]
    assert "testing" in tech_stack
    assert "cargo" in tech_stack["packaging"]


def test_identify_best_practices_general():
    """Test general best practices identification."""
    agent = ResearchAgent(verbose=False)
    
    practices = agent._identify_best_practices(
        "generic project",
        "python",
        None,
        []
    )
    
    assert isinstance(practices, list)
    assert len(practices) > 5
    # Should include universal practices
    assert any("test" in p.lower() for p in practices)
    assert any("git" in p.lower() or "version control" in p.lower() for p in practices)


def test_identify_best_practices_python():
    """Test Python-specific best practices."""
    agent = ResearchAgent(verbose=False)
    
    practices = agent._identify_best_practices(
        "python library",
        "python",
        None,
        []
    )
    
    # Should include Python-specific practices
    python_practices = [p for p in practices if "PEP" in p or "mypy" in p or "virtual" in p]
    assert len(python_practices) > 0


def test_identify_best_practices_web_domain():
    """Test web domain best practices."""
    agent = ResearchAgent(verbose=False)
    
    practices = agent._identify_best_practices(
        "web application",
        "python",
        "web",
        []
    )
    
    # Should include web-specific practices
    web_practices = [p for p in practices if "auth" in p.lower() or "https" in p.lower() or "rate" in p.lower()]
    assert len(web_practices) > 0


def test_identify_best_practices_ml_domain():
    """Test ML domain best practices."""
    agent = ResearchAgent(verbose=False)
    
    practices = agent._identify_best_practices(
        "machine learning model",
        "python",
        "ml",
        []
    )
    
    # Should include ML-specific practices
    ml_practices = [p for p in practices if "model" in p.lower() or "dataset" in p.lower()]
    assert len(ml_practices) > 0


def test_generate_prd_structure():
    """Test PRD structure and content."""
    agent = ResearchAgent(verbose=False)
    
    prd = agent._generate_prd(
        project_idea="Test project",
        target_language="python",
        domain="web",
        constraints=["Constraint 1"],
        competitors=[{"name": "Competitor", "url": "http://example.com", "description": "Test", "relevance": "high"}],
        tech_stack={"language": "Python"},
        best_practices=["Practice 1", "Practice 2"]
    )
    
    # Check for required sections
    assert "# Product Requirements Document" in prd
    assert "## 1. Project Overview" in prd
    assert "## 2. Objectives" in prd
    assert "## 3. Constraints" in prd
    assert "## 4. Competitive Analysis" in prd
    assert "## 5. Technology Stack" in prd
    assert "## 6. Functional Requirements" in prd
    assert "## 7. Best Practices" in prd
    assert "## 8. Success Criteria" in prd
    assert "## 9. Implementation Plan" in prd


def test_save_prd():
    """Test saving PRD to file."""
    agent = ResearchAgent(verbose=False)
    
    prd_content = "# Test PRD\n\nThis is a test."
    
    # Use temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = Path(temp_dir) / "test_prd.md"
        
        agent.save_prd(prd_content, str(output_path))
        
        assert output_path.exists()
        saved_content = output_path.read_text(encoding="utf-8")
        assert saved_content == prd_content


def test_save_prd_creates_directories():
    """Test that save_prd creates parent directories."""
    agent = ResearchAgent(verbose=False)
    
    prd_content = "# Test PRD"
    
    with tempfile.TemporaryDirectory() as temp_dir:
        output_path = Path(temp_dir) / "subdir" / "nested" / "test_prd.md"
        
        agent.save_prd(prd_content, str(output_path))
        
        assert output_path.exists()
        assert output_path.parent.exists()


def test_research_log():
    """Test that research log is populated."""
    agent = ResearchAgent(verbose=False)
    
    result = agent.research_project(
        project_idea="Test project",
        target_language="python"
    )
    
    assert result.research_log is not None
    assert len(result.research_log) > 0
    assert "competitors" in result.research_log.lower()
    assert "tech stack" in result.research_log.lower()
    assert "prd" in result.research_log.lower()


def test_research_metadata():
    """Test that metadata is populated correctly."""
    agent = ResearchAgent(verbose=False)
    
    project_idea = "Build a calculator"
    target_language = "python"
    domain = "cli"
    
    result = agent.research_project(
        project_idea=project_idea,
        target_language=target_language,
        domain=domain
    )
    
    assert result.metadata is not None
    assert "project_idea" in result.metadata
    assert "target_language" in result.metadata
    assert result.metadata["target_language"] == target_language
    assert result.metadata["domain"] == domain


def test_multiple_languages():
    """Test research for different programming languages."""
    agent = ResearchAgent(verbose=False)
    
    test_cases = [
        ("python", "python"),
        ("javascript", "javascript"),
        ("rust", "rust"),
        ("cpp", "c++")  # cpp maps to C++
    ]
    
    for lang_input, lang_expected in test_cases:
        result = agent.research_project(
            project_idea=f"Build a {lang_input} library",
            target_language=lang_input
        )
        
        assert result.success is True
        assert lang_input.lower() in result.prd.lower()
        assert lang_expected in result.tech_stack["language"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
