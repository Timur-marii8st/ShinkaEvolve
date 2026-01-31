"""
OpenHands Developer Agent for Evo-Software-Factory.

This agent uses OpenHands SDK to autonomously implement features,
fix bugs, and modify code in a project repository.
"""

import logging
import os
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class DeveloperResult:
    """Result from developer agent execution."""
    
    success: bool
    modified_files: List[str]
    error_message: Optional[str] = None
    conversation_log: Optional[str] = None
    metadata: Dict[str, Any] = None


class OpenHandsDeveloper:
    """
    Developer agent that uses OpenHands SDK to implement code changes.
    
    This agent can:
    - Read and understand existing code
    - Implement new features based on descriptions
    - Fix bugs and refactor code
    - Run tests and verify changes
    """

    def __init__(
        self,
        repo_path: str,
        llm_config: Optional[Dict[str, Any]] = None,
        verbose: bool = True
    ):
        """
        Initialize the developer agent.
        
        Args:
            repo_path: Path to the project repository
            llm_config: Configuration for LLM (model, api_key, base_url)
            verbose: Enable verbose logging
        """
        self.repo_path = Path(repo_path).resolve()
        self.llm_config = llm_config or {}
        self.verbose = verbose
        
        # Lazy import to avoid dependency issues if OpenHands not installed
        self._openhands_available = False
        try:
            from openhands.sdk import LLM, Agent, Conversation, Tool
            from openhands.tools.file_editor import FileEditorTool
            from openhands.tools.terminal import TerminalTool
            from openhands.tools.task_tracker import TaskTrackerTool
            
            self._LLM = LLM
            self._Agent = Agent
            self._Conversation = Conversation
            self._Tool = Tool
            self._FileEditorTool = FileEditorTool
            self._TerminalTool = TerminalTool
            self._TaskTrackerTool = TaskTrackerTool
            self._openhands_available = True
            
            if self.verbose:
                logger.info("OpenHands SDK loaded successfully")
        except ImportError as e:
            logger.warning(
                f"OpenHands SDK not available: {e}. "
                "Developer agent will run in mock mode."
            )
        
        if not self.repo_path.exists():
            raise ValueError(f"Repository path does not exist: {self.repo_path}")
        
        logger.debug(f"Developer agent initialized for: {self.repo_path}")

    def _create_agent(self):
        """Create and configure OpenHands agent."""
        if not self._openhands_available:
            raise RuntimeError(
                "OpenHands SDK not available. Cannot create agent."
            )
        
        # Get LLM configuration from environment or config
        model = self.llm_config.get(
            "model",
            os.getenv("DEVELOPER_MODEL", "anthropic/claude-sonnet-4-5-20250929")
        )
        api_key = self.llm_config.get(
            "api_key",
            os.getenv("DEVELOPER_LLM_API_KEY")
        )
        base_url = self.llm_config.get(
            "base_url",
            os.getenv("DEVELOPER_LLM_BASE_URL")
        )
        
        if not api_key:
            raise ValueError(
                "LLM API key not provided. Set DEVELOPER_LLM_API_KEY environment variable "
                "or pass api_key in llm_config."
            )
        
        # Create LLM client
        llm = self._LLM(
            model=model,
            api_key=api_key,
            base_url=base_url if base_url else None,
        )
        
        # Create agent with tools
        agent = self._Agent(
            llm=llm,
            tools=[
                self._Tool(name=self._TerminalTool.name),
                self._Tool(name=self._FileEditorTool.name),
                self._Tool(name=self._TaskTrackerTool.name),
            ],
        )
        
        return agent

    def execute(
        self,
        task_description: str,
        context: Optional[str] = None,
        max_iterations: int = 50
    ) -> DeveloperResult:
        """
        Execute a development task.
        
        Args:
            task_description: Description of what to implement/fix
            context: Optional additional context (PRD, requirements, etc.)
            max_iterations: Maximum conversation iterations
            
        Returns:
            DeveloperResult with success status and modified files
        """
        if not self._openhands_available:
            logger.warning("Running in mock mode - OpenHands not available")
            return self._mock_execute(task_description)
        
        try:
            # Create agent
            agent = self._create_agent()
            
            # Create conversation in the repository workspace
            conversation = self._Conversation(
                agent=agent,
                workspace=str(self.repo_path)
            )
            
            # Build the full prompt
            full_prompt = self._build_prompt(task_description, context)
            
            if self.verbose:
                logger.info(f"Executing task: {task_description[:100]}...")
            
            # Send message and run conversation
            conversation.send_message(full_prompt)
            conversation.run(max_iterations=max_iterations)
            
            # Get conversation history
            conversation_log = self._extract_conversation_log(conversation)
            
            # Detect modified files
            modified_files = self._detect_modified_files()
            
            if self.verbose:
                logger.info(
                    f"Task completed. Modified {len(modified_files)} files."
                )
            
            return DeveloperResult(
                success=True,
                modified_files=modified_files,
                conversation_log=conversation_log,
                metadata={
                    "iterations": len(conversation_log.split("\n")) if conversation_log else 0,
                    "task": task_description[:200]
                }
            )
            
        except Exception as e:
            logger.error(f"Developer agent execution failed: {e}")
            return DeveloperResult(
                success=False,
                modified_files=[],
                error_message=str(e)
            )

    def _build_prompt(
        self,
        task_description: str,
        context: Optional[str] = None
    ) -> str:
        """Build the full prompt for the agent."""
        prompt_parts = []
        
        if context:
            prompt_parts.append("# Context")
            prompt_parts.append(context)
            prompt_parts.append("")
        
        prompt_parts.append("# Task")
        prompt_parts.append(task_description)
        prompt_parts.append("")
        prompt_parts.append("# Instructions")
        prompt_parts.append(
            "1. Analyze the existing codebase to understand the structure"
        )
        prompt_parts.append("2. Implement the requested changes")
        prompt_parts.append("3. Ensure code quality and follow best practices")
        prompt_parts.append("4. Test your changes if possible")
        prompt_parts.append("")
        prompt_parts.append(
            "Please implement the task and report what you've done."
        )
        
        return "\n".join(prompt_parts)

    def _extract_conversation_log(self, conversation) -> str:
        """Extract conversation history as a string."""
        try:
            # This is a simplified version - actual implementation depends on
            # OpenHands SDK API
            if hasattr(conversation, "messages"):
                return "\n".join(
                    f"{msg.role}: {msg.content}" 
                    for msg in conversation.messages
                )
            return "Conversation log not available"
        except Exception as e:
            logger.warning(f"Could not extract conversation log: {e}")
            return ""

    def _detect_modified_files(self) -> List[str]:
        """
        Detect which files were modified in the repository.
        
        Uses git status to find modified files.
        """
        try:
            import subprocess
            
            result = subprocess.run(
                ["git", "-C", str(self.repo_path), "status", "--porcelain"],
                capture_output=True,
                text=True,
                check=True
            )
            
            modified_files = []
            for line in result.stdout.splitlines():
                if line.strip():
                    # Parse git status output (format: "XY filename")
                    parts = line.strip().split(maxsplit=1)
                    if len(parts) == 2:
                        modified_files.append(parts[1])
            
            return modified_files
            
        except Exception as e:
            logger.warning(f"Could not detect modified files: {e}")
            return []

    def _mock_execute(self, task_description: str) -> DeveloperResult:
        """
        Mock execution for testing without OpenHands SDK.
        
        Creates a simple placeholder file to simulate agent work.
        """
        logger.info("Running in MOCK mode - creating placeholder changes")
        
        # Create a mock implementation file
        mock_file = self.repo_path / "AGENT_CHANGES.txt"
        mock_file.write_text(
            f"Mock implementation of task:\n{task_description}\n\n"
            "This is a placeholder created because OpenHands SDK is not available.\n"
            "Install OpenHands SDK for real agent functionality.\n",
            encoding="utf-8"
        )
        
        return DeveloperResult(
            success=True,
            modified_files=["AGENT_CHANGES.txt"],
            conversation_log="Mock execution - no real conversation",
            metadata={
                "mock": True,
                "task": task_description[:200]
            }
        )

    def verify_changes(self, test_command: Optional[str] = None) -> bool:
        """
        Verify that changes work correctly.
        
        Args:
            test_command: Optional command to run tests (e.g., "pytest")
            
        Returns:
            True if verification passed, False otherwise
        """
        if not test_command:
            logger.info("No test command provided, skipping verification")
            return True
        
        try:
            import subprocess
            
            logger.info(f"Running verification: {test_command}")
            
            result = subprocess.run(
                test_command,
                shell=True,
                cwd=str(self.repo_path),
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            success = result.returncode == 0
            
            if self.verbose:
                if success:
                    logger.info("Verification passed")
                else:
                    logger.warning(
                        f"Verification failed with exit code {result.returncode}"
                    )
                    logger.debug(f"Stdout: {result.stdout}")
                    logger.debug(f"Stderr: {result.stderr}")
            
            return success
            
        except Exception as e:
            logger.error(f"Verification failed with exception: {e}")
            return False
