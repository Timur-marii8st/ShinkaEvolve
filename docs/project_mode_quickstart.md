# Project Mode Quick Start 🚀

## What is Project Mode?

**Project Mode** (Evo-Software-Factory) extends ShinkaEvolve to evolve **entire software projects** instead of single files. Each "individual" is now a complete git repository with multiple files, dependencies, and complex architectures.

### Key Differences

| Feature | Single-File Mode | Project Mode |
|---------|-----------------|--------------|
| **Genotype** | String of code | Git repository |
| **Mutations** | LLM text edits | Autonomous agent changes |
| **Evaluation** | Import & run function | Run tests in repo |
| **Storage** | Code in database | Git branch + commit hash |
| **Complexity** | Single algorithm | Multi-file projects |

## Quick Start

### 1. Install Dependencies

```bash
# Install ShinkaEvolve
pip install -e .

# Install OpenHands SDK (for autonomous agents)
pip install openhands-sdk
```

### 2. Set Environment Variables

```bash
# For Anthropic Claude
export DEVELOPER_LLM_API_KEY="your-anthropic-api-key"
export DEVELOPER_MODEL="anthropic/claude-sonnet-4-5-20250929"

# For OpenRouter (optional)
export DEVELOPER_LLM_BASE_URL="https://openrouter.ai/api/v1"
```

### 3. Run Demo

```bash
python examples/project_mode_demo.py
```

This will:
1. Create a simple Fibonacci calculator project
2. Evolve it over 5 generations
3. Use autonomous agents to improve the code
4. Save results to `results_project_demo/`

## How It Works

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Evolution Runner                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Generation 0 │→ │ Generation 1 │→ │ Generation N │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Git Manager                               │
│  • Create branches for each individual                       │
│  • Track lineage through commits                             │
│  • Manage repository state                                   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                OpenHands Developer Agent                     │
│  • Reads existing code                                       │
│  • Implements requested changes                              │
│  • Uses FileEditor, Terminal, TaskTracker tools              │
│  • Commits modifications                                     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Evaluation                                │
│  • Checkout git branch                                       │
│  • Run tests (pytest, unittest, etc.)                        │
│  • Collect metrics                                           │
│  • Store results in database                                 │
└─────────────────────────────────────────────────────────────┘
```

### Evolution Flow

1. **Initialization (Gen 0)**
   ```
   Template Project → Git Init → Initial Commit → Database Entry
   ```

2. **Mutation (Gen N)**
   ```
   Select Parent → Create Branch → Agent Modifies Code → Commit → Evaluate
   ```

3. **Selection**
   ```
   Run Tests → Calculate Fitness → Update Archive → Select Best
   ```

## Configuration

### Minimal Config

```python
from shinka.core.runner import EvolutionConfig

config = EvolutionConfig(
    project_mode=True,                    # Enable project mode
    project_template_path="./my_project", # Initial project
    use_openhands_agent=True,             # Use autonomous agent
    num_generations=10,
)
```

### Full Config

```python
config = EvolutionConfig(
    # Project mode settings
    project_mode=True,
    project_template_path="./templates/python_project",
    use_openhands_agent=True,
    agent_llm_config={
        "model": "anthropic/claude-sonnet-4-5-20250929",
        "api_key": "your-key",
        "base_url": None,  # Optional: OpenRouter URL
    },
    
    # Evolution parameters
    num_generations=20,
    max_parallel_jobs=4,
    max_patch_attempts=5,
    
    # LLM settings
    llm_models=["azure-gpt-4.1-mini"],
    llm_kwargs={"temperature": 0.7, "max_tokens": 4000},
    
    # Database
    results_dir="results_my_project",
)
```

## Example: Evolving a Python Package

### 1. Create Project Template

```bash
mkdir -p templates/math_lib
cd templates/math_lib
```

**main.py:**
```python
def add(a, b):
    return a + b

def multiply(a, b):
    return a * b
```

**tests/test_math.py:**
```python
from main import add, multiply

def test_add():
    assert add(2, 3) == 5

def test_multiply():
    assert multiply(2, 3) == 6
```

### 2. Create Evolution Script

**evolve_math_lib.py:**
```python
from shinka.core.runner import EvolutionRunner, EvolutionConfig
from shinka.database import DatabaseConfig
from shinka.launch import JobConfig

config = EvolutionConfig(
    project_mode=True,
    project_template_path="./templates/math_lib",
    use_openhands_agent=True,
    num_generations=10,
    results_dir="results_math_lib"
)

runner = EvolutionRunner(
    evo_config=config,
    job_config=JobConfig(job_type="local"),
    db_config=DatabaseConfig(db_path="evolution_db.sqlite")
)

runner.run()
```

### 3. Run Evolution

```bash
python evolve_math_lib.py
```

### 4. View Results

```bash
# Best solution
cd results_math_lib/best/

# View git history
git log --oneline --graph

# Compare generations
git diff gen_0 gen_5
```

## Advanced Features

### Custom Evaluation

Create `evaluate.py` in your project:

```python
def evaluate_project():
    """Custom evaluation logic."""
    import subprocess
    
    # Run tests
    result = subprocess.run(
        ["pytest", "tests/", "-v"],
        capture_output=True,
        text=True
    )
    
    # Calculate metrics
    metrics = {
        "test_pass_rate": 1.0 if result.returncode == 0 else 0.0,
        "combined_score": 100.0 if result.returncode == 0 else 0.0,
    }
    
    return {
        "correct": result.returncode == 0,
        "metrics": metrics
    }
```

### Multi-Language Projects

```python
config = EvolutionConfig(
    project_mode=True,
    language="python",  # or "cpp", "rust", "javascript"
    project_template_path="./templates/cpp_project",
    # ... other settings
)
```

### Parallel Evolution

```python
config = EvolutionConfig(
    project_mode=True,
    max_parallel_jobs=8,  # Run 8 individuals in parallel
    # ... other settings
)
```

## Troubleshooting

### OpenHands Not Available

**Error:**
```
OpenHands SDK not available. Developer agent will run in mock mode.
```

**Solution:**
```bash
pip install openhands-sdk
```

### Git Errors

**Error:**
```
Git command failed: fatal: not a git repository
```

**Solution:**
Ensure your template is not already a git repository. The system will initialize git automatically.

### LLM API Errors

**Error:**
```
LLM API key not provided
```

**Solution:**
```bash
export DEVELOPER_LLM_API_KEY="your-api-key"
```

## Next Steps

- 📖 Read the [full Project Mode documentation](project_mode.md)
- 🔧 Explore [configuration options](configuration.md)
- 🎨 Use the [WebUI](webui.md) to visualize evolution
- 🧪 Try evolving your own projects!

## Comparison with Single-File Mode

| Aspect | Single-File | Project Mode |
|--------|-------------|--------------|
| **Use Case** | Algorithm optimization | Full software evolution |
| **Complexity** | Low | High |
| **Setup** | Minimal | Requires template |
| **Evaluation** | Fast | Slower (full tests) |
| **Results** | Single optimized function | Complete project |
| **Best For** | Research, benchmarks | Real-world applications |

## FAQ

**Q: Can I use both modes in the same project?**  
A: Yes! Set `project_mode=False` for single-file evolution, `project_mode=True` for project evolution.

**Q: Do I need OpenHands SDK?**  
A: For full functionality, yes. Without it, the system runs in mock mode for testing.

**Q: Can I use local LLMs?**  
A: Yes! See [Local LLM Support](support_local_llm.md) for details.

**Q: How do I migrate existing single-file experiments?**  
A: The database auto-migrates. Old experiments continue to work. New experiments can use project mode.

**Q: What languages are supported?**  
A: Python, C++, Rust, JavaScript, and more. The agent can work with any language.

## Resources

- [OpenHands SDK](https://github.com/All-Hands-AI/OpenHands)
- [Git Documentation](https://git-scm.com/doc)
- [ShinkaEvolve Paper](https://arxiv.org/abs/2509.19349)
