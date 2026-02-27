"""
Tests for ProjectOrchestrator visual testing integration.
"""

import asyncio
import pytest
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from shinka.core.project_orchestrator import ProjectOrchestrator
from shinka.database import Program
from shinka.utils import GitManager


class TestProjectOrchestratorVisualIntegration:
    """Test visual testing integration in ProjectOrchestrator."""
    
    def test_init_with_visual_testing(self):
        """Test initialization with visual testing enabled."""
        git_manager = Mock(spec=GitManager)
        
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=True,
            visual_testing_strategy="hybrid",
            vlm_provider="openai",
            visual_fail_as_zero=True,
            verbose=False
        )
        
        assert orchestrator.use_visual_testing is True
        assert orchestrator.visual_testing_strategy == "hybrid"
        assert orchestrator.vlm_provider == "openai"
        assert orchestrator.visual_fail_as_zero is True
    
    def test_init_without_visual_testing(self):
        """Test initialization with visual testing disabled."""
        git_manager = Mock(spec=GitManager)
        
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=False,
            verbose=False
        )
        
        assert orchestrator.use_visual_testing is False
    
    def test_should_run_visual_testing_disabled(self):
        """Test _should_run_visual_testing when disabled."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=False,
            verbose=False
        )
        
        program = Mock(spec=Program)
        
        result = orchestrator._should_run_visual_testing(10, program)
        assert result is False
    
    def test_should_run_visual_testing_always(self):
        """Test _should_run_visual_testing with 'always' strategy."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=True,
            visual_testing_strategy="always",
            verbose=False
        )
        
        program = Mock(spec=Program)
        
        # Should always return True
        assert orchestrator._should_run_visual_testing(1, program) is True
        assert orchestrator._should_run_visual_testing(5, program) is True
        assert orchestrator._should_run_visual_testing(10, program) is True
    
    def test_should_run_visual_testing_hybrid_every_10th(self):
        """Test _should_run_visual_testing with 'hybrid' strategy (every 10th)."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=True,
            visual_testing_strategy="hybrid",
            verbose=False
        )
        
        program = Mock(spec=Program)
        
        # Every 10th generation
        assert orchestrator._should_run_visual_testing(10, program) is True
        assert orchestrator._should_run_visual_testing(20, program) is True
        assert orchestrator._should_run_visual_testing(30, program) is True
        
        # Not 10th generation
        assert orchestrator._should_run_visual_testing(5, program) is False
        assert orchestrator._should_run_visual_testing(15, program) is False
        assert orchestrator._should_run_visual_testing(25, program) is False
    
    def test_should_run_visual_testing_never(self):
        """Test _should_run_visual_testing with 'never' strategy."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=True,
            visual_testing_strategy="never",
            verbose=False
        )
        
        program = Mock(spec=Program)
        
        # Should never return True
        assert orchestrator._should_run_visual_testing(1, program) is False
        assert orchestrator._should_run_visual_testing(10, program) is False
        assert orchestrator._should_run_visual_testing(100, program) is False
    
    def test_get_routes_from_contract_with_routes(self):
        """Test _get_routes_from_contract with routes in contract."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            verbose=False
        )
        
        program = Mock(spec=Program)
        program.artifacts = {
            "quality_contract": {
                "routes_to_test": ["/", "/login", "/dashboard"]
            }
        }
        
        routes = orchestrator._get_routes_from_contract(program)
        
        assert routes == ["/", "/login", "/dashboard"]
    
    def test_get_routes_from_contract_without_routes(self):
        """Test _get_routes_from_contract without routes (fallback)."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            verbose=False
        )
        
        program = Mock(spec=Program)
        program.artifacts = {}
        
        routes = orchestrator._get_routes_from_contract(program)
        
        assert routes == ["/"]
    
    def test_get_routes_from_contract_empty_routes(self):
        """Test _get_routes_from_contract with empty routes list."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            verbose=False
        )
        
        program = Mock(spec=Program)
        program.artifacts = {
            "quality_contract": {
                "routes_to_test": []
            }
        }
        
        routes = orchestrator._get_routes_from_contract(program)
        
        # Should fallback to ["/"]
        assert routes == ["/"]
    
    def test_run_visual_testing_success(self):
        """Test _run_visual_testing with successful execution."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=True,
            vlm_provider="openai",
            verbose=False
        )
        
        program = Mock(spec=Program)
        program.repo_path = "/tmp/test_repo"
        program.artifacts = {
            "quality_contract": {
                "routes_to_test": ["/", "/test"]
            }
        }
        
        # Mock run_visual_test_with_docker
        mock_result = {
            "overall_scores": {
                "average": 7.5,
                "desktop_avg": 7.8,
                "responsive_avg": 7.2
            },
            "pages": [],
            "summary": {}
        }
        
        with patch(
            'shinka.core.project_orchestrator.run_visual_test_with_docker',
            new_callable=AsyncMock,
            return_value=mock_result
        ):
            result = asyncio.run(
                orchestrator._run_visual_testing(program, generation=10)
            )
        
        assert result == mock_result
        assert result["overall_scores"]["average"] == 7.5
    
    def test_run_visual_testing_failure(self):
        """Test _run_visual_testing with failure (should raise exception)."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            use_visual_testing=True,
            vlm_provider="openai",
            verbose=False
        )
        
        program = Mock(spec=Program)
        program.repo_path = "/tmp/test_repo"
        program.artifacts = {}
        
        # Mock run_visual_test_with_docker to raise exception
        with patch(
            'shinka.core.project_orchestrator.run_visual_test_with_docker',
            new_callable=AsyncMock,
            side_effect=Exception("Docker failed")
        ):
            with pytest.raises(Exception, match="Docker failed"):
                asyncio.run(orchestrator._run_visual_testing(program, generation=10))

    def test_build_failed_visual_result(self):
        """Test normalized failed visual result shape for fail_as_zero."""
        error_message = "visual tester timeout"
        result = ProjectOrchestrator._build_failed_visual_result(error_message)

        assert result["overall_scores"]["average"] == 0.0
        assert result["overall_scores"]["pages_failed"] == 1
        assert result["error"] == error_message
    
    def test_evaluate_project_with_vlm_results(self):
        """Test _evaluate_project accepts visual_vlm_results parameter."""
        git_manager = Mock(spec=GitManager)
        orchestrator = ProjectOrchestrator(
            git_manager=git_manager,
            verbose=False
        )
        
        # Mock fitness calculator
        orchestrator.fitness_calculator = Mock()
        orchestrator.fitness_calculator.calculate = Mock(return_value=(0.75, Mock()))
        
        vlm_results = {
            "overall_scores": {"average": 7.5}
        }
        
        # Call _evaluate_project with VLM results
        fitness, test_results = orchestrator._evaluate_project(
            repo_path=Path("/tmp/test"),
            test_suites=[],
            visual_vlm_results=vlm_results
        )
        
        # Verify fitness calculator was called with VLM results
        orchestrator.fitness_calculator.calculate.assert_called_once()
        call_kwargs = orchestrator.fitness_calculator.calculate.call_args[1]
        assert "visual_vlm_results" in call_kwargs
        assert call_kwargs["visual_vlm_results"] == vlm_results


class TestProjectOrchestratorVisualWorkflow:
    """Test full workflow with visual testing."""
    
    @pytest.mark.skip(reason="Requires full setup with Docker and agents")
    async def test_evolve_project_with_visual_testing(self):
        """
        Test full evolve_project workflow with visual testing.
        
        This is a placeholder for a full E2E test that would require:
        - Real Git repository
        - Docker setup
        - Mock agents (Research, Developer, Predator)
        - VLM API access
        """
        # TODO: Implement full E2E test
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
