"""
Tests for GitManager functionality.
"""

import pytest
import tempfile
import shutil
from pathlib import Path

from shinka.utils.git_manager import GitManager, GitConfig


@pytest.fixture
def temp_repo():
    """Create a temporary directory for testing."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir, ignore_errors=True)


def test_git_manager_init(temp_repo):
    """Test GitManager initialization."""
    git_mgr = GitManager(str(temp_repo))
    assert git_mgr.repo_path == temp_repo
    assert git_mgr.config.user_name == "Shinka Evolution"


def test_init_repository(temp_repo):
    """Test repository initialization."""
    git_mgr = GitManager(str(temp_repo))
    
    initial_files = {
        "main.py": "print('Hello')",
        "README.md": "# Test Project"
    }
    
    commit_hash = git_mgr.init_repository(initial_files)
    
    # Check commit hash is valid
    assert len(commit_hash) == 40  # Git SHA-1 hash length
    
    # Check files were created
    assert (temp_repo / "main.py").exists()
    assert (temp_repo / "README.md").exists()
    assert (temp_repo / ".gitignore").exists()
    
    # Check content
    assert (temp_repo / "main.py").read_text() == "print('Hello')"


def test_create_branch(temp_repo):
    """Test branch creation."""
    git_mgr = GitManager(str(temp_repo))
    initial_commit = git_mgr.init_repository({"test.txt": "content"})
    
    # Create branch from initial commit
    branch_commit = git_mgr.create_branch("test_branch", initial_commit)
    
    assert branch_commit == initial_commit
    assert git_mgr.get_current_branch() == "test_branch"


def test_commit_changes(temp_repo):
    """Test committing changes."""
    git_mgr = GitManager(str(temp_repo))
    initial_commit = git_mgr.init_repository({"test.txt": "initial"})

    # Modify file
    (temp_repo / "test.txt").write_text("modified")

    # Commit changes
    new_commit = git_mgr.commit_changes("Updated test.txt")

    assert len(new_commit) == 40
    assert new_commit != initial_commit  # New commit must differ from initial


def test_get_diff(temp_repo):
    """Test getting diff between commits."""
    git_mgr = GitManager(str(temp_repo))
    commit1 = git_mgr.init_repository({"test.txt": "version 1"})
    
    # Make changes
    (temp_repo / "test.txt").write_text("version 2")
    commit2 = git_mgr.commit_changes("Updated to version 2")
    
    # Get diff
    diff = git_mgr.get_diff(commit1, commit2)
    
    assert "version 1" in diff
    assert "version 2" in diff


def test_branch_exists(temp_repo):
    """Test checking if branch exists."""
    git_mgr = GitManager(str(temp_repo))
    git_mgr.init_repository()
    
    # Default branch should exist
    assert git_mgr.branch_exists("main") or git_mgr.branch_exists("master")
    
    # Non-existent branch
    assert not git_mgr.branch_exists("nonexistent_branch")
    
    # Create and check
    git_mgr.create_branch("new_branch")
    assert git_mgr.branch_exists("new_branch")


def test_get_lineage(temp_repo):
    """Test getting commit lineage."""
    git_mgr = GitManager(str(temp_repo))
    commit1 = git_mgr.init_repository({"test.txt": "v1"})
    
    (temp_repo / "test.txt").write_text("v2")
    commit2 = git_mgr.commit_changes("v2")
    
    (temp_repo / "test.txt").write_text("v3")
    commit3 = git_mgr.commit_changes("v3")
    
    # Get lineage
    lineage = git_mgr.get_lineage(commit3, max_depth=10)
    
    assert len(lineage) == 3
    assert lineage[0] == commit3
    assert lineage[1] == commit2
    assert lineage[2] == commit1


def test_get_commit_info(temp_repo):
    """Test getting commit information."""
    git_mgr = GitManager(str(temp_repo))
    commit = git_mgr.init_repository({"test.txt": "content"})
    
    info = git_mgr.get_commit_info(commit)
    
    assert info["hash"] == commit
    assert "Initial commit" in info["message"]
    assert "Shinka Evolution" in info["author"]
    assert isinstance(info["timestamp"], int)
    assert isinstance(info["parents"], list)


def test_list_branches(temp_repo):
    """Test listing branches."""
    git_mgr = GitManager(str(temp_repo))
    git_mgr.init_repository()
    
    git_mgr.create_branch("branch1")
    git_mgr.checkout_branch("main" if git_mgr.branch_exists("main") else "master")
    git_mgr.create_branch("branch2")
    
    branches = git_mgr.list_branches()
    
    assert "branch1" in branches
    assert "branch2" in branches


def test_no_changes_commit(temp_repo):
    """Test committing when there are no changes."""
    git_mgr = GitManager(str(temp_repo))
    commit1 = git_mgr.init_repository({"test.txt": "content"})
    
    # Try to commit without changes
    commit2 = git_mgr.commit_changes("No changes")
    
    # Should return current HEAD
    assert commit2 == commit1


def test_custom_git_config(temp_repo):
    """Test using custom git configuration."""
    custom_config = GitConfig(
        user_name="Test User",
        user_email="test@example.com",
        default_branch="develop"
    )
    
    git_mgr = GitManager(str(temp_repo), config=custom_config)
    git_mgr.init_repository()
    
    # Verify config was applied
    result = git_mgr._run_git_command(["config", "user.name"])
    assert result.stdout.strip() == "Test User"
    
    result = git_mgr._run_git_command(["config", "user.email"])
    assert result.stdout.strip() == "test@example.com"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
