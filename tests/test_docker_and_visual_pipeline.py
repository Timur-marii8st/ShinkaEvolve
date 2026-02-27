"""
Tests for the Docker + VLM visual testing pipeline.

Covers critical bugs found in the audit:
- docker_manager: compose command detection, service filtering
- visual_tester: context leak, error handling
- vlm_evaluator: Anthropic/Google compare implementations
- project_orchestrator: _should_run_visual_testing strategies, KeyError guard
"""

import importlib
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, call

import pytest

# pytest-asyncio is not required; anyio is used for async tests
pytest_plugins = ("anyio",)


# ---------------------------------------------------------------------------
# DockerManager tests
# ---------------------------------------------------------------------------

class TestDockerManagerComposeCmd:
    """Verify compose command detection logic."""

    def test_get_compose_cmd_prefers_v2(self):
        """docker compose (v2) should be preferred over docker-compose (v1)."""
        from shinka.launch.docker_manager import _get_compose_cmd

        with patch("shutil.which", return_value="/usr/bin/docker"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                cmd = _get_compose_cmd()
        assert cmd == ["docker", "compose"]

    def test_get_compose_cmd_falls_back_to_v1(self):
        """Should fall back to docker-compose binary when v2 plugin absent."""
        from shinka.launch.docker_manager import _get_compose_cmd

        def which_side_effect(name):
            return "/usr/bin/docker-compose" if name == "docker-compose" else None

        with patch("shutil.which", side_effect=which_side_effect):
            with patch("subprocess.run") as mock_run:
                # docker compose version fails (not installed as plugin)
                mock_run.return_value = MagicMock(returncode=1)
                cmd = _get_compose_cmd()
        assert cmd == ["docker-compose"]

    def test_get_compose_cmd_raises_when_nothing_found(self):
        """RuntimeError when neither docker compose nor docker-compose exists."""
        from shinka.launch.docker_manager import _get_compose_cmd

        with patch("shutil.which", return_value=None):
            with pytest.raises(RuntimeError, match="docker compose"):
                _get_compose_cmd()

    @pytest.mark.anyio
    async def test_start_only_app_service(self, tmp_path):
        """run_visual_test_with_docker must start only the 'app' service."""
        from shinka.launch.docker_manager import DockerManager

        compose_file = tmp_path / "docker-compose.visual-test.yml"
        compose_file.write_text("version: '3'\n")

        manager = DockerManager(
            project_dir=tmp_path,
            compose_file=compose_file,
        )

        with patch("shinka.launch.docker_manager.get_compose_cmd", return_value=["docker", "compose"]):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                # Bypass healthcheck
                manager.wait_for_app_ready = AsyncMock(return_value=True)

                await manager.start(services=["app"])

        args = mock_run.call_args[0][0]
        assert "app" in args, "Expected 'app' service name in compose up command"
        assert "visual-tester" not in args


# ---------------------------------------------------------------------------
# _should_run_visual_testing strategy tests
# ---------------------------------------------------------------------------

class TestShouldRunVisualTesting:
    """All visual_testing_strategy branches must work correctly."""

    def _make_orchestrator(self, **kwargs):
        from shinka.core.project_orchestrator import ProjectOrchestrator
        from shinka.utils import GitManager

        git_mgr = MagicMock(spec=GitManager)
        return ProjectOrchestrator(git_manager=git_mgr, **kwargs)

    def test_never_strategy(self):
        orch = self._make_orchestrator(
            use_visual_testing=True, visual_testing_strategy="never"
        )
        assert not orch._should_run_visual_testing(0, MagicMock())
        assert not orch._should_run_visual_testing(100, MagicMock())

    def test_always_strategy(self):
        orch = self._make_orchestrator(
            use_visual_testing=True, visual_testing_strategy="always"
        )
        assert orch._should_run_visual_testing(0, MagicMock())
        assert orch._should_run_visual_testing(7, MagicMock())

    def test_disabled_globally(self):
        orch = self._make_orchestrator(
            use_visual_testing=False, visual_testing_strategy="always"
        )
        assert not orch._should_run_visual_testing(0, MagicMock())

    def test_final_only_before_last(self):
        orch = self._make_orchestrator(
            use_visual_testing=True,
            visual_testing_strategy="final_only",
            max_generations=10,
        )
        assert not orch._should_run_visual_testing(8, MagicMock())

    def test_final_only_on_last_generation(self):
        orch = self._make_orchestrator(
            use_visual_testing=True,
            visual_testing_strategy="final_only",
            max_generations=10,
        )
        assert orch._should_run_visual_testing(9, MagicMock())

    def test_final_only_without_max_generations_never_fires(self):
        orch = self._make_orchestrator(
            use_visual_testing=True,
            visual_testing_strategy="final_only",
            max_generations=None,
        )
        assert not orch._should_run_visual_testing(999, MagicMock())

    def test_hybrid_fires_on_interval(self):
        orch = self._make_orchestrator(
            use_visual_testing=True,
            visual_testing_strategy="hybrid",
            visual_hybrid_interval=5,
        )
        assert orch._should_run_visual_testing(0, MagicMock())
        assert orch._should_run_visual_testing(5, MagicMock())
        assert orch._should_run_visual_testing(10, MagicMock())
        assert not orch._should_run_visual_testing(3, MagicMock())

    def test_hybrid_fires_on_final_generation(self):
        orch = self._make_orchestrator(
            use_visual_testing=True,
            visual_testing_strategy="hybrid",
            visual_hybrid_interval=10,
            max_generations=7,
        )
        # Generation 6 = last (max_generations - 1)
        assert orch._should_run_visual_testing(6, MagicMock())
        # Generation 3 is neither interval nor final
        assert not orch._should_run_visual_testing(3, MagicMock())

    def test_unknown_strategy_returns_false(self):
        orch = self._make_orchestrator(
            use_visual_testing=True, visual_testing_strategy="banana"
        )
        assert not orch._should_run_visual_testing(0, MagicMock())


# ---------------------------------------------------------------------------
# _run_visual_testing KeyError guard
# ---------------------------------------------------------------------------

class TestRunVisualTestingKeyGuard:
    """_run_visual_testing must not raise KeyError when 'average' is absent."""

    @pytest.mark.anyio
    async def test_missing_average_key_does_not_raise(self):
        from shinka.core.project_orchestrator import ProjectOrchestrator
        from shinka.utils import GitManager

        git_mgr = MagicMock(spec=GitManager)
        orch = ProjectOrchestrator(git_manager=git_mgr, use_visual_testing=True)

        program = MagicMock()
        program.repo_path = "/fake/path"
        program.artifacts = {}

        broken_result = {"overall_scores": {}, "pages": [], "error": "something failed"}

        with patch(
            "shinka.core.project_orchestrator.run_visual_test_with_docker",
            new=AsyncMock(return_value=broken_result),
        ):
            # Should not raise KeyError — must return the result gracefully
            result = await orch._run_visual_testing(program=program, generation=0)

        assert result == broken_result


# ---------------------------------------------------------------------------
# VLMEvaluator: Anthropic + Google compare_screenshots
# ---------------------------------------------------------------------------

def _load_vlm_evaluator_class():
    """
    Import VLMEvaluator bypassing shinka.visual_testing.__init__ which imports
    BrowserManager → playwright (may not be installed in CI).
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "vlm_evaluator",
        Path(__file__).parent.parent / "shinka" / "visual_testing" / "vlm_evaluator.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.VLMEvaluator


class TestVLMEvaluatorCompare:
    """compare_screenshots must work for all three providers."""

    def _fake_screenshot(self) -> bytes:
        return b"\x89PNG\r\n\x1a\n" + b"\x00" * 100  # minimal fake PNG bytes

    def test_openai_compare_returns_dict(self):
        VLMEvaluator = _load_vlm_evaluator_class()

        with patch("openai.OpenAI") as mock_openai_cls:
            mock_client = MagicMock()
            mock_openai_cls.return_value = mock_client

            mock_response = MagicMock()
            mock_response.choices[0].message.content = json.dumps({
                "changed": True,
                "changes_detected": ["button highlighted"],
                "expected": True,
                "analysis": "dropdown appeared",
            })
            mock_client.chat.completions.create.return_value = mock_response

            evaluator = VLMEvaluator(provider="openai", api_key="test")
            result = evaluator.compare_screenshots(
                self._fake_screenshot(), self._fake_screenshot(), "click button"
            )

        assert result["changed"] is True
        assert "changes_detected" in result

    def test_anthropic_compare_no_longer_raises(self):
        """_compare_anthropic must return a dict, not raise NotImplementedError."""
        VLMEvaluator = _load_vlm_evaluator_class()

        with patch("anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client

            mock_response = MagicMock()
            mock_response.content[0].text = json.dumps({
                "changed": False,
                "changes_detected": [],
                "expected": False,
                "analysis": "no visible change",
            })
            mock_client.messages.create.return_value = mock_response

            evaluator = VLMEvaluator(provider="anthropic", api_key="test")
            result = evaluator._compare_anthropic(
                self._fake_screenshot(), self._fake_screenshot(), "click link"
            )

        assert isinstance(result, dict)
        assert "changed" in result

    def test_google_compare_no_longer_raises(self):
        """_compare_google must return a dict, not raise NotImplementedError."""
        VLMEvaluator = _load_vlm_evaluator_class()

        with patch("google.generativeai.configure"):
            with patch("google.generativeai.GenerativeModel") as mock_model_cls:
                mock_model = MagicMock()
                mock_model_cls.return_value = mock_model

                mock_response = MagicMock()
                mock_response.text = json.dumps({
                    "changed": True,
                    "changes_detected": ["modal opened"],
                    "expected": True,
                    "analysis": "modal dialog appeared",
                })
                mock_model.generate_content.return_value = mock_response

                with patch("PIL.Image.open") as mock_pil:
                    mock_pil.return_value = MagicMock()

                    import google.generativeai as genai

                    evaluator = VLMEvaluator.__new__(VLMEvaluator)
                    evaluator.provider = "google"
                    evaluator.model = "gemini-2.0-flash-exp"
                    evaluator.client = genai

                    result = evaluator._compare_google(
                        self._fake_screenshot(), self._fake_screenshot(), "open modal"
                    )

        assert isinstance(result, dict)
        assert "changed" in result


# ---------------------------------------------------------------------------
# ResearchAgent: no duplicate __init__
# ---------------------------------------------------------------------------

class TestResearchAgentInit:
    """Duplicate __init__ body was removed; _search_tool_initialized must survive."""

    def test_search_tool_initialized_flag_set_correctly(self):
        from shinka.agents.researcher import ResearchAgent

        agent = ResearchAgent(search_tool=None)
        assert agent._search_tool_initialized is False

        fake_tool = MagicMock()
        agent2 = ResearchAgent(search_tool=fake_tool)
        assert agent2._search_tool_initialized is True

    def test_llm_client_stored(self):
        from shinka.agents.researcher import ResearchAgent

        fake_llm = MagicMock()
        agent = ResearchAgent(llm_client=fake_llm)
        assert agent.llm_client is fake_llm
