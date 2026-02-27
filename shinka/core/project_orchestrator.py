"""
Project Mode Orchestrator for Evo-Software-Factory.

Coordinates Research, Developer, and Predator agents in evolution loop.
"""

import logging
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass

from shinka.database import Program
from shinka.agents import ResearchAgent, ArchitectAgent, OpenHandsDeveloper, PredatorAgent
from shinka.utils import GitManager
from shinka.core.fitness import FitnessCalculator, FitnessWeights
from shinka.launch.docker_manager import run_visual_test_with_docker

logger = logging.getLogger(__name__)


@dataclass
class ProjectEvolutionResult:
    """Result from a project evolution step."""
    
    success: bool
    new_program: Optional[Program] = None
    prd: Optional[str] = None
    test_results: Optional[Dict[str, Any]] = None
    fitness: float = 0.0
    error_message: Optional[str] = None
    generation_log: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class ProjectOrchestrator:
    """
    Orchestrates project mode evolution using multiple agents.
    
    Workflow:
    1. Research Agent: Generate/use PRD
    2. Architect Agent: Define quality metrics (optional)
    3. Developer Agent: Implement features
    4. Predator Agent: Generate adversarial tests
    5. Evaluate: Run tests and calculate fitness
    """
    
    def __init__(
        self,
        git_manager: GitManager,
        research_agent: Optional[ResearchAgent] = None,
        architect_agent: Optional[ArchitectAgent] = None,
        developer_agent: Optional[OpenHandsDeveloper] = None,
        predator_agent: Optional[PredatorAgent] = None,
        results_dir: str = "./results",
        fitness_weights: Optional[FitnessWeights] = None,
        use_quality_metrics: bool = True,
        use_visual_testing: bool = False,
        visual_testing_strategy: str = "hybrid",
        vlm_provider: str = "openai",
        vlm_model: Optional[str] = None,
        visual_test_buttons: bool = True,
        visual_test_responsive: bool = True,
        visual_max_buttons_per_page: int = 10,
        visual_app_port: int = 3000,
        visual_healthcheck_timeout: int = 60,
        visual_healthcheck_interval: int = 2,
        visual_fail_as_zero: bool = True,
        visual_default_routes: Optional[List[str]] = None,
        max_generations: Optional[int] = None,
        visual_hybrid_interval: int = 10,
        verbose: bool = True
    ):
        """Initialize the orchestrator."""
        self.git_manager = git_manager
        self.research_agent = research_agent
        self.architect_agent = architect_agent
        self.developer_agent = developer_agent
        self.predator_agent = predator_agent
        self.results_dir = Path(results_dir)
        self.use_quality_metrics = use_quality_metrics
        self.use_visual_testing = use_visual_testing
        self.visual_testing_strategy = visual_testing_strategy
        self.vlm_provider = vlm_provider
        self.vlm_model = vlm_model
        self.visual_test_buttons = visual_test_buttons
        self.visual_test_responsive = visual_test_responsive
        self.visual_max_buttons_per_page = visual_max_buttons_per_page
        self.visual_app_port = visual_app_port
        self.visual_healthcheck_timeout = visual_healthcheck_timeout
        self.visual_healthcheck_interval = visual_healthcheck_interval
        self.visual_fail_as_zero = visual_fail_as_zero
        self.visual_default_routes = visual_default_routes or ["/"]
        self.max_generations = max_generations
        self.visual_hybrid_interval = visual_hybrid_interval
        self.verbose = verbose
        
        # Initialize fitness calculator with custom weights
        self.fitness_calculator = FitnessCalculator(weights=fitness_weights)
        
        if self.verbose:
            logger.info("Project Orchestrator initialized")
            if self.architect_agent:
                logger.info("Architect Agent enabled - quality metrics will be defined")
            if self.use_visual_testing:
                logger.info(
                    "Visual Testing enabled - "
                    f"strategy: {visual_testing_strategy}, "
                    f"VLM: {vlm_provider}/{vlm_model or 'default'}, "
                    f"fail_as_zero: {visual_fail_as_zero}"
                )
    
    def initialize_generation_zero(
        self,
        project_idea: str,
        project_language: str = "python",
        project_domain: Optional[str] = None,
        template_path: Optional[str] = None
    ) -> ProjectEvolutionResult:
        """
        Initialize generation 0 using Research Agent.
        
        Args:
            project_idea: High-level project description
            project_language: Target programming language
            project_domain: Domain (web, ml, cli, library)
            template_path: Optional template directory
            
        Returns:
            ProjectEvolutionResult with initial program
        """
        if self.verbose:
            logger.info("Initializing Generation 0...")
        
        generation_log = []
        
        try:
            # Step 1: Research and generate PRD
            if self.research_agent:
                if self.verbose:
                    logger.info("Step 1: Generating PRD...")
                
                research_result = self.research_agent.research_project(
                    project_idea=project_idea,
                    target_language=project_language,
                    domain=project_domain
                )
                
                if not research_result.success:
                    return ProjectEvolutionResult(
                        success=False,
                        error_message=f"Research failed: {research_result.error_message}"
                    )
                
                prd = research_result.prd
                proposed_metrics = research_result.proposed_metrics  # NEW!
                generation_log.append("PRD generated successfully")
                if proposed_metrics:
                    generation_log.append(f"Research proposed {len(proposed_metrics)} quality metrics")
            else:
                # Use template or basic PRD
                prd = self._create_basic_prd(project_idea, project_language)
                proposed_metrics = None
                generation_log.append("Using basic PRD template")
            
            # Step 1.5: Architect Agent defines quality metrics (NEW!)
            quality_contract = None
            if self.architect_agent and self.use_quality_metrics:
                if self.verbose:
                    logger.info("Step 1.5: Defining quality metrics...")
                
                try:
                    quality_contract = self.architect_agent.define_quality_contract(
                        prd=prd,
                        project_language=project_language,
                        project_domain=project_domain,
                        proposed_metrics=proposed_metrics  # NEW: Pass proposed metrics!
                    )
                    
                    # Append metrics to PRD
                    prd += "\n\n" + quality_contract.to_markdown()
                    generation_log.append(f"Quality metrics defined: {len(quality_contract.get_all_metrics())} metrics")
                    
                except Exception as e:
                    logger.warning(f"Architect Agent failed: {e}")
                    generation_log.append(f"Quality metrics skipped: {e}")
            
            # Step 2: Initialize repository
            repo_path = self.results_dir / "gen_0" / "repo"
            repo_path.mkdir(parents=True, exist_ok=True)
            
            if template_path:
                # Copy template
                import shutil
                shutil.copytree(template_path, repo_path, dirs_exist_ok=True)
                generation_log.append(f"Copied template from {template_path}")
            
            # Update git manager repo path
            self.git_manager.repo_path = repo_path
            self.git_manager.init_repository()
            generation_log.append("Repository initialized")
            
            # Save PRD
            prd_path = repo_path / "PRD.md"
            prd_path.write_text(prd, encoding="utf-8")
            generation_log.append("PRD saved")
            
            # Step 3: Initial commit
            commit_hash = self.git_manager.commit_changes(
                message="Initial commit: Generation 0",
                author="EvolutionRunner <evolution@shinka.ai>"
            )
            generation_log.append(f"Initial commit: {commit_hash[:8]}")
            
            # Step 4: Create initial program
            initial_program = Program(
                id="gen_0_init",
                code="",  # No single file in project mode
                combined_score=0.0,
                generation=0,
                repo_path=str(repo_path),
                git_branch="main",
                git_commit=commit_hash,
                artifacts={
                    "prd": prd,
                    "project_idea": project_idea,
                    "language": project_language,
                    "domain": project_domain,
                    "quality_contract": quality_contract.to_dict() if quality_contract else None
                }
            )
            
            return ProjectEvolutionResult(
                success=True,
                new_program=initial_program,
                prd=prd,
                generation_log="\n".join(generation_log),
                metadata={
                    "repo_path": str(repo_path),
                    "commit_hash": commit_hash
                }
            )
            
        except Exception as e:
            import traceback
            logger.error(f"Generation 0 initialization failed: {e}")
            logger.error(traceback.format_exc())
            return ProjectEvolutionResult(
                success=False,
                error_message=str(e),
                generation_log="\n".join(generation_log)
            )
    
    async def evolve_project(
        self,
        parent_program: Program,
        generation: int,
        mutation_strategy: str = "feature_addition"
    ) -> ProjectEvolutionResult:
        """
        Evolve a project to the next generation.
        
        Args:
            parent_program: Parent program to evolve from
            generation: Current generation number
            mutation_strategy: Type of mutation to apply
            
        Returns:
            ProjectEvolutionResult with evolved program
        """
        if self.verbose:
            logger.info(f"Evolving Generation {generation}...")
        
        generation_log = []
        
        try:
            # Step 1: Create new branch for this generation
            parent_repo = Path(parent_program.repo_path)
            new_repo = self.results_dir / f"gen_{generation}" / "repo"
            new_repo.mkdir(parents=True, exist_ok=True)
            
            # Copy parent repository
            import shutil
            shutil.copytree(parent_repo, new_repo, dirs_exist_ok=True)
            generation_log.append(f"Copied parent repo to {new_repo}")
            
            # Initialize git manager for new repo
            self.git_manager.repo_path = str(new_repo)
            
            # Create new branch
            branch_name = f"gen_{generation}"
            self.git_manager.create_branch(
                branch_name=branch_name,
                from_commit=parent_program.git_commit
            )
            generation_log.append(f"Created branch: {branch_name}")
            
            # Step 2: Get PRD from parent
            prd = parent_program.artifacts.get("prd", "")
            if not prd:
                return ProjectEvolutionResult(
                    success=False,
                    error_message="No PRD found in parent program"
                )
            
            # Step 3: Developer Agent implements mutation
            if self.developer_agent:
                if self.verbose:
                    logger.info("Step 3: Developer implementing changes...")
                
                task_description = self._generate_task_description(
                    mutation_strategy, prd, generation
                )
                
                dev_result = self.developer_agent.execute(
                    repo_path=str(new_repo),
                    task_description=task_description,
                    context=prd
                )
                
                if not dev_result.success:
                    return ProjectEvolutionResult(
                        success=False,
                        error_message=f"Development failed: {dev_result.error_message}",
                        generation_log="\n".join(generation_log)
                    )
                
                generation_log.append(f"Developer modified {len(dev_result.modified_files)} files")
            else:
                generation_log.append("No developer agent - manual changes required")
            
            # Step 3.5: Visual Testing (if enabled and should run)
            visual_vlm_results = None
            if self._should_run_visual_testing(generation, parent_program):
                if self.verbose:
                    logger.info("Step 3.5: Running visual testing...")
                
                try:
                    # Create temporary program for visual testing
                    temp_program = Program(
                        id=f"gen_{generation}_temp",
                        code="",
                        combined_score=0.0,
                        generation=generation,
                        repo_path=str(new_repo),
                        artifacts=parent_program.artifacts.copy()
                    )
                    
                    visual_vlm_results = await self._run_visual_testing(
                        program=temp_program,
                        generation=generation
                    )
                    
                    avg_score = (
                        visual_vlm_results.get("overall_scores", {}).get("average", 0.0)
                    )
                    generation_log.append(
                        f"Visual testing complete: Score {avg_score:.1f}/10"
                    )
                
                except Exception as e:
                    logger.warning(f"Visual testing failed: {e}")
                    generation_log.append(f"Visual testing failed: {e}")
                    if self.visual_fail_as_zero:
                        visual_vlm_results = self._build_failed_visual_result(str(e))
                        generation_log.append("Visual testing fallback applied: score=0.0")
            
            # Step 4: Commit changes
            commit_hash = self.git_manager.commit_changes(
                message=f"Generation {generation}: {mutation_strategy}",
                author="DeveloperAgent <developer@shinka.ai>"
            )
            generation_log.append(f"Committed changes: {commit_hash[:8]}")
            
            # Step 5: Predator Agent generates tests
            test_suites = []
            quality_contract = parent_program.artifacts.get("quality_contract")
            
            if self.predator_agent:
                if self.verbose:
                    logger.info("Step 5: Predator generating tests...")
                
                test_result = self.predator_agent.generate_tests(
                    prd=prd,
                    target_language=parent_program.artifacts.get("language", "python"),
                    test_types=["unit", "integration"],
                    coverage_target=0.8,
                    quality_contract=quality_contract  # Pass quality contract
                )
                
                if test_result.success:
                    # Save test suites
                    test_dir = new_repo / "tests"
                    for suite in test_result.test_suites:
                        test_file = self.predator_agent.save_test_suite(
                            suite, str(test_dir)
                        )
                        test_suites.append(str(test_file))
                    
                    generation_log.append(f"Generated {test_result.total_tests} tests")
                else:
                    generation_log.append(f"Test generation failed: {test_result.error_message}")
            
            # Step 6: Run tests and calculate fitness
            # Get parent test results for improvement calculation
            parent_test_results = parent_program.artifacts.get("test_results")
            fitness, test_results = self._evaluate_project(
                new_repo, test_suites, 
                parent_test_results=parent_test_results,
                quality_contract=quality_contract,  # Pass quality contract
                visual_vlm_results=visual_vlm_results  # Pass VLM results
            )
            generation_log.append(f"Fitness: {fitness:.3f}")
            
            # Step 7: Create new program
            artifacts = {
                "prd": prd,
                "test_suites": test_suites,
                "test_results": test_results,
                "mutation_strategy": mutation_strategy,
                "language": parent_program.artifacts.get("language"),
                "domain": parent_program.artifacts.get("domain")
            }
            
            # Add visual testing results if available
            if visual_vlm_results:
                artifacts["visual_testing"] = visual_vlm_results
            
            new_program = Program(
                id=f"gen_{generation}_{parent_program.id}",
                code="",  # No single file in project mode
                combined_score=fitness,
                generation=generation,
                parent_id=parent_program.id,
                repo_path=str(new_repo),
                git_branch=branch_name,
                git_commit=commit_hash,
                artifacts=artifacts
            )
            
            return ProjectEvolutionResult(
                success=True,
                new_program=new_program,
                prd=prd,
                test_results=test_results,
                fitness=fitness,
                generation_log="\n".join(generation_log),
                metadata={
                    "repo_path": str(new_repo),
                    "commit_hash": commit_hash,
                    "branch_name": branch_name
                }
            )
            
        except Exception as e:
            logger.error(f"Project evolution failed: {e}")
            return ProjectEvolutionResult(
                success=False,
                error_message=str(e),
                generation_log="\n".join(generation_log)
            )
    
    def _create_basic_prd(self, project_idea: str, language: str) -> str:
        """Create a basic PRD template."""
        return f"""# Product Requirements Document

## 1. Project Overview

{project_idea}

## 2. Objectives

- Implement core functionality
- Ensure code quality and testing
- Follow best practices for {language}

## 3. Functional Requirements

### Core Features
- [ ] Implement main functionality
- [ ] Add error handling
- [ ] Add input validation
- [ ] Add comprehensive tests

## 4. Success Criteria

- All tests passing
- Code coverage > 80%
- No critical bugs
"""
    
    def _generate_task_description(
        self, strategy: str, prd: str, generation: int
    ) -> str:
        """Generate task description for developer agent."""
        strategies = {
            "feature_addition": f"Add a new feature from the PRD. Focus on implementing one unimplemented requirement. Generation {generation}.",
            "bug_fix": f"Fix bugs and improve error handling. Review the code and fix any issues. Generation {generation}.",
            "refactoring": f"Refactor code for better quality. Improve code structure and readability. Generation {generation}.",
            "optimization": f"Optimize performance. Improve efficiency and speed. Generation {generation}.",
            "test_improvement": f"Improve test coverage. Add more comprehensive tests. Generation {generation}."
        }
        
        return strategies.get(strategy, f"Improve the project. Generation {generation}.")
    
    def _evaluate_project(
        self,
        repo_path: Path,
        test_suites: List[str],
        parent_test_results: Optional[Dict[str, Any]] = None,
        quality_contract: Optional[Dict[str, Any]] = None,
        visual_vlm_results: Optional[Dict[str, Any]] = None
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Evaluate project using multi-component fitness.
        
        Args:
            repo_path: Path to project repository
            test_suites: List of test suite paths
            parent_test_results: Parent's test results for improvement calculation
            quality_contract: Quality contract with metrics to evaluate
            
        Returns:
            Tuple of (fitness_score, test_results_with_components)
        """
        if not test_suites:
            # No tests - return neutral fitness
            test_results = {"status": "no_tests", "message": "No tests available"}
            fitness, components = self.fitness_calculator.calculate(
                test_results={'passed': 0, 'total': 0},
                parent_test_results=parent_test_results,
                visual_vlm_results=visual_vlm_results,
            )
            test_results['fitness'] = fitness
            test_results['fitness_components'] = components.to_dict()
            return fitness, test_results
        
        try:
            import subprocess
            
            # Try to run pytest with coverage if available
            pytest_cmd = ["pytest", str(repo_path / "tests"), "-v", "--tb=short"]
            
            # Try to add coverage
            try:
                import pytest_cov
                pytest_cmd.extend(["--cov", str(repo_path), "--cov-report=json"])
                coverage_enabled = True
            except ImportError:
                coverage_enabled = False
                logger.debug("pytest-cov not available, skipping coverage")
            
            result = subprocess.run(
                pytest_cmd,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=str(repo_path)
            )
            
            # Parse pytest output
            output = result.stdout + result.stderr
            
            # Extract test results
            passed = output.count(" PASSED")
            failed = output.count(" FAILED")
            errors = output.count(" ERROR")
            skipped = output.count(" SKIPPED")
            total = passed + failed + errors
            
            test_results = {
                "status": "completed",
                "passed": passed,
                "failed": failed,
                "errors": errors,
                "skipped": skipped,
                "total": total,
                "output": output[:1000]  # First 1000 chars
            }
            
            # Parse coverage if available
            coverage_data = None
            if coverage_enabled:
                coverage_file = repo_path / "coverage.json"
                if coverage_file.exists():
                    try:
                        import json
                        with open(coverage_file) as f:
                            cov_json = json.load(f)
                        
                        # Extract coverage percentages
                        totals = cov_json.get('totals', {})
                        line_coverage = totals.get('percent_covered', 0.0) / 100.0
                        
                        coverage_data = {
                            'line_coverage': line_coverage,
                            'branch_coverage': line_coverage  # Simplified
                        }
                    except Exception as e:
                        logger.warning(f"Failed to parse coverage: {e}")
            
            # Get code metrics (syntax check)
            code_metrics = self._analyze_code_quality(repo_path)
            
            # Evaluate quality metrics if contract provided
            quality_metrics_results = None
            if quality_contract:
                quality_metrics_results = self._evaluate_quality_metrics(
                    repo_path, quality_contract, output
                )
            
            # Calculate multi-component fitness
            fitness, components = self.fitness_calculator.calculate(
                test_results=test_results,
                parent_test_results=parent_test_results,
                code_metrics=code_metrics,
                coverage_data=coverage_data,
                quality_metrics_results=quality_metrics_results,
                visual_vlm_results=visual_vlm_results
            )
            
            # Add fitness components to results
            test_results['fitness'] = fitness
            test_results['fitness_components'] = components.to_dict()
            
            if self.verbose:
                logger.info(f"Fitness: {fitness:.3f} (tests: {passed}/{total}, coverage: {coverage_data.get('line_coverage', 0.0) if coverage_data else 0.0:.1%})")
                if quality_metrics_results:
                    logger.info(f"Quality metrics: {quality_metrics_results.get('passed', 0)}/{quality_metrics_results.get('total', 0)} passed")
            
            return fitness, test_results
            
        except subprocess.TimeoutExpired:
            test_results = {"status": "timeout", "message": "Tests timed out"}
            fitness, components = self.fitness_calculator.calculate(
                test_results={'passed': 0, 'total': 1},  # Treat as failure
                parent_test_results=parent_test_results,
                visual_vlm_results=visual_vlm_results,
            )
            test_results['fitness'] = fitness
            test_results['fitness_components'] = components.to_dict()
            return fitness, test_results
            
        except FileNotFoundError:
            # pytest not available - return neutral
            test_results = {"status": "no_pytest", "message": "pytest not installed"}
            fitness, components = self.fitness_calculator.calculate(
                test_results={'passed': 0, 'total': 0},
                parent_test_results=parent_test_results,
                visual_vlm_results=visual_vlm_results,
            )
            test_results['fitness'] = fitness
            test_results['fitness_components'] = components.to_dict()
            return fitness, test_results
            
        except Exception as e:
            logger.error(f"Test evaluation failed: {e}")
            test_results = {"status": "error", "message": str(e)}
            fitness, components = self.fitness_calculator.calculate(
                test_results={'passed': 0, 'total': 1},
                parent_test_results=parent_test_results,
                visual_vlm_results=visual_vlm_results,
            )
            test_results['fitness'] = fitness
            test_results['fitness_components'] = components.to_dict()
            return fitness, test_results
    
    def _analyze_code_quality(self, repo_path: Path) -> Dict[str, Any]:
        """
        Analyze code quality metrics.
        
        Args:
            repo_path: Path to repository
            
        Returns:
            Dictionary with code metrics
        """
        metrics = {
            'syntax_errors': 0,
            'complexity_score': 0.0
        }
        
        try:
            # Check Python files for syntax errors
            python_files = list(repo_path.rglob("*.py"))
            syntax_errors = 0
            total_complexity = 0.0
            file_count = 0
            
            for py_file in python_files:
                # Skip test files and __pycache__
                if 'test_' in py_file.name or '__pycache__' in str(py_file):
                    continue
                
                try:
                    # Check syntax
                    import ast
                    content = py_file.read_text(encoding='utf-8')
                    ast.parse(content)
                    
                    # Calculate complexity using radon if available
                    try:
                        from radon.complexity import cc_visit
                        complexity_results = cc_visit(content)
                        for result in complexity_results:
                            total_complexity += result.complexity
                        file_count += 1
                    except ImportError:
                        pass  # Radon not available
                    
                except SyntaxError:
                    syntax_errors += 1
                except Exception as e:
                    logger.debug(f"Failed to analyze {py_file}: {e}")
            
            metrics['syntax_errors'] = syntax_errors
            
            if file_count > 0:
                metrics['complexity_score'] = total_complexity / file_count
            
        except Exception as e:
            logger.warning(f"Code quality analysis failed: {e}")
        
        return metrics
    
    def _evaluate_quality_metrics(
        self,
        repo_path: Path,
        quality_contract: Dict[str, Any],
        test_output: str
    ) -> Dict[str, Any]:
        """
        Evaluate quality metrics from contract.
        
        Args:
            repo_path: Path to repository
            quality_contract: Quality contract with metrics
            test_output: Test output (may contain metrics test results)
            
        Returns:
            Dictionary with metrics evaluation results
        """
        try:
            # Get all metrics from contract
            primary_metrics = quality_contract.get('primary_metrics', [])
            secondary_metrics = quality_contract.get('secondary_metrics', [])
            all_metrics = primary_metrics + secondary_metrics
            
            if not all_metrics:
                return None
            
            # Parse metrics test results from output
            # Look for "test_metric_" pattern in pytest output
            metrics_passed = 0
            metrics_failed = 0
            metrics_skipped = 0
            metrics_details = {}
            
            for metric in all_metrics:
                metric_name = metric.get('name', 'unknown')
                test_name = f"test_metric_{metric_name.replace('-', '_')}"
                
                # Check if test passed/failed/skipped
                if f"{test_name} PASSED" in test_output:
                    metrics_passed += 1
                    metrics_details[metric_name] = {'status': 'passed', 'value': None}
                elif f"{test_name} FAILED" in test_output:
                    metrics_failed += 1
                    metrics_details[metric_name] = {'status': 'failed', 'value': None}
                elif f"{test_name} SKIPPED" in test_output:
                    metrics_skipped += 1
                    metrics_details[metric_name] = {'status': 'skipped', 'value': None}
                else:
                    # Test not found - assume not run
                    metrics_details[metric_name] = {'status': 'not_run', 'value': None}
            
            metrics_total = len(all_metrics)
            
            return {
                'passed': metrics_passed,
                'failed': metrics_failed,
                'skipped': metrics_skipped,
                'total': metrics_total,
                'details': metrics_details
            }
            
        except Exception as e:
            logger.warning(f"Quality metrics evaluation failed: {e}")
            return None
    
    def _should_run_visual_testing(
        self,
        generation: int,
        program: Program
    ) -> bool:
        """
        Determine if visual testing should run for this generation.

        Strategies:
        - "always"     — run every generation
        - "never"      — never run
        - "final_only" — run only on the last generation (requires max_generations)
        - "hybrid"     — run every visual_hybrid_interval-th generation
                         and always on the final generation (requires max_generations)

        Args:
            generation: Current generation number
            program: Program to potentially test

        Returns:
            True if visual testing should run
        """
        if not self.use_visual_testing:
            return False

        if self.visual_testing_strategy == "always":
            return True

        elif self.visual_testing_strategy == "never":
            return False

        elif self.visual_testing_strategy == "final_only":
            if self.max_generations is not None and generation >= self.max_generations - 1:
                logger.info(f"Visual testing: final generation (gen {generation})")
                return True
            return False

        elif self.visual_testing_strategy == "hybrid":
            # Every N-th generation
            if self.visual_hybrid_interval > 0 and generation % self.visual_hybrid_interval == 0:
                logger.info(
                    f"Visual testing: every {self.visual_hybrid_interval}th generation "
                    f"(gen {generation})"
                )
                return True
            # Always run on the final generation (if known)
            if self.max_generations is not None and generation >= self.max_generations - 1:
                logger.info(f"Visual testing: final generation (gen {generation})")
                return True
            return False

        else:
            logger.warning(f"Unknown visual testing strategy: {self.visual_testing_strategy}")
            return False
    
    async def _run_visual_testing(
        self,
        program: Program,
        generation: int
    ) -> Dict[str, Any]:
        """
        Run visual testing with Docker.
        
        Args:
            program: Program to test
            generation: Current generation number
        
        Returns:
            Visual testing results
        """
        logger.info(f"Running visual testing for generation {generation}...")
        
        # Get routes from quality contract
        routes = self._get_routes_from_contract(program)
        
        # Setup artifacts directory
        artifacts_dir = Path(program.repo_path) / "artifacts" / "visual_testing"
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        
        # Run visual testing
        result = await run_visual_test_with_docker(
            project_dir=Path(program.repo_path),
            routes=routes,
            vlm_provider=self.vlm_provider,
            vlm_model=self.vlm_model,
            artifacts_dir=artifacts_dir,
            app_port=self.visual_app_port,
            test_buttons=self.visual_test_buttons,
            test_responsive=self.visual_test_responsive,
            max_buttons_per_page=self.visual_max_buttons_per_page,
            healthcheck_timeout=self.visual_healthcheck_timeout,
            healthcheck_interval=self.visual_healthcheck_interval,
        )
        
        avg_score = result.get("overall_scores", {}).get("average", 0.0)
        logger.info(f"Visual testing complete: Score {avg_score:.1f}/10")

        return result
    
    def _get_routes_from_contract(self, program: Program) -> List[str]:
        """
        Get routes from quality contract.
        
        Args:
            program: Program with quality contract
        
        Returns:
            List of routes to test (defaults to ["/"])
        """
        artifacts = program.artifacts or {}
        contract = artifacts.get("quality_contract", {})
        routes = contract.get("routes_to_test", self.visual_default_routes)

        if not routes:
            routes = artifacts.get("visual_testing_routes", self.visual_default_routes)

        logger.debug(f"Routes to test: {routes}")
        return routes

    @staticmethod
    def _build_failed_visual_result(error_message: str) -> Dict[str, Any]:
        """Create a normalized failed visual testing result used for fail_as_zero."""
        return {
            "overall_scores": {
                "average": 0.0,
                "desktop_avg": 0.0,
                "responsive_avg": 0.0,
                "button_success_rate": 0.0,
                "pages_tested": 0,
                "pages_failed": 1,
            },
            "pages": [],
            "summary": {"status": "error", "error": error_message},
            "error": error_message,
        }
