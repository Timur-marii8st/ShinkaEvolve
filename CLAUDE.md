# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install (uv recommended)
uv venv --python 3.11 && source .venv/bin/activate
uv pip install -e .

# Install with optional dependencies
uv pip install -e ".[visual]"   # adds OpenCV + scikit-image
uv pip install -e ".[search]"   # adds Tavily premium search
uv pip install -e ".[all]"      # all optional deps

# Run evolution via Hydra CLI
shinka_launch variant=circle_packing_example
shinka_launch task=circle_packing database=island_large evolution=small_budget cluster=local

# Launch WebUI monitor
shinka_visualize --port 8888 --open

# Run all tests
pytest tests/

# Run a single test file
pytest tests/test_fitness_visual_vlm.py

# Run a single test by name
pytest tests/test_architect.py::TestArchitectAgent::test_name

# Lint/format (tools configured in pyproject.toml)
ruff check shinka/
black shinka/
```

API keys are loaded from `.env` in the working directory. The `shinka_launch` entry point is `shinka/launch_hydra.py`, registered via `pyproject.toml` script-files.

## Architecture

### Two Execution Modes

**1. Single-file Evolution (classic mode)**
`EvolutionRunner` (`shinka/core/runner.py`) manages the evolutionary loop. It:
- Maintains a `ProgramDatabase` with multiple evolutionary islands
- Samples parent programs via `PromptSampler`
- Generates code mutations using `LLMClient` (diff, full, or cross patches)
- Evaluates candidates by launching subprocess jobs via `JobScheduler`
- Optionally filters novelty via `NoveltyJudge` / `EnsembleNoveltyJudge`
- Persists results to SQLite via `ProgramDatabase`

**2. Project Mode (multi-agent)**
`ProjectOrchestrator` (`shinka/core/project_orchestrator.py`) coordinates four specialized agents:
- `ResearchAgent` (`shinka/agents/researcher.py`): Generates PRDs using DuckDuckGo/Tavily search + LLM
- `ArchitectAgent` (`shinka/agents/architect.py`): Analyzes PRD, selects or generates quality metrics, produces a `QualityContract`
- `OpenHandsDeveloper` (`shinka/agents/developer.py`): Implements features using OpenHands SDK
- `PredatorAgent` (`shinka/agents/predator.py`): Generates adversarial test suites

### Configuration System (Hydra)

All config lives under `configs/` as composable YAML groups:
- `configs/variant/` — preset experiment bundles (e.g. `circle_packing_example.yaml`)
- `configs/task/` — task-specific settings (eval program paths, LLM models)
- `configs/evolution/` — budget presets (small/medium/large)
- `configs/database/` — island settings (small/medium/large)
- `configs/cluster/` — execution backend (local, slurm_docker, slurm_conda, gcp)

`configs/config.yaml` defines defaults and composites them. `launch_hydra.py` instantiates `EvolutionRunner` from the resolved config.

### LLM Layer (`shinka/llm/`)

`LLMClient` is the unified interface. Model-specific query functions live in `shinka/llm/models/` (anthropic, openai, deepseek, gemini, openrouter). `EmbeddingClient` handles code similarity. `AsymmetricUCB` and `BanditBase` implement dynamic multi-armed bandit model selection.

### Fitness System (`shinka/core/fitness.py`)

`FitnessCalculator` computes a weighted sum of components:
- `test_pass_rate`, `test_improvement`, `code_coverage`, `syntax_valid`, `complexity_penalty` — code quality
- `quality_metrics` — from the `ArchitectAgent`'s `QualityContract`
- `visual_vlm_metrics` — VLM-based screenshot evaluation via `shinka/metrics/visual_vlm.py`

`FitnessWeights` auto-redistributes weights when components are unavailable.

### Metrics Registry (`shinka/metrics/`)

`MetricsRegistry` (singleton via `get_metrics_registry()`) lazily loads metric classes by category:
- `visual` — VisualEntropy, Symmetry, GiniCoefficient, EdgeDensity (require OpenCV)
- `usability` — FittsLaw, GOMS, ResponseTime, TimeToAction
- `engagement` — ProductEngagementScore, ChurnRate, SessionDuration, RetentionRate
- `game` — PacingRMSSD, ThreatLevel, ActionDensity, DeadZoneRatio, FlowState, Tension
- `visual_vlm` — VLM-based screenshot quality (requires Playwright + an LLM provider)

Custom metrics can be generated at runtime by `ArchitectAgent` via `MetricGenerator` (`shinka/agents/metric_generator.py`).

### Edit Operations (`shinka/edit/`)

Three patch strategies that the LLM can apply to programs:
- **diff** — unified diff format via `apply_diff_patch`
- **full** — full file replacement via `apply_full_patch`
- **cross** — crossover between two parent programs

`EVOLVE-BLOCK-START` / `EVOLVE-BLOCK-END` markers in source files designate regions that mutations may modify; `redact_immutable` strips non-evolvable sections before sending to LLMs.

### Launch Backends (`shinka/launch/`)

- `LocalJobConfig` — subprocess-based parallel execution
- `SlurmDockerJobConfig` / `SlurmCondaJobConfig` — HPC cluster execution via SLURM
- `DockerManager` (`shinka/launch/docker_manager.py`) — manages containers for visual testing sidecar

### Visual Testing (`shinka/visual_testing/`)

`VisualTester` orchestrates Playwright-based screenshot capture (`BrowserManager`) and `VLMEvaluator` for LLM-based scoring. Used in Project Mode when `use_visual_testing=True`.

### Utilities (`shinka/utils/`)

- `GitManager` — git operations for Project Mode (commit tracking, branch lineage)
- `RepoMapGenerator` — generates code structure maps for LLM context
- `load_programs_to_df` — loads evolution history from DB into Pandas DataFrames for analysis

### WebUI (`shinka/webui/`)

`shinka_visualize` serves `viz_tree.html` via `visualization.py` to display the evolution genealogy tree and metrics in real time, reading from the results SQLite database.

## Key Patterns

**Evaluation contract**: `evaluate.py` must accept `--program_path` and `--results_dir` CLI args, call `run_shinka_eval()`, and return metrics as `{"combined_score": float, "public": {...}, "private": {...}}`. Higher `combined_score` = better.

**Island-based diversity**: `ProgramDatabase` partitions the population into N islands. Migrations happen every `migration_interval` generations. This prevents premature convergence.

**Meta-recommendations**: If `meta_rec_interval` is set, `MetaSummarizer` periodically reviews the evolution history and injects high-level strategy suggestions into the mutation prompts.
