import shutil
import uuid
import time
import asyncio
import logging
import yaml
from rich.logging import RichHandler
from rich.table import Table
from rich.console import Console
import rich.box
from typing import List, Optional, Union, cast
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, field, asdict
from subprocess import Popen
from shinka.launch import JobScheduler, JobConfig, ProcessWithLogging
from shinka.database import ProgramDatabase, DatabaseConfig, Program
from shinka.llm import (
    LLMClient,
    extract_between,
    EmbeddingClient,
    BanditBase,
    AsymmetricUCB,
)
from shinka.edit import (
    apply_diff_patch,
    apply_full_patch,
    summarize_diff,
    redact_immutable,
)
from shinka.core.sampler import PromptSampler
from shinka.core.summarizer import MetaSummarizer
from shinka.core.novelty_judge import NoveltyJudge
from shinka.core.ensemble_judge import EnsembleNoveltyJudge, VotingStrategy
from shinka.logo import print_gradient_logo

logger = logging.getLogger(__name__)

# Project mode imports (Evo-Software-Factory)
try:
    from shinka.agents import (
        ResearchAgent,
        OpenHandsDeveloper,
        PredatorAgent,
        ArchitectAgent,
    )
    from shinka.utils import GitManager
    from shinka.core.project_orchestrator import ProjectOrchestrator
    AGENTS_AVAILABLE = True
except ImportError:
    AGENTS_AVAILABLE = False
    logger.warning(
        "Project mode agents not available. "
        "Install required dependencies for project mode."
    )

FOLDER_PREFIX = "gen"
SENSITIVE_FIELD_MARKERS = (
    "api_key",
    "key",
    "token",
    "secret",
    "password",
    "passwd",
    "authorization",
)


@dataclass
class EvolutionConfig:
    task_sys_msg: Optional[str] = None
    patch_types: List[str] = field(default_factory=lambda: ["diff"])
    patch_type_probs: List[float] = field(default_factory=lambda: [1.0])
    num_generations: int = 10
    max_parallel_jobs: int = 2
    max_patch_resamples: int = 3
    max_patch_attempts: int = 5
    job_type: str = "local"
    language: str = "python"
    llm_models: List[str] = field(default_factory=lambda: ["azure-gpt-4.1-mini"])
    llm_dynamic_selection: Optional[Union[str, BanditBase]] = None
    llm_dynamic_selection_kwargs: dict = field(default_factory=lambda: {})
    llm_kwargs: dict = field(default_factory=lambda: {})
    meta_rec_interval: Optional[int] = None
    meta_llm_models: Optional[List[str]] = None
    meta_llm_kwargs: dict = field(default_factory=lambda: {})
    meta_max_recommendations: int = 5
    embedding_model: Optional[str] = None
    init_program_path: Optional[str] = "initial.py"
    results_dir: Optional[str] = None
    max_novelty_attempts: int = 3
    code_embed_sim_threshold: float = 1.0
    novelty_llm_models: Optional[List[str]] = None
    novelty_llm_kwargs: dict = field(default_factory=lambda: {})
    novelty_llm_weights: Optional[List[float]] = None  # Weights for ensemble judges
    novelty_voting_strategy: str = "weighted_average"  # weighted_average, majority, unanimous
    novelty_decision_threshold: float = 0.5  # Threshold for accepting novelty
    use_ensemble_judge: bool = False  # Use ensemble judge instead of single LLM
    use_async_judges: bool = True  # Use async queries for parallel execution
    use_text_feedback: bool = False
    
    # Project mode settings (Evo-Software-Factory)
    project_mode: bool = False  # Enable project evolution instead of single file
    project_template_path: Optional[str] = None  # Path to initial project template
    use_openhands_agent: bool = False  # Use OpenHands SDK for mutations
    use_research_agent: bool = False  # Use Research Agent for PRD generation
    use_predator_agent: bool = False  # Use Predator Agent for test generation
    agent_llm_config: dict = field(default_factory=lambda: {})  # Config for agent LLM
    project_language: str = "python"  # Language for project mode
    project_domain: Optional[str] = None  # Domain for research agent (web, ml, cli, library)
    use_visual_testing: bool = True  # Enable visual testing in project mode flows
    visual_testing_strategy: str = "always"  # always, hybrid, final_only, never
    visual_vlm_provider: str = "openai"
    visual_vlm_model: Optional[str] = None
    visual_test_buttons: bool = True
    visual_test_responsive: bool = True
    visual_max_buttons_per_page: int = 10
    visual_app_port: int = 3000
    visual_healthcheck_timeout: int = 60
    visual_healthcheck_interval: int = 2
    visual_fail_as_zero: bool = True
    visual_default_routes: List[str] = field(default_factory=lambda: ["/"])
    dangerous_allow_host_execution: bool = False


@dataclass
class RunningJob:
    """Represents a running job in the queue."""

    job_id: Union[str, Popen, ProcessWithLogging]
    exec_fname: str
    results_dir: str
    start_time: float
    generation: int
    parent_id: Optional[str]
    archive_insp_ids: List[str]
    top_k_insp_ids: List[str]
    code_diff: Optional[str]
    meta_patch_data: Optional[dict]
    code_embedding: List[float] = field(default_factory=list)
    embed_cost: float = 0.0
    novelty_cost: float = 0.0


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in SENSITIVE_FIELD_MARKERS)


def _redact_sensitive_values(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if _is_sensitive_key(str(k)):
                out[k] = "***REDACTED***"
            else:
                out[k] = _redact_sensitive_values(v)
        return out
    if isinstance(obj, list):
        return [_redact_sensitive_values(v) for v in obj]
    if isinstance(obj, tuple):
        return tuple(_redact_sensitive_values(v) for v in obj)
    return obj


class EvolutionRunner:
    def __init__(
        self,
        evo_config: EvolutionConfig,
        job_config: JobConfig,
        db_config: DatabaseConfig,
        verbose: bool = True,
    ):
        self.evo_config = evo_config
        self.job_config = job_config
        self.db_config = db_config
        self.verbose = verbose

        print_gradient_logo((255, 0, 0), (255, 255, 255))
        if evo_config.results_dir is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.results_dir = f"results_{timestamp}"
        else:
            self.results_dir = Path(evo_config.results_dir)

        if self.verbose:
            # Create log file path in results directory
            log_filename = f"{self.results_dir}/evolution_run.log"
            Path(self.results_dir).mkdir(parents=True, exist_ok=True)

            # Set up logging with both console and file handlers
            logging.basicConfig(
                level=logging.INFO,
                format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
                handlers=[
                    RichHandler(
                        show_time=False, show_level=False, show_path=False
                    ),  # Console output (clean)
                    logging.FileHandler(
                        log_filename, mode="a", encoding="utf-8"
                    ),  # File output (detailed)
                ],
            )

            # Also log the initial setup information
            logger.info("=" * 80)
            start_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            logger.info(f"Evolution run started at {start_time}")
            logger.info(f"Results directory: {self.results_dir}")
            logger.info(f"Log file: {log_filename}")
            logger.info("=" * 80)

        # Check if we are resuming a run
        resuming_run = False
        db_path = Path(f"{self.results_dir}/{db_config.db_path}")
        if self.evo_config.results_dir is not None and db_path.exists():
            resuming_run = True

        # Initialize LLM selection strategy
        if evo_config.llm_dynamic_selection is None:
            self.llm_selection = None
        elif isinstance(evo_config.llm_dynamic_selection, BanditBase):
            self.llm_selection = evo_config.llm_dynamic_selection
        elif (evo_config.llm_dynamic_selection.lower() == "ucb") or (
            evo_config.llm_dynamic_selection.lower() == "ucb1"
        ):
            self.llm_selection = AsymmetricUCB(
                arm_names=evo_config.llm_models,
                **evo_config.llm_dynamic_selection_kwargs,
            )
        else:
            raise ValueError("Invalid llm_dynamic_selection")

        # Initialize database and scheduler
        if (
            evo_config.job_type == "local"
            and not evo_config.dangerous_allow_host_execution
        ):
            raise ValueError(
                "Refusing host execution with job_type='local'. "
                "Set evo_config.dangerous_allow_host_execution=true only in a "
                "trusted, isolated environment."
            )

        db_config.db_path = str(db_path)
        # Pass embedding_model as-is (can be None to disable embeddings)
        self.db = ProgramDatabase(
            config=db_config, embedding_model=evo_config.embedding_model
        )
        self.scheduler = JobScheduler(
            job_type=evo_config.job_type,
            config=job_config,  # type: ignore
            verbose=verbose,
        )

        self.llm = LLMClient(
            model_names=evo_config.llm_models,
            model_selection=self.llm_selection,
            **evo_config.llm_kwargs,
            verbose=verbose,
        )
        if evo_config.embedding_model is not None:
            self.embedding = EmbeddingClient(
                model_name=evo_config.embedding_model,
                verbose=verbose,
            )
        else:
            self.embedding = None

        if evo_config.meta_llm_models is not None:
            self.meta_llm = LLMClient(
                model_names=evo_config.meta_llm_models,
                **evo_config.meta_llm_kwargs,
                verbose=verbose,
            )
        else:
            self.meta_llm = None

        if evo_config.novelty_llm_models is not None:
            self.novelty_llm = LLMClient(
                model_names=evo_config.novelty_llm_models,
                **evo_config.novelty_llm_kwargs,
                verbose=verbose,
            )
        else:
            self.novelty_llm = None

        # Initialize PromptSampler for handling LLM code prompts
        self.prompt_sampler = PromptSampler(
            task_sys_msg=evo_config.task_sys_msg,
            language=evo_config.language,
            patch_types=evo_config.patch_types,
            patch_type_probs=evo_config.patch_type_probs,
            use_text_feedback=evo_config.use_text_feedback,
        )

        # Initialize MetaSummarizer for meta-recommendations
        self.meta_summarizer = MetaSummarizer(
            meta_llm_client=self.meta_llm,
            language=evo_config.language,
            use_text_feedback=evo_config.use_text_feedback,
            max_recommendations=evo_config.meta_max_recommendations,
        )

        # Initialize NoveltyJudge (single or ensemble)
        if evo_config.use_ensemble_judge and evo_config.novelty_llm_models:
            # Use ensemble judge with multiple LLMs
            try:
                voting_strategy = VotingStrategy(evo_config.novelty_voting_strategy)
            except ValueError:
                logger.warning(
                    f"Invalid voting strategy '{evo_config.novelty_voting_strategy}', "
                    "using weighted_average"
                )
                voting_strategy = VotingStrategy.WEIGHTED_AVERAGE
            
            self.novelty_judge = EnsembleNoveltyJudge(
                judge_models=evo_config.novelty_llm_models,
                judge_weights=evo_config.novelty_llm_weights,
                voting_strategy=voting_strategy,
                decision_threshold=evo_config.novelty_decision_threshold,
                llm_kwargs=evo_config.novelty_llm_kwargs,
                language=evo_config.language,
                similarity_threshold=evo_config.code_embed_sim_threshold,
                max_novelty_attempts=evo_config.max_novelty_attempts,
                verbose=verbose
            )
            
            if verbose:
                logger.info(
                    f"Initialized Ensemble Novelty Judge with "
                    f"{len(evo_config.novelty_llm_models)} judges, "
                    f"strategy: {voting_strategy.value}"
                )
        else:
            # Use single LLM judge (backward compatible)
            self.novelty_judge = NoveltyJudge(
                novelty_llm_client=self.novelty_llm,
                language=evo_config.language,
                similarity_threshold=evo_config.code_embed_sim_threshold,
                max_novelty_attempts=evo_config.max_novelty_attempts,
            )
            
            if verbose:
                logger.info("Initialized Single Novelty Judge")

        # Initialize project mode agents (Evo-Software-Factory)
        self.git_manager: Optional[GitManager] = None
        self.research_agent: Optional[ResearchAgent] = None
        self.architect_agent: Optional[ArchitectAgent] = None
        self.developer_agent: Optional[OpenHandsDeveloper] = None
        self.predator_agent: Optional[PredatorAgent] = None
        self.project_orchestrator: Optional[ProjectOrchestrator] = None
        
        if evo_config.project_mode:
            if not AGENTS_AVAILABLE:
                raise ValueError(
                    "Project mode enabled but agents not available. "
                    "Please install required dependencies."
                )
            
            logger.info("Initializing project mode agents...")
            
            # Initialize Git Manager
            self.git_manager = GitManager(verbose=verbose)
            
            # Initialize Research Agent if enabled
            if evo_config.use_research_agent:
                self.research_agent = ResearchAgent(
                    llm_client=self.llm if evo_config.agent_llm_config.get("use_main_llm") else None,
                    verbose=verbose
                )
                logger.info("Research Agent initialized")

            # Initialize Architect Agent (optional, used by ProjectOrchestrator)
            self.architect_agent = ArchitectAgent(
                llm_client=self.llm if evo_config.agent_llm_config.get("use_main_llm") else None,
            )
            logger.info("Architect Agent initialized")
            
            # Initialize Developer Agent if enabled
            if evo_config.use_openhands_agent:
                self.developer_agent = OpenHandsDeveloper(
                    llm_config=evo_config.agent_llm_config,
                    verbose=verbose
                )
                logger.info("Developer Agent initialized")
            
            # Initialize Predator Agent if enabled
            if evo_config.use_predator_agent:
                self.predator_agent = PredatorAgent(
                    llm_client=self.llm if evo_config.agent_llm_config.get("use_main_llm") else None,
                    verbose=verbose
                )
                logger.info("Predator Agent initialized")

            self.project_orchestrator = ProjectOrchestrator(
                git_manager=self.git_manager,
                research_agent=self.research_agent,
                architect_agent=self.architect_agent,
                developer_agent=self.developer_agent,
                predator_agent=self.predator_agent,
                results_dir=str(self.results_dir),
                use_quality_metrics=True,
                use_visual_testing=evo_config.use_visual_testing,
                visual_testing_strategy=evo_config.visual_testing_strategy,
                vlm_provider=evo_config.visual_vlm_provider,
                vlm_model=evo_config.visual_vlm_model,
                visual_test_buttons=evo_config.visual_test_buttons,
                visual_test_responsive=evo_config.visual_test_responsive,
                visual_max_buttons_per_page=evo_config.visual_max_buttons_per_page,
                visual_app_port=evo_config.visual_app_port,
                visual_healthcheck_timeout=evo_config.visual_healthcheck_timeout,
                visual_healthcheck_interval=evo_config.visual_healthcheck_interval,
                visual_fail_as_zero=evo_config.visual_fail_as_zero,
                visual_default_routes=evo_config.visual_default_routes,
                verbose=verbose,
            )
            logger.info("Project Orchestrator initialized")
            
            logger.info("Project mode agents initialized successfully")

        # Initialize rich console for formatted output
        self.console = Console()

        if self.evo_config.language == "cuda":
            self.lang_ext = "cu"
        elif self.evo_config.language == "cpp":
            self.lang_ext = "cpp"
        elif self.evo_config.language == "python":
            self.lang_ext = "py"
        elif self.evo_config.language == "rust":
            self.lang_ext = "rs"
        elif self.evo_config.language == "swift":
            self.lang_ext = "swift"
        elif self.evo_config.language in ["json", "json5"]:
            self.lang_ext = "json"
        else:
            msg = f"Language {self.evo_config.language} not supported"
            raise ValueError(msg)

        # Queue for managing parallel jobs
        self.running_jobs: List[RunningJob] = []
        self.best_program_id: Optional[str] = None
        self.next_generation_to_submit = 0

        if resuming_run:
            self.completed_generations = self.db.last_iteration + 1
            self.next_generation_to_submit = self.completed_generations
            logger.info("=" * 80)
            logger.info("RESUMING PREVIOUS EVOLUTION RUN")
            logger.info("=" * 80)
            logger.info(
                f"Resuming evolution from: {self.results_dir}\n"
                f"Found {self.completed_generations} "
                "previously completed generations."
            )
            logger.info("=" * 80)
            self._update_best_solution()
            # Restore meta memory state when resuming
            self._restore_meta_memory()
        else:
            self.completed_generations = 0

        # Save experiment configuration to a YAML file
        self._save_experiment_config(evo_config, job_config, db_config)

    def _save_experiment_config(
        self,
        evo_config: EvolutionConfig,
        job_config: JobConfig,
        db_config: DatabaseConfig,
    ) -> None:
        """Save experiment configuration to a YAML file."""
        config_data = {
            "evolution_config": asdict(evo_config),
            "job_config": asdict(job_config),
            "database_config": asdict(db_config),
            "timestamp": datetime.now().isoformat(),
            "results_directory": str(self.results_dir),
        }
        config_data = _redact_sensitive_values(config_data)

        config_path = Path(self.results_dir) / "experiment_config.yaml"
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with config_path.open("w", encoding="utf-8") as f:
            yaml.dump(config_data, f, default_flow_style=False, indent=2)

        logger.info(f"Experiment configuration saved to {config_path}")

    def run(self):
        """Run evolution with parallel job queue."""
        max_jobs = self.evo_config.max_parallel_jobs
        target_gens = self.evo_config.num_generations
        logger.info(
            f"Starting evolution with {max_jobs} parallel jobs, "
            f"target: {target_gens} generations"
        )

        # First, run generation 0 sequentially to populate the database
        if self.completed_generations == 0 and target_gens > 0:
            logger.info("Running generation 0 sequentially to initialize database...")
            self._run_generation_0()
            self.completed_generations = 1
            self.next_generation_to_submit = 1
            logger.info(f"Completed generation 0, total: 1/{target_gens}")

        # Now start parallel execution for remaining generations
        if self.completed_generations < target_gens:
            logger.info("Starting parallel execution for remaining generations...")

            # Main loop: monitor jobs and submit new ones
            while (
                self.completed_generations < target_gens or len(self.running_jobs) > 0
            ):
                # Check for completed jobs
                completed_jobs = self._check_completed_jobs()

                # Process completed jobs
                if completed_jobs:
                    for job in completed_jobs:
                        self._process_completed_job(job)

                    # Update completed generations count
                    self._update_completed_generations()

                    if self.verbose:
                        logger.info(
                            f"Processed {len(completed_jobs)} jobs. "
                            f"Total completed generations: "
                            f"{self.completed_generations}/{target_gens}"
                        )

                # Check if we've completed all generations
                if self.completed_generations >= target_gens:
                    logger.info("All generations completed, exiting...")
                    break

                # Submit new jobs to fill the queue (only if we have capacity)
                if (
                    len(self.running_jobs) < max_jobs
                    and self.next_generation_to_submit < target_gens
                ):
                    self._submit_new_job()

                # Wait a bit before checking again
                time.sleep(2)

            # All jobs are now handled by the main loop above

        # Perform final meta summary for any remaining unprocessed programs
        best_program = self.db.get_best_program()
        self.meta_summarizer.perform_final_summary(str(self.results_dir), best_program)

        # Save final meta memory state
        self._save_meta_memory()

        self.db.print_summary()
        logger.info(f"Evolution completed! {self.completed_generations} generations")
        logger.info("=" * 80)
        end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.info(f"Evolution run ended at {end_time}")
        logger.info("=" * 80)

    def generate_initial_program(self):
        """Generate initial program with LLM, with retries."""
        llm_kwargs = self.llm.get_kwargs()

        sys_msg, user_msg = self.prompt_sampler.initial_program_prompt()
        msg_history = []
        total_costs = 0.0

        for attempt in range(self.evo_config.max_patch_attempts):
            response = self.llm.query(
                msg=user_msg,
                system_msg=sys_msg,
                llm_kwargs=llm_kwargs,
                msg_history=msg_history,
            )
            if response is None or response.content is None:
                if self.verbose:
                    logger.info(
                        f"  INITIAL PROGRAM ATTEMPT {attempt + 1}/"
                        f"{self.evo_config.max_patch_attempts} "
                        "FAILURE. Error: LLM response content was None."
                    )
                if attempt < self.evo_config.max_patch_attempts - 1:
                    user_msg = (
                        "The previous response was empty. Please try again "
                        "and provide the full code."
                    )
                    if response and response.new_msg_history:
                        msg_history = response.new_msg_history
                    continue
                else:
                    break

            total_costs += response.cost or 0
            initial_code = extract_between(
                response.content,
                f"```{self.evo_config.language}",
                "```",
                False,
            )

            if initial_code:
                patch_name = extract_between(
                    response.content, "<NAME>", "</NAME>", False
                )
                patch_description = extract_between(
                    response.content, "<DESCRIPTION>", "</DESCRIPTION>", False
                )
                if self.evo_config.language == "python":
                    comment_char = "#"
                else:
                    comment_char = "//"

                initial_code = (
                    f"{comment_char} EVOLVE-BLOCK-START\n"
                    f"{initial_code}\n"
                    f"{comment_char} EVOLVE-BLOCK-END\n"
                )

                if self.verbose:
                    logger.info(
                        f"  INITIAL PROGRAM ATTEMPT {attempt + 1}/"
                        f"{self.evo_config.max_patch_attempts} "
                        "SUCCESS."
                    )
                return initial_code, patch_name, patch_description, total_costs
            else:  # code extraction failed
                if self.verbose:
                    logger.info(
                        f"  INITIAL PROGRAM ATTEMPT {attempt + 1}/"
                        f"{self.evo_config.max_patch_attempts} "
                        "FAILURE. Error: Could not extract code from response."
                    )
                if attempt < self.evo_config.max_patch_attempts - 1:
                    user_msg = (
                        "Could not extract code from your last response. "
                        "Please make sure to enclose the code in "
                        "`<CODE>`...`</CODE>` tags."
                    )
                    msg_history = response.new_msg_history
                else:  # last attempt
                    break

        raise ValueError(
            "LLM failed to generate a valid initial program after "
            f"{self.evo_config.max_patch_attempts} attempts."
        )

    def _run_generation_0(self):
        """Setup and run generation 0 to initialize the database."""
        # Check if project mode is enabled
        if self.evo_config.project_mode:
            self._run_generation_0_project_mode()
            return
        
        # Original single-file mode
        initial_dir = f"{self.results_dir}/{FOLDER_PREFIX}_0"
        Path(initial_dir).mkdir(parents=True, exist_ok=True)
        exec_fname = f"{initial_dir}/main.{self.lang_ext}"
        results_dir = f"{self.results_dir}/{FOLDER_PREFIX}_0/results"
        Path(results_dir).mkdir(parents=True, exist_ok=True)

        api_costs = 0.0
        patch_name = "initial_program"
        patch_description = "Initial program from file."
        patch_type = "init"

        if self.evo_config.init_program_path:
            if self.verbose:
                logger.info(
                    f"Copying initial program from {self.evo_config.init_program_path}"
                )
            shutil.copy(self.evo_config.init_program_path, exec_fname)
        else:
            if self.verbose:
                logger.info(
                    "`init_program_path` not provided, "
                    "generating initial program with LLM..."
                )
            initial_code, patch_name, patch_description, api_costs = (
                self.generate_initial_program()
            )
            with open(exec_fname, "w", encoding="utf-8") as f:
                f.write(initial_code)

            if self.verbose:
                logger.info(f"Initial program generated and saved to {exec_fname}")

        # Run the evaluation synchronously
        results, rtime = self.scheduler.run(exec_fname, results_dir)

        code_embedding, e_cost = self.get_code_embedding(exec_fname)

        # Read the evaluated code for database insertion
        try:
            evaluated_code = Path(exec_fname).read_text(encoding="utf-8")
        except Exception as e:
            logger.warning(f"Could not read code for job {exec_fname}. Error: {e}")
            evaluated_code = ""

        correct_val = False
        metrics_val = {}
        stdout_log = ""
        stderr_log = ""
        if results:
            correct_val = results.get("correct", {}).get("correct", False)
            metrics_val = results.get("metrics", {})
            stdout_log = results.get("stdout_log", "")
            stderr_log = results.get("stderr_log", "")

        combined_score = metrics_val.get("combined_score", 0.0)
        public_metrics = metrics_val.get("public", {})
        private_metrics = metrics_val.get("private", {})
        text_feedback = metrics_val.get("text_feedback", "")

        # Add the program to the database
        db_program = Program(
            id=str(uuid.uuid4()),
            code=evaluated_code,
            language=self.evo_config.language,
            parent_id=None,
            generation=0,
            archive_inspiration_ids=[],
            top_k_inspiration_ids=[],
            code_diff=None,
            embedding=code_embedding,
            correct=correct_val,
            combined_score=combined_score,
            public_metrics=public_metrics,
            private_metrics=private_metrics,
            text_feedback=text_feedback,
            metadata={
                "compute_time": rtime,
                "api_costs": api_costs,
                "embed_cost": e_cost,
                "novelty_cost": 0.0,  # No novelty cost for generation 0
                "patch_type": patch_type,
                "patch_name": patch_name,
                "patch_description": patch_description,
                "stdout_log": stdout_log,
                "stderr_log": stderr_log,
            },
        )

        self.db.add(db_program, verbose=True)
        if self.llm_selection is not None:
            self.llm_selection.set_baseline_score(
                db_program.combined_score if correct_val else 0.0,
            )
        self.db.save()
        self._update_best_solution()

        # Add the evaluated program to meta memory tracking
        self.meta_summarizer.add_evaluated_program(db_program)

        # Check if we should update meta memory after adding this program
        if self.meta_summarizer.should_update_meta(self.evo_config.meta_rec_interval):
            logger.info(
                f"Updating meta memory after processing "
                f"{len(self.meta_summarizer.evaluated_since_last_meta)} programs..."
            )
            best_program = self.db.get_best_program()
            updated_recs, meta_cost = self.meta_summarizer.update_meta_memory(
                best_program
            )
            if updated_recs:
                # Write meta output file for generation 0
                self.meta_summarizer.write_meta_output(str(self.results_dir))
                # Store meta cost for tracking
                if meta_cost > 0:
                    logger.info(
                        f"Meta recommendation generation cost: ${meta_cost:.4f}"
                    )
                    # Add meta cost to this program's metadata (the one that triggered the update)
                    if db_program.metadata is None:
                        db_program.metadata = {}
                    db_program.metadata["meta_cost"] = meta_cost
                    # Update the program in the database with the new metadata
                    import json

                    metadata_json = json.dumps(db_program.metadata)
                    self.db.cursor.execute(
                        "UPDATE programs SET metadata = ? WHERE id = ?",
                        (metadata_json, db_program.id),
                    )
                    self.db.conn.commit()

        # Save meta memory state after each job completion
        self._save_meta_memory()

    def _update_completed_generations(self):
        """
        Update the count of completed generations from the database.
        A generation `g` is considered complete if all generations from 0..g
        have at least one program in the database. This ensures the count
        advances sequentially without gaps.
        """
        last_gen = self.db.last_iteration
        if last_gen == -1:
            self.completed_generations = 0
            return

        # Check for contiguous generations from 0 up to last_gen
        completed_up_to = 0
        for i in range(last_gen + 1):
            if self.db.get_programs_by_generation(i):
                completed_up_to = i + 1
            else:
                # Found a gap, so contiguous sequence is broken
                self.completed_generations = completed_up_to
                return

        self.completed_generations = completed_up_to

    def _submit_new_job(self):
        """Submit a new job to the queue."""
        current_gen = self.next_generation_to_submit

        if current_gen >= self.evo_config.num_generations:
            return

        self.next_generation_to_submit += 1

        exec_fname = (
            f"{self.results_dir}/{FOLDER_PREFIX}_{current_gen}/main.{self.lang_ext}"
        )
        results_dir = f"{self.results_dir}/{FOLDER_PREFIX}_{current_gen}/results"
        Path(results_dir).mkdir(parents=True, exist_ok=True)

        # Get current meta-recommendations for this job
        meta_recs, meta_summary, meta_scratch = self.meta_summarizer.get_current()

        # Sample parent and inspiration programs
        if current_gen == 0:
            parent_id = None
            archive_insp_ids = []
            top_k_insp_ids = []
            code_diff = None
            meta_patch_data = {}
            # Initial program already copied in setup_initial_program
        else:
            api_costs = 0
            embed_cost = 0
            novelty_cost = 0.0
            novelty_checks_performed = 0
            # Loop over novelty attempts
            for nov_attempt in range(self.evo_config.max_novelty_attempts):
                # Loop over patch resamples - including parents
                for resample in range(self.evo_config.max_patch_resamples):
                    (
                        parent_program,
                        archive_programs,
                        top_k_programs,
                    ) = self.db.sample(
                        target_generation=current_gen,
                        novelty_attempt=nov_attempt + 1,
                        max_novelty_attempts=self.evo_config.max_novelty_attempts,
                        resample_attempt=resample + 1,
                        max_resample_attempts=self.evo_config.max_patch_resamples,
                    )
                    archive_insp_ids = [p.id for p in archive_programs]
                    top_k_insp_ids = [p.id for p in top_k_programs]
                    parent_id = parent_program.id
                    
                    # Run patch (project mode or traditional)
                    if self.evo_config.project_mode:
                        # Project mode: use agent-based mutation
                        repo_path = f"{self.results_dir}/{FOLDER_PREFIX}_{current_gen}/project"
                        code_diff, meta_patch_data, num_applied_attempt = self._run_project_mutation(
                            parent_program,
                            current_gen,
                            exec_fname,
                            repo_path
                        )
                    else:
                        # Traditional mode: patch single file
                        code_diff, meta_patch_data, num_applied_attempt = self.run_patch(
                            parent_program,
                            archive_programs,
                            top_k_programs,
                            current_gen,
                            novelty_attempt=nov_attempt + 1,
                            resample_attempt=resample + 1,
                        )
                    
                    api_costs += meta_patch_data["api_costs"]
                    if (
                        meta_patch_data["error_attempt"] is None
                        and num_applied_attempt > 0
                    ):
                        meta_patch_data["api_costs"] = api_costs
                        break

                # Get the code embedding for the evaluated code
                code_embedding, e_cost = self.get_code_embedding(exec_fname)
                embed_cost += e_cost

                if not code_embedding:
                    self.novelty_judge.log_novelty_skip_message("no embedding")
                    break

                # Use NoveltyJudge for novelty assessment with rejection sampling
                if self.novelty_judge.should_check_novelty(
                    code_embedding, current_gen, parent_program, self.db
                ):
                    # For ensemble judge, pass use_async parameter
                    if isinstance(self.novelty_judge, EnsembleNoveltyJudge):
                        should_accept, novelty_metadata = (
                            self.novelty_judge.assess_novelty_with_rejection_sampling(
                                exec_fname, code_embedding, parent_program, self.db,
                                use_async=self.evo_config.use_async_judges
                            )
                        )
                    else:
                        should_accept, novelty_metadata = (
                            self.novelty_judge.assess_novelty_with_rejection_sampling(
                                exec_fname, code_embedding, parent_program, self.db
                            )
                        )

                    # Update costs and metadata from novelty assessment
                    novelty_cost += novelty_metadata.get("novelty_total_cost", 0.0)
                    novelty_checks_performed = novelty_metadata.get(
                        "novelty_checks_performed", 0
                    )
                    novelty_explanation = novelty_metadata.get(
                        "novelty_explanation", ""
                    )

                    if should_accept:
                        break
                    # If not accepted, continue to next attempt (rejection sampling)
                else:
                    if not self.db.island_manager or not hasattr(
                        self.db.island_manager, "are_all_islands_initialized"
                    ):
                        self.novelty_judge.log_novelty_skip_message("no island manager")
                    elif not self.db.island_manager.are_all_islands_initialized():
                        self.novelty_judge.log_novelty_skip_message(
                            "not all islands initialized yet"
                        )
                    break

        # Add meta-recommendations/summary/scratchpad to meta_patch_data
        if meta_recs is not None:
            meta_patch_data["meta_recommendations"] = meta_recs
            meta_patch_data["meta_summary"] = meta_summary
            meta_patch_data["meta_scratch_pad"] = meta_scratch

        # Add novelty check information to meta_patch_data if any checks were performed
        if current_gen > 0 and novelty_checks_performed > 0:
            meta_patch_data["novelty_checks_performed"] = novelty_checks_performed
            meta_patch_data["novelty_cost"] = novelty_cost
            meta_patch_data["novelty_explanation"] = novelty_explanation

        # Submit the job asynchronously
        job_id = self.scheduler.submit_async(exec_fname, results_dir)

        # Add to running jobs queue
        running_job = RunningJob(
            job_id=job_id,
            exec_fname=exec_fname,
            results_dir=results_dir,
            start_time=time.time(),
            generation=current_gen,
            parent_id=parent_id,
            archive_insp_ids=archive_insp_ids,
            top_k_insp_ids=top_k_insp_ids,
            code_diff=code_diff,
            meta_patch_data=meta_patch_data,
            code_embedding=code_embedding,
            embed_cost=embed_cost,
            novelty_cost=novelty_cost,
        )
        self.running_jobs.append(running_job)

        if self.verbose:
            logger.info(
                f"Submitted job for generation {current_gen}, "
                f"queue size: {len(self.running_jobs)}"
            )

    def _check_completed_jobs(self) -> List[RunningJob]:
        """Check for completed jobs and return them."""
        completed = []
        still_running = []

        for job in self.running_jobs:
            is_running = self.scheduler.check_job_status(job)
            if not is_running:
                # Job completed
                if self.verbose:
                    logger.info(f"Job {job.job_id} completed!")
                completed.append(job)
            else:
                # Job still running
                still_running.append(job)

        self.running_jobs = still_running
        return completed

    def _process_completed_job(self, job: RunningJob):
        """Process a completed job and add results to database."""
        end_time = time.time()
        rtime = end_time - job.start_time

        # Get job results
        results = self.scheduler.get_job_results(job.job_id, job.results_dir)

        # Read the evaluated code
        try:
            evaluated_code = Path(job.exec_fname).read_text(encoding="utf-8")
        except Exception as e:
            logger.warning(f"Could not read code for job {job.job_id}. Error: {e}")
            evaluated_code = ""

        # Use pre-computed embedding and novelty costs
        code_embedding = job.code_embedding
        e_cost = job.embed_cost
        n_cost = job.novelty_cost
        if self.verbose:
            logger.debug(
                f"=> Using pre-computed embedding for job {job.job_id}, "
                f"embed cost: {e_cost:.4f}, novelty cost: {n_cost:.4f}"
            )

        correct_val = False
        metrics_val = {}
        stdout_log = ""
        stderr_log = ""
        if results:
            correct_val = results.get("correct", {}).get("correct", False)
            metrics_val = results.get("metrics", {})
            stdout_log = results.get("stdout_log", "")
            stderr_log = results.get("stderr_log", "")

        combined_score = metrics_val.get("combined_score", 0.0)
        public_metrics = metrics_val.get("public", {})
        private_metrics = metrics_val.get("private", {})
        text_feedback = metrics_val.get("text_feedback", "")
        original_combined_score = combined_score

        # Project mode: extract git info from metadata
        repo_path = None
        git_branch = None
        git_commit = None
        artifacts = {}
        parent_program = self.db.get(job.parent_id) if job.parent_id else None
        
        if self.evo_config.project_mode and job.meta_patch_data:
            git_commit = job.meta_patch_data.get("git_commit")
            git_branch = job.meta_patch_data.get("git_branch")
            repo_path = f"{self.results_dir}/{FOLDER_PREFIX}_{job.generation}/project"
            
            # Get parent artifacts
            if parent_program and parent_program.artifacts:
                artifacts = parent_program.artifacts.copy()
            
            # Update artifacts with new info
            if "dev_log" in job.meta_patch_data:
                artifacts["dev_log"] = job.meta_patch_data["dev_log"]
            if "modified_files" in job.meta_patch_data:
                artifacts["modified_files"] = job.meta_patch_data["modified_files"]
            if job.meta_patch_data.get("visual_testing") is not None:
                artifacts["visual_testing"] = job.meta_patch_data["visual_testing"]

        visual_vlm_score = None
        if job.meta_patch_data and job.meta_patch_data.get("visual_testing"):
            visual_vlm_score = (
                job.meta_patch_data["visual_testing"]
                .get("overall_scores", {})
                .get("average")
            )

        # Recompute fitness in project mode so visual testing always influences score.
        if self.evo_config.project_mode:
            visual_vlm_results = None
            if job.meta_patch_data:
                visual_vlm_results = job.meta_patch_data.get("visual_testing")

            recomputed = self._recompute_project_fitness(
                metrics_val=metrics_val,
                correct_val=correct_val,
                parent_program=parent_program,
                visual_vlm_results=visual_vlm_results,
            )
            if recomputed:
                combined_score = recomputed["fitness"]
                private_metrics = private_metrics or {}
                private_metrics["fitness_components"] = recomputed["components"]
                private_metrics["original_combined_score"] = original_combined_score
                if self.verbose:
                    logger.info(
                        "Project fitness recomputed in runner: "
                        f"original={original_combined_score:.4f}, "
                        f"recomputed={combined_score:.4f}"
                    )

        # Add the program to the database
        db_program = Program(
            id=str(uuid.uuid4()),
            code=evaluated_code,
            language=self.evo_config.language,
            parent_id=job.parent_id,
            generation=job.generation,
            archive_inspiration_ids=job.archive_insp_ids,
            top_k_inspiration_ids=job.top_k_insp_ids,
            code_diff=job.code_diff,
            embedding=code_embedding,
            correct=correct_val,
            combined_score=combined_score,
            public_metrics=public_metrics,
            private_metrics=private_metrics,
            text_feedback=text_feedback,
            # Project mode fields
            repo_path=repo_path,
            git_branch=git_branch,
            git_commit=git_commit,
            artifacts=artifacts if artifacts else None,
            metadata={
                "compute_time": rtime,
                **(job.meta_patch_data or {}),
                "embed_cost": e_cost,
                "novelty_cost": n_cost,
                "stdout_log": stdout_log,
                "stderr_log": stderr_log,
                "visual_vlm_score": visual_vlm_score,
            },
        )
        self.db.add(db_program, verbose=True)

        # Add the evaluated program to meta memory tracking
        self.meta_summarizer.add_evaluated_program(db_program)

        # Check if we should update meta memory after adding this program
        if self.meta_summarizer.should_update_meta(self.evo_config.meta_rec_interval):
            logger.info(
                f"Updating meta memory after processing "
                f"{len(self.meta_summarizer.evaluated_since_last_meta)} programs..."
            )
            best_program = self.db.get_best_program()
            updated_recs, meta_cost = self.meta_summarizer.update_meta_memory(
                best_program
            )
            if updated_recs:
                # Write meta output file using accumulated program count
                self.meta_summarizer.write_meta_output(str(self.results_dir))
                # Store meta cost for tracking
                if meta_cost > 0:
                    logger.info(
                        f"Meta recommendation generation cost: ${meta_cost:.4f}"
                    )
                    # Add meta cost to this program's metadata (the one that triggered the update)
                    if db_program.metadata is None:
                        db_program.metadata = {}
                    db_program.metadata["meta_cost"] = meta_cost
                    # Update the program in the database with the new metadata
                    import json

                    metadata_json = json.dumps(db_program.metadata)
                    self.db.cursor.execute(
                        "UPDATE programs SET metadata = ? WHERE id = ?",
                        (metadata_json, db_program.id),
                    )
                    self.db.conn.commit()

        if self.llm_selection is not None:
            if "model_name" not in db_program.metadata:
                logger.warning(
                    "No model_name found in program metadata, "
                    "unable to update model selection algorithm."
                )
            else:
                parent = (
                    self.db.get(db_program.parent_id) if db_program.parent_id else None
                )
                baseline = parent_program.combined_score if parent_program else None
                reward = db_program.combined_score if correct_val else None
                model_name = db_program.metadata["model_name"]
                result = self.llm_selection.update(
                    arm=model_name,
                    reward=reward,
                    baseline=baseline,
                )
                if result and self.verbose:
                    normalized_score, baseline = result

                    def fmt(x):
                        return f"{x:.4f}" if isinstance(x, (float, int)) else "None"

                    logger.debug(
                        f"==> UPDATED LLM SELECTION: model: "
                        f"{model_name.split('/')[-1][-25:]}..., "
                        f"score: {fmt(normalized_score)}, "
                        f"raw score: {fmt(reward)}, baseline: {fmt(baseline)}"
                    )
                    self.llm_selection.print_summary()

        self.db.save()
        self._update_best_solution()

        # Note: Meta summarization check is now done after completed generations
        # are updated in the main loop to ensure correct timing

        # Save meta memory state after each job completion
        self._save_meta_memory()

    def _recompute_project_fitness(
        self,
        metrics_val: dict,
        correct_val: bool,
        parent_program: Optional[Program],
        visual_vlm_results: Optional[dict],
    ) -> Optional[dict]:
        """
        Recompute project-mode fitness using FitnessCalculator.

        Returns:
            dict {"fitness": float, "components": dict} or None on failure.
        """
        if not self.project_orchestrator:
            return None

        calculator = self.project_orchestrator.fitness_calculator

        try:
            # Prefer explicit test result payload from evaluator.
            test_results = metrics_val.get("test_results")
            if not isinstance(test_results, dict):
                passed = metrics_val.get("tests_passed")
                total = metrics_val.get("tests_total")

                # Fallback: binary signal if evaluator doesn't provide test counts.
                if passed is None or total is None:
                    passed = 1 if correct_val else 0
                    total = 1

                passed = int(passed)
                total = max(int(total), 1)
                failed = max(total - passed, 0)
                test_results = {"passed": passed, "failed": failed, "total": total}

            parent_test_results = None
            if parent_program and parent_program.artifacts:
                parent_test_results = parent_program.artifacts.get("test_results")
                if not isinstance(parent_test_results, dict):
                    parent_test_results = None

            coverage_data = metrics_val.get("coverage_data")
            if not isinstance(coverage_data, dict):
                coverage_data = metrics_val.get("coverage")
            if isinstance(coverage_data, (int, float)):
                coverage_data = {
                    "line_coverage": float(coverage_data),
                    "branch_coverage": float(coverage_data),
                }
            if not isinstance(coverage_data, dict):
                coverage_data = None

            code_metrics = metrics_val.get("code_metrics")
            if not isinstance(code_metrics, dict):
                code_metrics = None

            quality_metrics_results = metrics_val.get("quality_metrics_results")
            if not isinstance(quality_metrics_results, dict):
                quality_metrics_results = metrics_val.get("quality_metrics")
            if not isinstance(quality_metrics_results, dict):
                quality_metrics_results = None

            fitness, components = calculator.calculate(
                test_results=test_results,
                parent_test_results=parent_test_results,
                code_metrics=code_metrics,
                coverage_data=coverage_data,
                quality_metrics_results=quality_metrics_results,
                visual_vlm_results=visual_vlm_results,
            )
            return {"fitness": fitness, "components": components.to_dict()}
        except Exception as exc:
            logger.warning(f"Project fitness recomputation failed: {exc}")
            return None

    def _update_best_solution(self):
        """Checks and updates the best program."""
        best_programs = self.db.get_top_programs(n=1, correct_only=True)
        if not best_programs:
            if self.verbose:
                logger.debug(
                    "No correct programs found yet, cannot determine best solution."
                )
            return

        best_program = best_programs[0]

        if best_program.id == self.best_program_id:
            return  # No change

        self.best_program_id = best_program.id

        source_dir = f"{self.results_dir}/{FOLDER_PREFIX}_{best_program.generation}"
        best_dir = Path(self.results_dir) / "best"

        if best_dir.exists():
            shutil.rmtree(best_dir)

        shutil.copytree(source_dir, best_dir)

        if self.verbose:
            logger.info(
                f"New best program found: gen {best_program.generation}, "
                f"id {best_program.id[:6]}... "
                f"Copied to {best_dir}"
            )

    def run_patch(
        self,
        parent_program: Program,
        archive_programs: List[Program],
        top_k_programs: List[Program],
        generation: int,
        novelty_attempt: int = 1,
        resample_attempt: int = 1,
    ) -> tuple[Optional[str], dict, int]:
        """Run patch generation for a specific generation."""
        max_patch_attempts = self.evo_config.max_patch_attempts
        if self.verbose:
            logger.info(
                f"Edit Cycle {generation} -> {generation + 1}, "
                f"Max Patch Attempts: {max_patch_attempts}"
            )
        # Get current meta recommendations
        meta_recs, _, _ = self.meta_summarizer.get_current()
        # Construct edit / code change message
        patch_sys, patch_msg, patch_type = self.prompt_sampler.sample(
            parent=parent_program,
            archive_inspirations=archive_programs,
            top_k_inspirations=top_k_programs,
            meta_recommendations=meta_recs,
        )

        if patch_type in ["full", "cross"]:
            apply_patch = apply_full_patch
        elif patch_type == "diff":
            apply_patch = apply_diff_patch
        elif patch_type == "paper":
            raise NotImplementedError("Paper edit not implemented.")
            # apply_patch = apply_paper_patch
        else:
            raise ValueError(f"Invalid patch type: {patch_type}")

        total_costs = 0
        msg_history = []
        llm_kwargs = self.llm.get_kwargs()
        if self.llm_selection is not None:
            model_name = llm_kwargs["model_name"]
            self.llm_selection.update_submitted(model_name)
        code_diff = None  # Initialize code_diff
        num_applied_attempt = 0  # Initialize num_applied_attempt
        error_attempt = (
            "Max attempts reached without successful patch."  # Default error
        )
        patch_name = None
        patch_description = None
        output_path_attempt = None
        patch_txt_attempt = None
        patch_path = None
        diff_summary = {}

        for patch_attempt in range(max_patch_attempts):
            response = self.llm.query(
                msg=patch_msg,
                system_msg=patch_sys,
                msg_history=msg_history,
                llm_kwargs=llm_kwargs,
            )
            # print(response.content)
            if response is None or response.content is None:
                if self.verbose:
                    logger.info(
                        f"  PATCH ATTEMPT {patch_attempt + 1}/{max_patch_attempts} FAILURE. "
                        f"Error: LLM response content was None."
                    )
                # Prepare for next attempt or exit
                error_attempt = "LLM response content was None."
                num_applied_attempt = 0
                patch_txt_attempt = None
                if patch_attempt < max_patch_attempts - 1:
                    patch_msg = (
                        "The previous attempt to get an edit was not "
                        "successful because the LLM response was empty. "
                        "Try again."
                    )
                    if response:
                        msg_history = response.new_msg_history
                    continue
                else:  # Last attempt
                    break

            total_costs += response.cost  # Acc. cost
            patch_name = extract_between(
                response.content,
                "<NAME>",
                "</NAME>",
                False,
            )
            patch_description = extract_between(
                response.content,
                "<DESCRIPTION>",
                "</DESCRIPTION>",
                False,
            )

            # Apply the code patch (diff/full rewrite)
            (
                _,
                num_applied_attempt,
                output_path_attempt,
                error_attempt,
                patch_txt_attempt,
                patch_path,
            ) = apply_patch(
                original_str=parent_program.code,
                patch_str=response.content,
                patch_dir=f"{self.results_dir}/{FOLDER_PREFIX}_{generation}",
                language=self.evo_config.language,
                verbose=False,
            )

            if error_attempt is None and num_applied_attempt > 0:
                if patch_path:  # Ensure patch_path is not None
                    diff_summary = summarize_diff(
                        str(patch_path)
                    )  # Convert Path to str
                if self.verbose:
                    logger.info(
                        f"  PATCH ATTEMPT {patch_attempt + 1}/{max_patch_attempts} SUCCESS. "
                        f"Output: {output_path_attempt}, "
                        f"Patches Applied: {num_applied_attempt}."
                    )

                code_diff = patch_txt_attempt
                break  # Break from patch attempts
            else:
                error_str = (
                    str(error_attempt) if error_attempt else "No changes applied."
                )
                patch_msg = (
                    "The previous edit was not successful."
                    + " This was the error message: \n\n"
                    + error_str
                    + "\n\n Try again."
                )
                if self.verbose:
                    logger.info(
                        f"  PATCH ATTEMPT {patch_attempt + 1}/{max_patch_attempts} FAILURE. "
                        f"Error: '{error_str}', "
                        f"Patches Applied: {num_applied_attempt}."
                    )
                msg_history = response.new_msg_history
                code_diff = None
                if patch_attempt == max_patch_attempts - 1:  # Last attempt failed
                    # error_attempt is already set from apply_patch or default
                    pass

        # Only consider the diff summary for the original source file
        original_filename = f"original.{self.lang_ext}"
        if original_filename in diff_summary:
            diff_summary = diff_summary[original_filename]

        meta_edit_data = {
            "patch_type": patch_type,
            "api_costs": total_costs,
            "num_applied": num_applied_attempt,
            "patch_name": patch_name,
            "patch_description": patch_description,
            "error_attempt": error_attempt,
            "novelty_attempt": novelty_attempt,
            "resample_attempt": resample_attempt,
            "patch_attempt": patch_attempt + 1,
            **llm_kwargs,
            "llm_result": response.to_dict() if response else None,
            "diff_summary": diff_summary,
        }
        if self.verbose and num_applied_attempt > 0:
            self._print_metadata_table(meta_edit_data, generation)
        # Delete generation from meta_edit_data
        return code_diff, meta_edit_data, num_applied_attempt

    def get_code_embedding(self, exec_fname: str, program: Optional[Program] = None) -> tuple[List[float], float]:
        """
        Get the embedding of the code.
        
        Args:
            exec_fname: Path to executable file
            program: Optional Program object (for Project Mode with git info)
            
        Returns:
            Tuple of (embedding, cost)
        """
        # Project Mode: use diff summary for embedding
        if self.evo_config.project_mode and program and program.repo_path:
            return self.get_project_embedding(program)
        
        # Traditional Mode: embed single file
        # Read the evaluated code
        try:
            evaluated_code = Path(exec_fname).read_text(encoding="utf-8")
        except Exception as e:
            logger.warning(f"Could not read code for job {exec_fname}. Error: {e}")
            evaluated_code = ""
        if evaluated_code != "":
            # Get the embedding of the initial program
            try:
                if self.embedding is not None:
                    redacted_code = redact_immutable(evaluated_code, no_state=True)
                    if self.verbose:
                        logger.debug(
                            "=> EMBED: Code length - "
                            f"Original: {len(evaluated_code)} - "
                            f"Redacted: {len(redacted_code)}"
                        )

                    embedding_result, e_cost = self.embedding.get_embedding(
                        redacted_code
                    )
                else:
                    if self.verbose:
                        logger.debug("=> EMBED: No embedding model configured.")
                    embedding_result = []
                    e_cost = 0.0
                code_embedding = cast(List[float], embedding_result)
            except Exception as e:
                logger.warning(f"Could not embed code for job {exec_fname}. Error: {e}")
                code_embedding = []
                e_cost = 0.0
        else:
            code_embedding = []
            e_cost = 0.0
        return code_embedding, e_cost
    
    def get_project_embedding(self, program: Program) -> tuple[List[float], float]:
        """
        Get embedding for Project Mode using diff summary.
        
        Instead of embedding entire codebase (50k+ tokens), we:
        1. Get git diff from parent
        2. Summarize diff using cheap LLM (~200 tokens)
        3. Embed the summary
        
        This reduces cost by 90% while maintaining semantic accuracy.
        
        Args:
            program: Program object with git info
            
        Returns:
            Tuple of (embedding, cost)
        """
        if not program.repo_path or not program.parent_id:
            # No parent or repo - return empty embedding
            logger.debug("No parent or repo for project embedding")
            return [], 0.0
        
        try:
            # Get parent program
            parent = self.db.get_program(program.parent_id)
            if not parent or not parent.git_commit:
                logger.debug("No parent commit for diff")
                return [], 0.0
            
            # Get git diff
            if not self.git_manager:
                logger.warning("Git manager not available for project embedding")
                return [], 0.0
            
            self.git_manager.repo_path = program.repo_path
            diff = self.git_manager.get_diff_between_commits(
                parent.git_commit,
                program.git_commit
            )
            
            if not diff or len(diff.strip()) < 10:
                logger.debug("Empty or trivial diff")
                return [], 0.0
            
            # Summarize diff using cheap LLM
            from shinka.core.diff_summary import DiffSummarizer
            
            # Initialize diff summarizer with cheap model
            diff_summarizer = DiffSummarizer(
                llm_client=None,  # Will create default
                model_name="deepseek/deepseek-v3",  # Cheap model
                cache_dir=Path(self.results_dir) / "diff_cache",
                enable_cache=True
            )
            
            # Get PRD as context
            context = program.artifacts.get("prd", "") if program.artifacts else ""
            
            # Summarize diff
            summary = diff_summarizer.summarize(diff, context=context[:500])
            
            if self.verbose:
                logger.info(
                    f"=> EMBED (Project): Diff summary - "
                    f"{summary.files_changed} files, "
                    f"+{summary.lines_added}/-{summary.lines_deleted} lines"
                )
                logger.debug(f"Summary: {summary.summary}")
            
            # Embed the summary
            if self.embedding is not None:
                embedding_text = summary.to_embedding_text()
                embedding_result, e_cost = self.embedding.get_embedding(embedding_text)
                code_embedding = cast(List[float], embedding_result)
                
                # Store summary in program metadata for reference
                if program.metadata is None:
                    program.metadata = {}
                program.metadata['diff_summary'] = summary.to_dict()
                
                return code_embedding, e_cost
            else:
                logger.debug("No embedding model configured")
                return [], 0.0
                
        except Exception as e:
            logger.error(f"Failed to get project embedding: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return [], 0.0

    def _print_metadata_table(self, meta_data: dict, generation: int):
        """Display metadata in a formatted rich table."""
        # Create title with generation and attempt information
        title_parts = ["[bold magenta]Patch Metadata"]

        # Add generation if present
        if generation is not None:
            title_parts.append(
                f" - Gen {generation}/{self.evo_config.num_generations} - Novelty: {meta_data['novelty_attempt']}/{self.evo_config.max_novelty_attempts} - Resample: {meta_data['resample_attempt']}/{self.evo_config.max_patch_resamples} - Patch: {meta_data['patch_attempt']}/{self.evo_config.max_patch_attempts}"
            )

        # Add attempt information if present
        if all(
            key in meta_data
            for key in [
                "novelty_attempt",
                "resample_attempt",
                "patch_attempt",
                "generation",
            ]
        ):
            title_parts.append(
                f" (Novelty: {meta_data['novelty_attempt']}, "
                f"Resample: {meta_data['resample_attempt']}, "
                f"Patch: {meta_data['patch_attempt']})"
            )

        title_parts.append("[/bold magenta]")
        table = Table(
            title="".join(title_parts),
            show_header=True,
            header_style="bold cyan",
            border_style="magenta",
            box=rich.box.ROUNDED,
            width=120,  # Match display.py table width
        )
        table.add_column("Field", style="cyan bold", no_wrap=True, width=25)
        table.add_column("Value", style="green", overflow="fold", width=90)

        # Define display order and formatting for specific fields
        display_order = [
            "patch_type",
            "patch_name",
            "patch_description",
            "num_applied",
            "api_costs",
            "error_attempt",
        ]

        # Add ordered fields first
        for field_name in display_order:
            if field_name in meta_data:
                value = meta_data[field_name]
                if value is None:
                    formatted_value = "[dim]None[/dim]"
                elif field_name == "api_costs":
                    formatted_value = f"${value:.4f}"
                elif field_name == "error_attempt" and value is None:
                    formatted_value = "[green]Success[/green]"
                elif field_name == "error_attempt":
                    formatted_value = (
                        f"[red]{str(value)[:100]}...[/red]"
                        if len(str(value)) > 100
                        else f"[red]{value}[/red]"
                    )
                else:
                    formatted_value = str(value)

                table.add_row(field_name, formatted_value)

        # Add remaining fields (excluding llm_result, diff_summary, and header info)
        skip_fields = set(
            display_order
            + [
                "llm_result",
                "diff_summary",
                "generation",
                "novelty_attempt",
                "resample_attempt",
                "patch_attempt",
            ]
        )
        for field_key, field_value in meta_data.items():
            if field_key not in skip_fields:
                if field_value is None:
                    formatted_value = "[dim]None[/dim]"
                else:
                    formatted_value = (
                        str(field_value)[:100] + "..."
                        if len(str(field_value)) > 100
                        else str(field_value)
                    )
                table.add_row(field_key, formatted_value)

        # Add diff summary if available
        if "diff_summary" in meta_data and meta_data["diff_summary"]:
            diff_summary = meta_data["diff_summary"]
            if isinstance(diff_summary, dict):
                summary_text = ""
                for k, v in diff_summary.items():
                    summary_text += f"{k}: {v}; "
                table.add_row("diff_summary", summary_text.strip())
            else:
                table.add_row("diff_summary", str(diff_summary)[:200])

        self.console.print(table)

    def _save_meta_memory(self) -> None:
        """Save the meta memory state to disk."""
        meta_memory_path = Path(self.results_dir) / "meta_memory.json"
        self.meta_summarizer.save_meta_state(str(meta_memory_path))

    def _restore_meta_memory(self) -> None:
        """Restore the meta memory state from disk."""
        meta_memory_path = Path(self.results_dir) / "meta_memory.json"

        if self.verbose:
            logger.info(f"Attempting to restore meta memory from: {meta_memory_path}")

        success = self.meta_summarizer.load_meta_state(str(meta_memory_path))
        if success:
            logger.info("Successfully restored meta memory state")
        else:
            if meta_memory_path.exists():
                logger.warning(
                    f"Meta memory file exists but failed to load: {meta_memory_path}"
                )
            else:
                logger.info("No previous meta memory state found - starting fresh")

    # ========================================================================
    # PROJECT MODE METHODS (Evo-Software-Factory)
    # ========================================================================

    def _run_generation_0_project_mode(self):
        """
        Initialize generation 0 in project mode.
        
        Workflow:
        1. Research Agent generates PRD (if enabled)
        2. Copy or create project template
        3. Initialize git repository
        4. Developer Agent implements initial version (if enabled)
        5. Predator Agent generates tests (if enabled)
        6. Run evaluation
        7. Store in database
        """
        logger.info("=" * 80)
        logger.info("PROJECT MODE: Initializing Generation 0")
        logger.info("=" * 80)
        
        initial_dir = f"{self.results_dir}/{FOLDER_PREFIX}_0"
        Path(initial_dir).mkdir(parents=True, exist_ok=True)
        repo_path = f"{initial_dir}/project"
        results_dir = f"{initial_dir}/results"
        Path(results_dir).mkdir(parents=True, exist_ok=True)
        
        api_costs = 0.0
        artifacts = {}
        current_commit = None
        bootstrap_via_orchestrator = False
        
        if self.project_orchestrator:
            logger.info("Step 1: Bootstrapping Generation 0 via ProjectOrchestrator...")
            project_idea = self.evo_config.agent_llm_config.get(
                "project_idea",
                "Create a software project",
            )
            init_result = self.project_orchestrator.initialize_generation_zero(
                project_idea=project_idea,
                project_language=self.evo_config.project_language,
                project_domain=self.evo_config.project_domain,
                template_path=self.evo_config.project_template_path,
            )
            if not init_result.success or not init_result.new_program:
                raise ValueError(
                    f"ProjectOrchestrator initialization failed: {init_result.error_message}"
                )
            bootstrap_via_orchestrator = True
            repo_path = init_result.new_program.repo_path or repo_path
            prd_content = init_result.prd
            artifacts = init_result.new_program.artifacts.copy()
            current_commit = init_result.new_program.git_commit
            logger.info(
                f"ProjectOrchestrator bootstrap complete. Repo: {repo_path}, "
                f"commit: {current_commit}"
            )
        
        # Step 1: Research Agent - Generate PRD
        prd_content = None if not bootstrap_via_orchestrator else prd_content
        if (
            not bootstrap_via_orchestrator
            and self.evo_config.use_research_agent
            and self.research_agent
        ):
            logger.info("Step 1: Generating PRD with Research Agent...")
            
            # Get project idea from config or use default
            project_idea = self.evo_config.agent_llm_config.get(
                "project_idea",
                "Create a software project"
            )
            
            research_result = self.research_agent.research_project(
                project_idea=project_idea,
                target_language=self.evo_config.project_language,
                domain=self.evo_config.project_domain
            )
            
            if research_result.success:
                prd_content = research_result.prd
                artifacts["prd"] = prd_content
                artifacts["competitors"] = research_result.competitors
                artifacts["tech_stack"] = research_result.tech_stack
                
                # Save PRD to file
                prd_path = Path(initial_dir) / "PRD.md"
                prd_path.write_text(prd_content, encoding="utf-8")
                logger.info(f"PRD generated and saved to {prd_path}")
            else:
                logger.warning(f"PRD generation failed: {research_result.error_message}")
                prd_content = "# Project Requirements\n\nImplement core functionality."
        
        # Step 2: Setup project template
        if not bootstrap_via_orchestrator:
            logger.info("Step 2: Setting up project template...")
        if not bootstrap_via_orchestrator and self.evo_config.project_template_path:
            # Copy existing template
            logger.info(f"Copying template from {self.evo_config.project_template_path}")
            shutil.copytree(self.evo_config.project_template_path, repo_path)
        elif not bootstrap_via_orchestrator:
            # Create minimal template
            logger.info("Creating minimal project template...")
            Path(repo_path).mkdir(parents=True, exist_ok=True)
            
            # Create basic structure
            if self.evo_config.project_language == "python":
                (Path(repo_path) / "main.py").write_text(
                    "# Main implementation\n\ndef main():\n    pass\n\nif __name__ == '__main__':\n    main()\n",
                    encoding="utf-8"
                )
                (Path(repo_path) / "README.md").write_text(
                    "# Project\n\nGeneration 0 - Initial implementation\n",
                    encoding="utf-8"
                )
        
        # Step 3: Initialize git repository
        if not bootstrap_via_orchestrator:
            logger.info("Step 3: Initializing git repository...")
            self.git_manager.init_repository(repo_path)
            
            # Initial commit
            initial_commit = self.git_manager.commit_changes(
                repo_path,
                message="Generation 0: Initial project setup",
                allow_empty=True
            )
            current_commit = initial_commit
            logger.info(f"Initial commit: {initial_commit}")
        
        # Step 4: Developer Agent - Implement features
        if self.evo_config.use_openhands_agent and self.developer_agent:
            logger.info("Step 4: Implementing features with Developer Agent...")
            
            task_description = "Implement the initial version of the project"
            if prd_content:
                task_description += f" based on the PRD:\n\n{prd_content[:500]}..."
            
            dev_result = self.developer_agent.execute(
                repo_path=repo_path,
                task_description=task_description,
                context=prd_content
            )
            
            if dev_result.success:
                logger.info(f"Developer Agent completed. Modified {len(dev_result.modified_files)} files")
                artifacts["dev_log"] = dev_result.conversation_log
                artifacts["modified_files"] = dev_result.modified_files
                
                # Commit changes
                dev_commit = self.git_manager.commit_changes(
                    repo_path,
                    message="Generation 0: Initial implementation by Developer Agent"
                )
                logger.info(f"Development commit: {dev_commit}")
                api_costs += dev_result.api_cost
            else:
                logger.warning(f"Developer Agent failed: {dev_result.error_message}")
        
        # Step 5: Predator Agent - Generate tests
        test_suites = []
        if self.evo_config.use_predator_agent and self.predator_agent and prd_content:
            logger.info("Step 5: Generating adversarial tests with Predator Agent...")
            
            test_result = self.predator_agent.generate_tests(
                prd=prd_content,
                target_language=self.evo_config.project_language,
                test_types=["unit"],
                coverage_target=0.8
            )
            
            if test_result.success:
                logger.info(f"Generated {test_result.total_tests} tests in {len(test_result.test_suites)} suites")
                test_suites = test_result.test_suites
                artifacts["test_suites"] = [
                    {
                        "name": suite.name,
                        "type": suite.test_type,
                        "framework": suite.framework,
                        "test_count": self.predator_agent._count_tests_in_suite(suite)
                    }
                    for suite in test_suites
                ]
                
                # Save test suites
                tests_dir = Path(repo_path) / "tests"
                for suite in test_suites:
                    self.predator_agent.save_test_suite(suite, str(tests_dir))
                
                # Commit tests
                test_commit = self.git_manager.commit_changes(
                    repo_path,
                    message="Generation 0: Add adversarial tests from Predator Agent"
                )
                logger.info(f"Tests commit: {test_commit}")
            else:
                logger.warning(f"Test generation failed: {test_result.error_message}")
        
        # Step 6: Run evaluation
        logger.info("Step 6: Running evaluation...")
        
        # For project mode, we need to run the evaluation script
        # This depends on the project structure
        exec_fname = self._find_main_file(repo_path)
        results, rtime = self.scheduler.run(exec_fname, results_dir)
        
        # Step 7: Store in database
        logger.info("Step 7: Storing results in database...")
        
        # Get code embedding (use main file or concatenate key files)
        code_embedding, e_cost = self.get_code_embedding(exec_fname)
        api_costs += e_cost
        
        # Read evaluated code
        try:
            evaluated_code = Path(exec_fname).read_text(encoding="utf-8")
        except Exception as e:
            logger.warning(f"Could not read code: {e}")
            evaluated_code = ""
        
        # Extract results
        correct_val = False
        metrics_val = {}
        stdout_log = ""
        stderr_log = ""
        if results:
            correct_val = results.get("correct", {}).get("correct", False)
            metrics_val = results.get("metrics", {})
            stdout_log = results.get("stdout_log", "")
            stderr_log = results.get("stderr_log", "")
        
        combined_score = metrics_val.get("combined_score", 0.0)
        public_metrics = metrics_val.get("public", {})
        private_metrics = metrics_val.get("private", {})
        text_feedback = metrics_val.get("text_feedback", "")
        
        # Get current commit
        current_commit = current_commit or self.git_manager.get_current_commit(repo_path)
        
        # Create program entry
        db_program = Program(
            id=str(uuid.uuid4()),
            code=evaluated_code,
            language=self.evo_config.project_language,
            parent_id=None,
            generation=0,
            archive_inspiration_ids=[],
            top_k_inspiration_ids=[],
            code_diff=None,
            embedding=code_embedding,
            correct=correct_val,
            combined_score=combined_score,
            public_metrics=public_metrics,
            private_metrics=private_metrics,
            text_feedback=text_feedback,
            # Project mode fields
            repo_path=repo_path,
            git_branch="main",
            git_commit=current_commit,
            artifacts=artifacts,
            metadata={
                "compute_time": rtime,
                "api_costs": api_costs,
                "embed_cost": e_cost,
                "novelty_cost": 0.0,
                "patch_type": "init_project",
                "patch_name": "initial_project",
                "patch_description": "Initial project setup with agents",
                "stdout_log": stdout_log,
                "stderr_log": stderr_log,
                "project_mode": True,
                "test_count": sum(len(suite.test_code.split("def test_")) - 1 for suite in test_suites) if test_suites else 0
            },
        )
        
        self.db.add(db_program, verbose=True)
        if self.llm_selection is not None:
            self.llm_selection.set_baseline_score(
                db_program.combined_score if correct_val else 0.0,
            )
        self.db.save()
        self._update_best_solution()
        
        # Add to meta memory
        self.meta_summarizer.add_evaluated_program(db_program)
        
        # Check meta update
        if self.meta_summarizer.should_update_meta(self.evo_config.meta_rec_interval):
            logger.info("Updating meta memory...")
            best_program = self.db.get_best_program()
            updated_recs, meta_cost = self.meta_summarizer.update_meta_memory(best_program)
            if updated_recs:
                self.meta_summarizer.write_meta_output(str(self.results_dir))
                if meta_cost > 0:
                    logger.info(f"Meta cost: ${meta_cost:.4f}")
        
        self._save_meta_memory()
        
        logger.info("=" * 80)
        logger.info("PROJECT MODE: Generation 0 completed successfully")
        logger.info(f"Repository: {repo_path}")
        logger.info(f"Commit: {current_commit}")
        logger.info(f"Score: {combined_score:.4f}")
        logger.info("=" * 80)

    def _find_main_file(self, repo_path: str) -> str:
        """Find the main executable file in the project."""
        repo = Path(repo_path)
        
        # Common main file names by language
        main_files = {
            "python": ["main.py", "app.py", "__main__.py", "run.py"],
            "javascript": ["index.js", "main.js", "app.js"],
            "typescript": ["index.ts", "main.ts", "app.ts"],
        }
        
        candidates = main_files.get(self.evo_config.project_language, ["main.py"])
        
        for candidate in candidates:
            main_file = repo / candidate
            if main_file.exists():
                return str(main_file)
        
        # Fallback: find any file with the right extension
        extensions = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts",
        }
        ext = extensions.get(self.evo_config.project_language, ".py")
        
        for file in repo.rglob(f"*{ext}"):
            if not file.name.startswith("test_") and not file.name.startswith("__"):
                return str(file)
        
        raise ValueError(f"Could not find main file in {repo_path}")

    def _run_project_mutation(
        self,
        parent_program: Program,
        generation: int,
        exec_fname: str,
        repo_path: str
    ) -> tuple[Optional[str], dict, int]:
        """
        Run mutation for project mode.
        
        Instead of patching a single file, this:
        1. Checks out parent's git commit
        2. Uses Developer Agent to implement changes
        3. Commits changes
        4. Returns diff and metadata
        """
        logger.info(f"PROJECT MODE: Running mutation for generation {generation}")
        
        api_costs = 0.0
        
        # Step 1: Checkout parent commit
        if parent_program.git_commit:
            logger.info(f"Checking out parent commit: {parent_program.git_commit}")
            self.git_manager.checkout_commit(repo_path, parent_program.git_commit)
        
        # Step 2: Create new branch for this generation
        branch_name = f"gen_{generation}"
        self.git_manager.create_branch(repo_path, branch_name, parent_program.git_commit)
        logger.info(f"Created branch: {branch_name}")
        
        # Step 3: Use Developer Agent to implement changes
        if self.developer_agent:
            # Get PRD from parent artifacts
            prd_content = parent_program.artifacts.get("prd", "") if parent_program.artifacts else ""
            
            # Generate mutation task
            task_description = self._generate_mutation_task(parent_program, prd_content)
            
            logger.info("Executing Developer Agent for mutation...")
            dev_result = self.developer_agent.execute(
                repo_path=repo_path,
                task_description=task_description,
                context=prd_content
            )
            
            if dev_result.success:
                logger.info(f"Developer Agent completed. Modified {len(dev_result.modified_files)} files")
                api_costs += dev_result.api_cost
                
                # Commit changes
                commit_hash = self.git_manager.commit_changes(
                    repo_path,
                    message=f"Generation {generation}: {task_description[:100]}"
                )
                logger.info(f"Mutation commit: {commit_hash}")
                
                # Get diff
                code_diff = self.git_manager.get_diff(
                    repo_path,
                    parent_program.git_commit,
                    commit_hash
                )

                visual_vlm_results = None
                if (
                    self.project_orchestrator
                    and self.evo_config.use_visual_testing
                    and self.project_orchestrator._should_run_visual_testing(
                        generation, parent_program
                    )
                ):
                    temp_program = Program(
                        id=f"gen_{generation}_temp",
                        code="",
                        generation=generation,
                        repo_path=repo_path,
                        artifacts=(parent_program.artifacts or {}).copy(),
                    )
                    try:
                        visual_vlm_results = asyncio.run(
                            self.project_orchestrator._run_visual_testing(
                                program=temp_program,
                                generation=generation,
                            )
                        )
                    except Exception as exc:
                        logger.warning(f"Visual testing failed in runner: {exc}")
                        if self.project_orchestrator.visual_fail_as_zero:
                            visual_vlm_results = (
                                self.project_orchestrator._build_failed_visual_result(
                                    str(exc)
                                )
                            )
                
                meta_data = {
                    "patch_type": "agent_mutation",
                    "api_costs": api_costs,
                    "num_applied": len(dev_result.modified_files),
                    "patch_name": "agent_mutation",
                    "patch_description": task_description,
                    "error_attempt": None,
                    "modified_files": dev_result.modified_files,
                    "dev_log": dev_result.conversation_log,
                    "git_commit": commit_hash,
                    "git_branch": branch_name,
                    "visual_testing": visual_vlm_results,
                }
                
                return code_diff, meta_data, len(dev_result.modified_files)
            else:
                logger.warning(f"Developer Agent failed: {dev_result.error_message}")
                meta_data = {
                    "patch_type": "agent_mutation",
                    "api_costs": api_costs,
                    "num_applied": 0,
                    "error_attempt": dev_result.error_message,
                }
                return None, meta_data, 0
        else:
            # Fallback: use traditional patching
            logger.warning("Developer Agent not available, using traditional patching")
            return self.run_patch(
                parent_program,
                [],
                [],
                generation
            )

    def _generate_mutation_task(self, parent_program: Program, prd_content: str) -> str:
        """Generate a task description for mutation."""
        # Get parent's feedback
        feedback = parent_program.text_feedback or ""
        
        # Get parent's score
        score = parent_program.combined_score
        
        # Generate task based on feedback and score
        if score < 0.5:
            task = "Fix critical bugs and improve core functionality"
        elif score < 0.8:
            task = "Optimize performance and handle edge cases"
        else:
            task = "Add new features and improve code quality"
        
        if feedback:
            task += f"\n\nFeedback from previous generation:\n{feedback}"
        
        if prd_content:
            task += f"\n\nEnsure implementation follows PRD requirements."
        
        return task
