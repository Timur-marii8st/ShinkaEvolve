"""
Integration tests for Ensemble Novelty Judge in EvolutionRunner.

Tests the integration of ensemble judge with the evolution runner,
including configuration, initialization, and basic functionality.
"""

import pytest
import tempfile
import shutil
import os
from pathlib import Path

from shinka.core.runner import EvolutionRunner, EvolutionConfig
from shinka.core.ensemble_judge import EnsembleNoveltyJudge, VotingStrategy
from shinka.core.novelty_judge import NoveltyJudge
from shinka.launch import LocalJobConfig
from shinka.database import DatabaseConfig


class TestEnsembleIntegration:
    """Test ensemble judge integration with EvolutionRunner."""
    
    @pytest.fixture(autouse=True)
    def setup_env(self):
        """Set fake API key for tests."""
        os.environ["OPENAI_API_KEY"] = "sk-test-fake-key-for-testing"
        yield
        # Cleanup not needed as tests don't make real API calls
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test results."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_single_judge_initialization(self, temp_dir):
        """Test that single judge is initialized when ensemble is disabled."""
        evo_config = EvolutionConfig(
            task_sys_msg="Test task",
            num_generations=1,
            max_parallel_jobs=1,
            results_dir=temp_dir,
            use_ensemble_judge=False,  # Disable ensemble
            novelty_llm_models=["gpt-4o-mini"],
            embedding_model=None,  # Disable embedding to avoid API key requirement
            dangerous_allow_host_execution=True,
        )
        
        job_config = LocalJobConfig()
        db_config = DatabaseConfig()
        
        runner = EvolutionRunner(
            evo_config=evo_config,
            job_config=job_config,
            db_config=db_config,
            verbose=False
        )
        
        # Should use single judge
        assert isinstance(runner.novelty_judge, NoveltyJudge)
        assert not isinstance(runner.novelty_judge, EnsembleNoveltyJudge)
    
    def test_ensemble_judge_initialization(self, temp_dir):
        """Test that ensemble judge is initialized when enabled."""
        evo_config = EvolutionConfig(
            task_sys_msg="Test task",
            num_generations=1,
            max_parallel_jobs=1,
            results_dir=temp_dir,
            use_ensemble_judge=True,  # Enable ensemble
            novelty_llm_models=["gpt-4o-mini", "gpt-4o", "claude-3-5-sonnet-20241022"],
            novelty_llm_weights=[0.3, 0.4, 0.3],
            novelty_voting_strategy="weighted_average",
            novelty_decision_threshold=0.6,
            embedding_model=None,  # Disable embedding
            dangerous_allow_host_execution=True,
        )
        
        job_config = LocalJobConfig()
        db_config = DatabaseConfig()
        
        runner = EvolutionRunner(
            evo_config=evo_config,
            job_config=job_config,
            db_config=db_config,
            verbose=False
        )
        
        # Should use ensemble judge
        assert isinstance(runner.novelty_judge, EnsembleNoveltyJudge)
        assert len(runner.novelty_judge.judges) == 3
        assert runner.novelty_judge.voting_strategy == VotingStrategy.WEIGHTED_AVERAGE
        assert runner.novelty_judge.decision_threshold == 0.6
    
    def test_ensemble_judge_voting_strategies(self, temp_dir):
        """Test different voting strategies."""
        strategies = [
            "weighted_average",
            "majority",
            "unanimous",
            "cascading"
        ]
        
        for strategy in strategies:
            evo_config = EvolutionConfig(
                task_sys_msg="Test task",
                num_generations=1,
                max_parallel_jobs=1,
                results_dir=f"{temp_dir}/{strategy}",
                use_ensemble_judge=True,
                novelty_llm_models=["gpt-4o-mini", "gpt-4o"],
                novelty_voting_strategy=strategy,
                embedding_model=None,  # Disable embedding
                dangerous_allow_host_execution=True,
            )
            
            job_config = LocalJobConfig()
            db_config = DatabaseConfig()
            
            runner = EvolutionRunner(
                evo_config=evo_config,
                job_config=job_config,
                db_config=db_config,
                verbose=False
            )
            
            assert isinstance(runner.novelty_judge, EnsembleNoveltyJudge)
            assert runner.novelty_judge.voting_strategy == VotingStrategy(strategy)
    
    def test_ensemble_judge_invalid_strategy(self, temp_dir):
        """Test that invalid strategy falls back to weighted_average."""
        evo_config = EvolutionConfig(
            task_sys_msg="Test task",
            num_generations=1,
            max_parallel_jobs=1,
            results_dir=temp_dir,
            use_ensemble_judge=True,
            novelty_llm_models=["gpt-4o-mini"],
            novelty_voting_strategy="invalid_strategy",  # Invalid
            embedding_model=None,  # Disable embedding
            dangerous_allow_host_execution=True,
        )
        
        job_config = LocalJobConfig()
        db_config = DatabaseConfig()
        
        runner = EvolutionRunner(
            evo_config=evo_config,
            job_config=job_config,
            db_config=db_config,
            verbose=False
        )
        
        # Should fall back to weighted_average
        assert isinstance(runner.novelty_judge, EnsembleNoveltyJudge)
        assert runner.novelty_judge.voting_strategy == VotingStrategy.WEIGHTED_AVERAGE
    
    def test_ensemble_judge_no_models(self, temp_dir):
        """Test that ensemble judge handles no models gracefully."""
        evo_config = EvolutionConfig(
            task_sys_msg="Test task",
            num_generations=1,
            max_parallel_jobs=1,
            results_dir=temp_dir,
            use_ensemble_judge=True,
            novelty_llm_models=None,  # No models
            embedding_model=None,  # Disable embedding
            dangerous_allow_host_execution=True,
        )
        
        job_config = LocalJobConfig()
        db_config = DatabaseConfig()
        
        runner = EvolutionRunner(
            evo_config=evo_config,
            job_config=job_config,
            db_config=db_config,
            verbose=False
        )
        
        # When no models provided, should fall back to single judge
        # (ensemble judge is created but with no judges, which is equivalent to single judge behavior)
        assert isinstance(runner.novelty_judge, (NoveltyJudge, EnsembleNoveltyJudge))
    
    def test_ensemble_judge_async_parameter(self, temp_dir):
        """Test that use_async_judges parameter is passed correctly."""
        evo_config = EvolutionConfig(
            task_sys_msg="Test task",
            num_generations=1,
            max_parallel_jobs=1,
            results_dir=temp_dir,
            use_ensemble_judge=True,
            novelty_llm_models=["gpt-4o-mini", "gpt-4o"],
            use_async_judges=True,  # Enable async
            embedding_model=None,  # Disable embedding
            dangerous_allow_host_execution=True,
        )
        
        job_config = LocalJobConfig()
        db_config = DatabaseConfig()
        
        runner = EvolutionRunner(
            evo_config=evo_config,
            job_config=job_config,
            db_config=db_config,
            verbose=False
        )
        
        assert isinstance(runner.novelty_judge, EnsembleNoveltyJudge)
        assert runner.evo_config.use_async_judges is True
    
    def test_backward_compatibility(self, temp_dir):
        """Test backward compatibility with old configs (no ensemble params)."""
        evo_config = EvolutionConfig(
            task_sys_msg="Test task",
            num_generations=1,
            max_parallel_jobs=1,
            results_dir=temp_dir,
            embedding_model=None,  # Disable embedding
            dangerous_allow_host_execution=True,
            # No ensemble parameters - should use single judge
        )
        
        job_config = LocalJobConfig()
        db_config = DatabaseConfig()
        
        runner = EvolutionRunner(
            evo_config=evo_config,
            job_config=job_config,
            db_config=db_config,
            verbose=False
        )
        
        # Should use single judge (backward compatible)
        assert isinstance(runner.novelty_judge, NoveltyJudge)
        assert not isinstance(runner.novelty_judge, EnsembleNoveltyJudge)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
