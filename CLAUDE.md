# CLAUDE.md — ShinkaEvolve (SozoShinka)

## Project Overview

ShinkaEvolve is a framework that combines Large Language Models (LLMs) with evolutionary algorithms for automated scientific discovery and code improvement. It maintains populations of programs that evolve over generations, using LLMs as intelligent mutation operators.

- **Language:** Python (>= 3.10, 3.11 recommended)
- **Package name:** `shinka`
- **License:** Apache 2.0
- **Config system:** Hydra 1.3.2

## Quick Reference

### Install

```bash
# Recommended: using uv
uv venv --python 3.11 && source .venv/bin/activate
uv pip install -e .

# With dev dependencies
uv pip install -e ".[dev]"

# Alternative: pip
pip install -e .
```

### Run Tests

```bash
pytest
pytest tests/test_edit_base.py
pytest tests/test_edit_circle.py
```

### Lint & Format

```bash
black .
isort .
flake8
ruff check .
```

### Run Examples

```bash
# CLI (Hydra-based)
shinka_launch variant=circle_packing_example
shinka_launch variant=agent_design_example
shinka_launch variant=novelty_generator_example

# Python API
python examples/circle_packing/run_evo.py

# WebUI visualization
shinka_visualize --port 8888 --open
```

## Repository Structure

```
shinka/                   # Main package
├── core/                 # Evolution engine (runner, sampler, summarizer, novelty_judge)
├── database/             # SQLite DB, island management, parent selection, archives
├── edit/                 # Code patch application (diff, full, cross patches)
├── launch/               # Job scheduling (local, slurm-docker, slurm-conda)
├── llm/                  # LLM client, embeddings, dynamic model sampling
│   └── models/           # LLM model definitions and registry
├── prompts/              # Prompt templates for mutation types
├── plots/                # Visualization (lineage trees, animations, pareto plots)
├── webui/                # Web interface for monitoring evolution runs
└── utils/                # General utilities, Hydra helpers, dataframe loading

configs/                  # Hydra configuration files
├── config.yaml           # Main config with defaults
├── cluster/              # Execution environment (local, gcp, remote)
├── database/             # Island topology (small, medium, large)
├── evolution/            # Evolution budgets (small, medium, large)
├── task/                 # Problem definitions (circle_packing, agent_design, etc.)
└── variant/              # Pre-configured experiment combinations

examples/                 # Example implementations
├── circle_packing/       # Geometric optimization (packing circles in a unit square)
├── adas_aime/            # Agent design for math reasoning tasks
├── ale_bench/            # Code optimization for competitive programming
└── novelty_generator/    # Creative output generation

docs/                     # User documentation
tests/                    # Unit tests (pytest)
```

## Architecture

### Core Data Flow

```
Task Config → Initial Program → LLM Mutations → Code Patching →
Evaluation → Metrics → Database Storage → Archive Management →
Island Migration → Next Generation
```

### Key Concepts

- **Islands:** Isolated sub-populations that evolve independently with periodic migration between them
- **Archives:** Elite solution storage per island for knowledge transfer
- **EVOLVE-BLOCK:** Code regions marked with `# EVOLVE-BLOCK-START` / `# EVOLVE-BLOCK-END` that the LLM is allowed to mutate
- **Patch types:** `diff` (local changes), `full` (complete replacement), `cross` (hybrid mutations combining two parents)
- **Dynamic sampling:** Bandit-based (AsymmetricUCB) model selection across multiple LLM providers

### Key Modules

| Module | Entry Points | Purpose |
|--------|-------------|---------|
| `core/runner.py` | `EvolutionRunner` | Main evolutionary loop |
| `core/sampler.py` | `Sampler` | Generates LLM prompts for mutations |
| `database/dbase.py` | `Database` | SQLite program storage and retrieval |
| `database/islands.py` | `Islands` | Island topology and migration |
| `llm/client.py` | `LLMClient` | Multi-provider LLM API wrapper |
| `llm/embedding.py` | `EmbeddingClient` | Code embedding generation |
| `edit/apply_diff.py` | `apply_diff_patch` | Diff-based code patching |
| `launch/scheduler.py` | `Scheduler` | Job scheduling and execution |

## Configuration

Hydra configs are composed from `configs/` subdirectories. Override any setting from CLI:

```bash
shinka_launch variant=circle_packing_example evolution.num_generations=50 database.num_islands=4
```

Key config groups:
- `evolution` — generations, parallel jobs, LLM models, patch types
- `database` — island count, archive size, migration interval, selection strategy
- `cluster` — execution environment (local/slurm)
- `task` — problem definition (initial code, eval script, metrics)

## LLM Provider Setup

The framework supports multiple LLM providers. Set API keys as environment variables:

- `OPENAI_API_KEY` — OpenAI models
- `ANTHROPIC_API_KEY` — Anthropic Claude models
- `GOOGLE_API_KEY` — Google Gemini models
- `OPENROUTER_API_KEY` — OpenRouter (aggregated access to multiple providers)

## Writing Examples / Tasks

Each task requires:
1. **Initial program** (`initial.py`) — starter code with `EVOLVE-BLOCK-START` / `EVOLVE-BLOCK-END` markers around mutable regions
2. **Evaluation script** (`evaluate.py`) — with `validation()`, `aggregation()`, and `get_kwargs()` functions
3. **Config** (`configs/task/<name>.yaml`) — Hydra task configuration pointing to the above files

## Development Notes

- No CI/CD pipeline currently configured (no `.github/workflows/`)
- Tests focus on code editing/patching logic (`tests/test_edit_*.py`)
- The project uses `setuptools` with `pyproject.toml` (PEP 517/518)
- Entry points: `shinka/shinka_launch` (CLI launcher) and `shinka/shinka_visualize` (WebUI)
- Results are written to `results/` directory (gitignored via patterns)
- Database uses SQLite — files are created at runtime in experiment output directories
