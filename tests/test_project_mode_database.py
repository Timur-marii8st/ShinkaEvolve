"""
Tests for Project Mode database extensions.
"""

import pytest
import tempfile
import shutil
from pathlib import Path

from shinka.database import Program, ProgramDatabase, DatabaseConfig


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "test.db"
    
    config = DatabaseConfig(
        db_path=str(db_path),
        num_islands=2,
        archive_size=10
    )
    
    # Use read_only=False but the database will skip embedding client initialization
    # if we don't have API keys (handled gracefully in the code)
    import os
    os.environ.setdefault("OPENAI_API_KEY", "test-key-for-testing")
    
    db = ProgramDatabase(config=config, read_only=False)
    
    yield db
    
    db.close()
    shutil.rmtree(temp_dir, ignore_errors=True)  # ignore_errors for Windows


def test_program_with_project_fields():
    """Test Program dataclass with project mode fields."""
    program = Program(
        id="test_id",
        code="print('hello')",
        language="python",
        generation=0,
        repo_path="/path/to/repo",
        git_branch="gen_0_individual_1",
        git_commit="abc123def456",
        artifacts={
            "prd": "Product requirements document",
            "test_plan": "Test plan document"
        }
    )
    
    assert program.repo_path == "/path/to/repo"
    assert program.git_branch == "gen_0_individual_1"
    assert program.git_commit == "abc123def456"
    assert "prd" in program.artifacts
    assert "test_plan" in program.artifacts


def test_add_program_with_project_fields(temp_db):
    """Test adding a program with project mode fields to database."""
    program = Program(
        id="proj_test_1",
        code="# Project code",
        language="python",
        generation=0,
        combined_score=85.0,
        correct=True,
        repo_path="/tmp/test_repo",
        git_branch="main",
        git_commit="abc123",
        artifacts={
            "prd": "Requirements",
            "tests": "Test suite"
        }
    )
    
    # Add to database
    temp_db.add(program)
    
    # Retrieve and verify
    retrieved = temp_db.get("proj_test_1")
    
    assert retrieved is not None
    assert retrieved.repo_path == "/tmp/test_repo"
    assert retrieved.git_branch == "main"
    assert retrieved.git_commit == "abc123"
    assert retrieved.artifacts["prd"] == "Requirements"
    assert retrieved.artifacts["tests"] == "Test suite"


def test_backward_compatibility_single_file_mode(temp_db):
    """Test that single-file mode programs still work (backward compatibility)."""
    # Create program without project fields (old style)
    program = Program(
        id="single_file_test",
        code="def fibonacci(n): return n if n <= 1 else fibonacci(n-1) + fibonacci(n-2)",
        language="python",
        generation=0,
        combined_score=90.0,
        correct=True
        # No repo_path, git_branch, git_commit, artifacts
    )
    
    # Add to database
    temp_db.add(program)
    
    # Retrieve and verify
    retrieved = temp_db.get("single_file_test")
    
    assert retrieved is not None
    assert retrieved.code == program.code
    assert retrieved.repo_path is None
    assert retrieved.git_branch is None
    assert retrieved.git_commit is None
    assert retrieved.artifacts == {}


def test_mixed_mode_programs(temp_db):
    """Test database with both single-file and project mode programs."""
    # Add single-file program
    single_file = Program(
        id="single_1",
        code="print('single file')",
        language="python",
        generation=0,
        combined_score=80.0,
        correct=True
    )
    temp_db.add(single_file)
    
    # Add project mode program
    project = Program(
        id="project_1",
        code="# Project",
        language="python",
        generation=1,
        combined_score=90.0,
        correct=True,
        repo_path="/tmp/project",
        git_branch="gen_1",
        git_commit="xyz789"
    )
    temp_db.add(project)
    
    # Retrieve both
    retrieved_single = temp_db.get("single_1")
    retrieved_project = temp_db.get("project_1")
    
    # Verify single-file
    assert retrieved_single.repo_path is None
    assert retrieved_single.code == "print('single file')"
    
    # Verify project
    assert retrieved_project.repo_path == "/tmp/project"
    assert retrieved_project.git_branch == "gen_1"


def test_artifacts_serialization(temp_db):
    """Test that artifacts are properly serialized/deserialized."""
    complex_artifacts = {
        "prd": {
            "title": "Feature X",
            "requirements": ["req1", "req2", "req3"]
        },
        "test_results": {
            "passed": 10,
            "failed": 2,
            "coverage": 0.85
        },
        "logs": ["log line 1", "log line 2"]
    }
    
    program = Program(
        id="artifacts_test",
        code="# Code",
        language="python",
        generation=0,
        artifacts=complex_artifacts
    )
    
    temp_db.add(program)
    retrieved = temp_db.get("artifacts_test")
    
    assert retrieved.artifacts == complex_artifacts
    assert retrieved.artifacts["prd"]["title"] == "Feature X"
    assert len(retrieved.artifacts["prd"]["requirements"]) == 3
    assert retrieved.artifacts["test_results"]["coverage"] == 0.85


def test_get_all_programs_with_project_fields(temp_db):
    """Test getting all programs includes project fields."""
    # Add multiple programs
    for i in range(3):
        program = Program(
            id=f"prog_{i}",
            code=f"# Code {i}",
            language="python",
            generation=i,
            repo_path=f"/tmp/repo_{i}",
            git_branch=f"branch_{i}",
            git_commit=f"commit_{i}"
        )
        temp_db.add(program)
    
    # Get all programs
    all_programs = temp_db.get_all_programs()
    
    # Note: Island manager may create copies, so we check >= 3
    assert len(all_programs) >= 3
    
    # Find our original programs
    our_programs = [p for p in all_programs if p.id.startswith("prog_")]
    assert len(our_programs) == 3
    
    for i, prog in enumerate(sorted(our_programs, key=lambda p: p.id)):
        assert prog.repo_path == f"/tmp/repo_{i}"
        assert prog.git_branch == f"branch_{i}"
        assert prog.git_commit == f"commit_{i}"


def test_program_to_dict_with_project_fields():
    """Test Program.to_dict() includes project fields."""
    program = Program(
        id="dict_test",
        code="# Code",
        language="python",
        generation=0,
        repo_path="/tmp/repo",
        git_branch="main",
        git_commit="abc123",
        artifacts={"key": "value"}
    )
    
    program_dict = program.to_dict()
    
    assert "repo_path" in program_dict
    assert "git_branch" in program_dict
    assert "git_commit" in program_dict
    assert "artifacts" in program_dict
    assert program_dict["repo_path"] == "/tmp/repo"
    assert program_dict["git_branch"] == "main"
    assert program_dict["git_commit"] == "abc123"
    assert program_dict["artifacts"]["key"] == "value"


def test_program_from_dict_with_project_fields():
    """Test Program.from_dict() handles project fields."""
    data = {
        "id": "from_dict_test",
        "code": "# Code",
        "language": "python",
        "generation": 0,
        "repo_path": "/tmp/repo",
        "git_branch": "develop",
        "git_commit": "xyz789",
        "artifacts": {"test": "data"},
        "combined_score": 95.0,
        "correct": True,
        "public_metrics": {},
        "private_metrics": {},
        "metadata": {},
        "archive_inspiration_ids": [],
        "top_k_inspiration_ids": [],
        "embedding": [],
        "embedding_pca_2d": [],
        "embedding_pca_3d": [],
        "migration_history": []
    }
    
    program = Program.from_dict(data)
    
    assert program.repo_path == "/tmp/repo"
    assert program.git_branch == "develop"
    assert program.git_commit == "xyz789"
    assert program.artifacts["test"] == "data"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
