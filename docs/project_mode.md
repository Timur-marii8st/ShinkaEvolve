# Project Mode (Evo-Software-Factory)

## Overview

Project Mode transforms ShinkaEvolve from evolving single code files into evolving entire software projects. Instead of optimizing a single script, the system now evolves complete repositories with multiple files, dependencies, and complex architectures.

## Key Concepts

### Genotype Changes

In Project Mode, the "individual" is no longer a single code string but a **git repository**:

- **Old**: `Program.code` contains the entire program as a string
- **New**: `Program.repo_path` points to a git repository, `Program.git_branch` identifies the specific version

### Architecture Components

#### 1. GitManager (`shinka/utils/git_manager.py`)

Manages git operations for evolutionary repositories:

```python
from shinka.utils.git_manager import GitManager, GitConfig

# Initialize repository
git_mgr = GitManager(repo_path="./my_project")
commit_hash = git_mgr.init_repository(initial_files={
    "main.py": "print('Hello')",
    "README.md": "# My Project"
})

# Create branch for new individual
git_mgr.create_branch("gen_1_individual_5", parent_commit=commit_hash)

# Make changes and commit
git_mgr.commit_changes("Implemented feature X")
```

**Key Methods:**
- `init_repository()` - Initialize new git repo
- `create_branch()` - Create branch from parent commit
- `commit_changes()` - Commit modifications
- `get_diff()` - Get diff between commits
- `get_lineage()` - Trace evolutionary history

#### 2. OpenHandsDeveloper (`shinka/agents/developer.py`)

Autonomous agent that implements code changes using OpenHands SDK:

```python
from shinka.agents import OpenHandsDeveloper

# Initialize agent
developer = OpenHandsDeveloper(
    repo_path="./my_project",
    llm_config={
        "model": "anthropic/claude-sonnet-4-5-20250929",
        "api_key": "your-api-key"
    }
)

# Execute development task
result = developer.execute(
    task_description="Add a new feature that calculates fibonacci numbers",
    context="This is a math utilities library"
)

if result.success:
    print(f"Modified files: {result.modified_files}")
```

**Features:**
- Uses OpenHands SDK tools (FileEditor, Terminal, TaskTracker)
- Autonomous code implementation
- Automatic file modification detection
- Conversation logging for debugging

#### 3. Database Schema Extensions

New fields in `Program` dataclass:

```python
@dataclass
class Program:
    # ... existing fields ...
    
    # Project mode fields
    repo_path: Optional[str] = None      # Path to repository
    git_branch: Optional[str] = None     # Branch name
    git_commit: Optional[str] = None     # Commit hash
    artifacts: Dict[str, Any] = field(   # PRD, tests, logs
        default_factory=dict
    )
```

## Configuration

Enable Project Mode in your evolution config:

```python
from shinka.core.runner import EvolutionConfig

config = EvolutionConfig(
    # Enable project mode
    project_mode=True,
    
    # Path to initial project template
    project_template_path="./templates/python_project",
    
    # Use OpenHands agent for mutations
    use_openhands_agent=True,
    
    # Agent LLM configuration
    agent_llm_config={
        "model": "anthropic/claude-sonnet-4-5-20250929",
        "api_key": "your-api-key",
        "base_url": None  # Optional: for OpenRouter
    },
    
    # Standard evolution settings
    num_generations=20,
    max_parallel_jobs=4,
    # ... other settings ...
)
```

## Workflow

### Generation 0: Initialization

1. **Template Setup**: Copy project template to results directory
2. **Git Init**: Initialize git repository
3. **Initial Commit**: Create generation 0 commit
4. **Database Entry**: Store repo_path, git_branch, git_commit

### Generation N: Evolution Step

1. **Parent Selection**: Sample parent program from database
2. **Branch Creation**: Create new branch from parent's commit
3. **Agent Execution**: OpenHandsDeveloper implements mutation
4. **Commit Changes**: Commit agent's modifications
5. **Evaluation**: Run tests in the new repository state
6. **Database Update**: Store new individual with git metadata

### Evaluation

Instead of importing a single Python module, evaluation:

1. Checks out the specific git branch
2. Runs tests in the repository context
3. Collects metrics from test results
4. Stores results in database

## Migration from Single-File Mode

The system maintains **backward compatibility**:

- If `project_mode=False` (default), uses original single-file evolution
- Existing databases automatically migrate with new fields (nullable)
- Old code continues to work without changes

## Example: Evolving a Python Package

```python
from shinka.core.runner import EvolutionRunner, EvolutionConfig
from shinka.database import DatabaseConfig
from shinka.launch import JobConfig

# Configure project mode evolution
evo_config = EvolutionConfig(
    project_mode=True,
    project_template_path="./templates/math_library",
    use_openhands_agent=True,
    agent_llm_config={
        "model": "anthropic/claude-sonnet-4-5-20250929",
        "api_key": os.getenv("ANTHROPIC_API_KEY")
    },
    num_generations=10,
    max_parallel_jobs=2,
    language="python"
)

db_config = DatabaseConfig(
    db_path="evolution_db.sqlite",
    num_islands=4
)

job_config = JobConfig(
    job_type="local"
)

# Run evolution
runner = EvolutionRunner(evo_config, job_config, db_config)
runner.run()
```

## Future Enhancements

### Planned Features (Not Yet Implemented)

1. **Researcher Agent** (`shinka/agents/researcher.py`)
   - Deep research before implementation
   - Generate PRD (Product Requirements Document)
   - Analyze competitors and tech stacks

2. **Predator Agent** (`shinka/agents/predator.py`)
   - Generate adversarial tests
   - Find vulnerabilities
   - Dynamic test generation based on PRD

3. **Multi-Language Support**
   - Evolve projects in any language
   - Language-specific evaluation strategies

4. **Docker Isolation**
   - Run evaluations in containers
   - Prevent interference between individuals

## Troubleshooting

### OpenHands SDK Not Available

If you see warnings about OpenHands SDK:

```
OpenHands SDK not available. Developer agent will run in mock mode.
```

**Solution**: Install OpenHands SDK:
```bash
pip install openhands-sdk
```

Or the agent will create placeholder files for testing.

### Git Errors

If git operations fail:

1. Ensure git is installed: `git --version`
2. Check repository permissions
3. Verify git configuration (user.name, user.email)

### Database Migration Issues

If you encounter schema errors with existing databases:

1. Backup your database: `cp evolution_db.sqlite evolution_db.backup.sqlite`
2. The system will auto-migrate on next run
3. Check logs for migration status

## API Reference

### GitManager

```python
class GitManager:
    def __init__(self, repo_path: str, config: Optional[GitConfig] = None)
    def init_repository(self, initial_files: Optional[dict] = None) -> str
    def create_branch(self, branch_name: str, parent_commit: Optional[str] = None) -> str
    def commit_changes(self, message: str, author: Optional[str] = None) -> str
    def get_diff(self, commit1: str, commit2: str, file_path: Optional[str] = None) -> str
    def get_lineage(self, commit: str, max_depth: int = 10) -> list[str]
```

### OpenHandsDeveloper

```python
class OpenHandsDeveloper:
    def __init__(self, repo_path: str, llm_config: Optional[Dict] = None, verbose: bool = True)
    def execute(self, task_description: str, context: Optional[str] = None, max_iterations: int = 50) -> DeveloperResult
    def verify_changes(self, test_command: Optional[str] = None) -> bool
```

### DeveloperResult

```python
@dataclass
class DeveloperResult:
    success: bool
    modified_files: List[str]
    error_message: Optional[str] = None
    conversation_log: Optional[str] = None
    metadata: Dict[str, Any] = None
```

## Contributing

To extend Project Mode:

1. Add new agent types in `shinka/agents/`
2. Extend `Program` dataclass for new metadata
3. Update database migrations in `dbase.py`
4. Add configuration options to `EvolutionConfig`

## References

- [OpenHands SDK Documentation](https://github.com/All-Hands-AI/OpenHands)
- [Git Internals](https://git-scm.com/book/en/v2/Git-Internals-Plumbing-and-Porcelain)
- [Original ShinkaEvolve Paper](https://arxiv.org/abs/...)
