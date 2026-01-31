"""
Git Manager for Evo-Software-Factory.

This module provides utilities for managing git repositories during evolution.
Each "individual" in the population is represented as a git branch.
"""

import logging
import subprocess
from pathlib import Path
from typing import Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class GitConfig:
    """Configuration for Git operations."""

    user_name: str = "Shinka Evolution"
    user_email: str = "evolution@shinka.ai"
    default_branch: str = "main"


class GitManager:
    """
    Manages git operations for evolutionary code repositories.
    
    Each program/individual is stored as a git branch, allowing:
    - Version control of all evolutionary changes
    - Easy rollback and comparison
    - Lineage tracking through git history
    """

    def __init__(self, repo_path: str, config: Optional[GitConfig] = None):
        """
        Initialize GitManager for a repository.
        
        Args:
            repo_path: Path to the git repository
            config: Git configuration (uses defaults if None)
        """
        self.repo_path = Path(repo_path).resolve()
        self.config = config or GitConfig()
        
        if not self.repo_path.exists():
            self.repo_path.mkdir(parents=True, exist_ok=True)
            
        logger.debug(f"GitManager initialized for: {self.repo_path}")

    def _run_git_command(
        self, 
        command: list[str], 
        check: bool = True,
        capture_output: bool = True
    ) -> subprocess.CompletedProcess:
        """
        Run a git command in the repository.
        
        Args:
            command: Git command as list of strings
            check: Raise exception on non-zero exit code
            capture_output: Capture stdout/stderr
            
        Returns:
            CompletedProcess object with result
        """
        full_command = ["git", "-C", str(self.repo_path)] + command
        
        try:
            result = subprocess.run(
                full_command,
                check=check,
                capture_output=capture_output,
                text=True,
                encoding="utf-8"
            )
            return result
        except subprocess.CalledProcessError as e:
            logger.error(
                f"Git command failed: {' '.join(command)}\n"
                f"Exit code: {e.returncode}\n"
                f"Stdout: {e.stdout}\n"
                f"Stderr: {e.stderr}"
            )
            raise

    def init_repository(self, initial_files: Optional[dict[str, str]] = None) -> str:
        """
        Initialize a new git repository.
        
        Args:
            initial_files: Optional dict of {filename: content} to create initially
            
        Returns:
            Initial commit hash
        """
        logger.info(f"Initializing git repository at: {self.repo_path}")
        
        # Initialize repo
        self._run_git_command(["init"])
        
        # Configure git user
        self._run_git_command(["config", "user.name", self.config.user_name])
        self._run_git_command(["config", "user.email", self.config.user_email])
        
        # Create initial files if provided
        if initial_files:
            for filename, content in initial_files.items():
                file_path = self.repo_path / filename
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(content, encoding="utf-8")
                logger.debug(f"Created initial file: {filename}")
        
        # Create .gitignore
        gitignore_path = self.repo_path / ".gitignore"
        if not gitignore_path.exists():
            gitignore_content = """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
*.egg-info/
dist/
build/

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Test results
.pytest_cache/
.coverage
htmlcov/
"""
            gitignore_path.write_text(gitignore_content.strip(), encoding="utf-8")
            logger.debug("Created .gitignore")
        
        # Initial commit
        self._run_git_command(["add", "."])
        self._run_git_command(["commit", "-m", "Initial commit - Evolution Gen 0"])
        
        # Get commit hash
        result = self._run_git_command(["rev-parse", "HEAD"])
        commit_hash = result.stdout.strip()
        
        logger.info(f"Repository initialized with commit: {commit_hash}")
        return commit_hash

    def create_branch(
        self, 
        branch_name: str, 
        parent_commit: Optional[str] = None
    ) -> str:
        """
        Create a new branch from a parent commit.
        
        Args:
            branch_name: Name for the new branch
            parent_commit: Parent commit hash (uses HEAD if None)
            
        Returns:
            The commit hash the branch points to
        """
        if parent_commit:
            logger.debug(f"Creating branch '{branch_name}' from commit {parent_commit}")
            self._run_git_command(["checkout", "-b", branch_name, parent_commit])
        else:
            logger.debug(f"Creating branch '{branch_name}' from HEAD")
            self._run_git_command(["checkout", "-b", branch_name])
        
        # Get current commit hash
        result = self._run_git_command(["rev-parse", "HEAD"])
        commit_hash = result.stdout.strip()
        
        return commit_hash

    def checkout_branch(self, branch_name: str) -> None:
        """
        Checkout an existing branch.
        
        Args:
            branch_name: Name of branch to checkout
        """
        logger.debug(f"Checking out branch: {branch_name}")
        self._run_git_command(["checkout", branch_name])

    def commit_changes(
        self, 
        message: str, 
        author: Optional[str] = None
    ) -> str:
        """
        Commit all changes in the working directory.
        
        Args:
            message: Commit message
            author: Optional author string (uses config if None)
            
        Returns:
            New commit hash
        """
        # Stage all changes
        self._run_git_command(["add", "."])
        
        # Check if there are changes to commit
        status_result = self._run_git_command(
            ["status", "--porcelain"], 
            check=False
        )
        
        if not status_result.stdout.strip():
            logger.warning("No changes to commit")
            # Return current HEAD
            result = self._run_git_command(["rev-parse", "HEAD"])
            return result.stdout.strip()
        
        # Commit
        commit_cmd = ["commit", "-m", message]
        if author:
            commit_cmd.extend(["--author", author])
        
        self._run_git_command(commit_cmd)
        
        # Get new commit hash
        result = self._run_git_command(["rev-parse", "HEAD"])
        commit_hash = result.stdout.strip()
        
        logger.info(f"Committed changes: {commit_hash[:8]} - {message[:50]}")
        return commit_hash

    def get_current_branch(self) -> str:
        """
        Get the name of the current branch.
        
        Returns:
            Current branch name
        """
        result = self._run_git_command(["rev-parse", "--abbrev-ref", "HEAD"])
        return result.stdout.strip()

    def get_current_commit(self) -> str:
        """
        Get the hash of the current commit.
        
        Returns:
            Current commit hash
        """
        result = self._run_git_command(["rev-parse", "HEAD"])
        return result.stdout.strip()

    def branch_exists(self, branch_name: str) -> bool:
        """
        Check if a branch exists.
        
        Args:
            branch_name: Name of branch to check
            
        Returns:
            True if branch exists, False otherwise
        """
        result = self._run_git_command(
            ["rev-parse", "--verify", branch_name],
            check=False,
            capture_output=True
        )
        return result.returncode == 0

    def get_diff(
        self, 
        commit1: str, 
        commit2: str,
        file_path: Optional[str] = None
    ) -> str:
        """
        Get diff between two commits.
        
        Args:
            commit1: First commit hash
            commit2: Second commit hash
            file_path: Optional specific file to diff
            
        Returns:
            Diff output as string
        """
        cmd = ["diff", commit1, commit2]
        if file_path:
            cmd.append("--")
            cmd.append(file_path)
        
        result = self._run_git_command(cmd, check=False)
        return result.stdout

    def get_file_at_commit(self, commit: str, file_path: str) -> str:
        """
        Get contents of a file at a specific commit.
        
        Args:
            commit: Commit hash
            file_path: Path to file relative to repo root
            
        Returns:
            File contents as string
        """
        result = self._run_git_command(["show", f"{commit}:{file_path}"])
        return result.stdout

    def list_branches(self) -> list[str]:
        """
        List all branches in the repository.
        
        Returns:
            List of branch names
        """
        result = self._run_git_command(["branch", "--format=%(refname:short)"])
        branches = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        return branches

    def delete_branch(self, branch_name: str, force: bool = False) -> None:
        """
        Delete a branch.
        
        Args:
            branch_name: Name of branch to delete
            force: Force deletion even if not merged
        """
        flag = "-D" if force else "-d"
        self._run_git_command(["branch", flag, branch_name])
        logger.info(f"Deleted branch: {branch_name}")

    def get_lineage(self, commit: str, max_depth: int = 10) -> list[str]:
        """
        Get the lineage (parent commits) of a commit.
        
        Args:
            commit: Commit hash to trace
            max_depth: Maximum number of ancestors to retrieve
            
        Returns:
            List of commit hashes from newest to oldest
        """
        result = self._run_git_command([
            "rev-list",
            "--max-count", str(max_depth),
            commit
        ])
        
        commits = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        return commits

    def get_commit_info(self, commit: str) -> dict:
        """
        Get detailed information about a commit.
        
        Args:
            commit: Commit hash
            
        Returns:
            Dict with commit information
        """
        # Get commit message
        msg_result = self._run_git_command(["log", "-1", "--format=%s", commit])
        message = msg_result.stdout.strip()
        
        # Get author
        author_result = self._run_git_command(["log", "-1", "--format=%an <%ae>", commit])
        author = author_result.stdout.strip()
        
        # Get timestamp
        time_result = self._run_git_command(["log", "-1", "--format=%ct", commit])
        timestamp = int(time_result.stdout.strip())
        
        # Get parent commits
        parent_result = self._run_git_command(
            ["log", "-1", "--format=%P", commit],
            check=False
        )
        parents = parent_result.stdout.strip().split() if parent_result.stdout.strip() else []
        
        return {
            "hash": commit,
            "message": message,
            "author": author,
            "timestamp": timestamp,
            "parents": parents
        }
