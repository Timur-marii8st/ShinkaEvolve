"""Tests for Architect Agent."""

import pytest
from shinka.agents import ArchitectAgent, QualityContract
from shinka.metrics import get_metrics_registry, MetricCategory


class TestMetricsRegistry:
    """Test metrics registry."""
    
    def test_registry_initialization(self):
        """Test that registry initializes with default metrics."""
        registry = get_metrics_registry()
        metrics = registry.list_all()
        
        assert len(metrics) > 0, "Registry should have metrics"
        assert len(registry.list_names()) == len(metrics)
    
    def test_get_by_category(self):
        """Test filtering metrics by category."""
        registry = get_metrics_registry()
        
        visual_metrics = registry.list_by_category(MetricCategory.VISUAL)
        assert len(visual_metrics) > 0, "Should have visual metrics"
        
        for metric in visual_metrics:
            assert metric.category == MetricCategory.VISUAL
    
    def test_get_metric_by_name(self):
        """Test retrieving specific metric."""
        registry = get_metrics_registry()
        
        metric = registry.get("visual_entropy")
        assert metric is not None
        assert metric.name == "visual_entropy"
        assert metric.category == MetricCategory.VISUAL


class TestArchitectAgent:
    """Test Architect Agent."""
    
    def test_initialization(self):
        """Test agent initialization."""
        agent = ArchitectAgent(auto_detect_metrics=True)
        
        assert agent.auto_detect is True
        assert agent.registry is not None
    
    def test_classify_web_project(self):
        """Test classification of web UI project."""
        agent = ArchitectAgent()
        
        prd = "Build a web application with user interface"
        project_type = agent._classify_project(prd, "javascript", "web")
        
        assert "web" in project_type.lower()
    
    def test_classify_game_project(self):
        """Test classification of game project."""
        agent = ArchitectAgent()
        
        prd = "Create an action game with combat and exploration"
        project_type = agent._classify_project(prd, "python", "game")
        
        assert "game" in project_type.lower()
    
    def test_classify_api_project(self):
        """Test classification of API project."""
        agent = ArchitectAgent()
        
        prd = "Build a REST API backend service"
        project_type = agent._classify_project(prd, "python", "api")
        
        assert "api" in project_type.lower()
    
    def test_base_metrics_web(self):
        """Test base metrics selection for web project."""
        agent = ArchitectAgent()
        
        metrics = agent._get_base_metrics_by_type("web_ui")
        
        assert len(metrics) > 0
        metric_names = [m.name for m in metrics]
        
        # Should include visual and usability metrics
        assert any("visual" in name or "symmetry" in name for name in metric_names)
        assert any("fitts" in name or "response" in name for name in metric_names)
    
    def test_base_metrics_game(self):
        """Test base metrics selection for game project."""
        agent = ArchitectAgent()
        
        metrics = agent._get_base_metrics_by_type("game")
        
        assert len(metrics) > 0
        metric_names = [m.name for m in metrics]
        
        # Should include game-specific metrics
        assert any("pacing" in name or "threat" in name or "action" in name for name in metric_names)
    
    def test_base_metrics_api(self):
        """Test base metrics selection for API project."""
        agent = ArchitectAgent()
        
        metrics = agent._get_base_metrics_by_type("api_backend")
        
        assert len(metrics) > 0
        metric_names = [m.name for m in metrics]
        
        # Should include performance metrics
        assert any("response" in name or "goms" in name for name in metric_names)
    
    def test_force_metrics(self):
        """Test forcing specific metrics."""
        agent = ArchitectAgent(
            auto_detect_metrics=True,
            force_metrics=["visual_entropy", "response_time"]
        )
        
        metrics = agent._select_metrics_hybrid("Test PRD", "cli")
        metric_names = [m.name for m in metrics]
        
        assert "visual_entropy" in metric_names
        assert "response_time" in metric_names
    
    def test_exclude_metrics(self):
        """Test excluding specific metrics."""
        agent = ArchitectAgent(
            auto_detect_metrics=True,
            exclude_metrics=["visual_entropy"]
        )
        
        metrics = agent._select_metrics_hybrid("Web UI", "web_ui")
        metric_names = [m.name for m in metrics]
        
        assert "visual_entropy" not in metric_names
    
    def test_manual_selection(self):
        """Test manual metric selection."""
        agent = ArchitectAgent(
            auto_detect_metrics=False,
            force_metrics=["response_time", "goms_task_time"]
        )
        
        metrics = agent._select_metrics_manual()
        
        assert len(metrics) == 2
        assert all(m.name in ["response_time", "goms_task_time"] for m in metrics)
    
    def test_prioritize_metrics(self):
        """Test splitting metrics into primary/secondary."""
        agent = ArchitectAgent()
        
        # Get some metrics
        metrics = agent._get_base_metrics_by_type("web_ui")
        
        primary, secondary = agent._prioritize_metrics(metrics, "web_ui")
        
        # Primary should be top 5 by weight
        assert len(primary) <= 5
        assert len(primary) + len(secondary) == len(metrics)
        
        # Check structure
        for metric_dict in primary:
            assert "name" in metric_dict
            assert "description" in metric_dict
            assert "target" in metric_dict
            assert "weight" in metric_dict


class TestQualityContract:
    """Test Quality Contract."""
    
    def test_contract_creation(self):
        """Test creating a quality contract."""
        contract = QualityContract(
            project_type="web_ui",
            primary_metrics=[
                {
                    "name": "visual_entropy",
                    "description": "Visual complexity",
                    "target": "0.6-0.8",
                    "weight": 0.2
                }
            ]
        )
        
        assert contract.project_type == "web_ui"
        assert len(contract.primary_metrics) == 1
    
    def test_contract_to_dict(self):
        """Test converting contract to dict."""
        contract = QualityContract(
            project_type="game",
            primary_metrics=[{"name": "pacing_rmssd", "weight": 0.3}]
        )
        
        data = contract.to_dict()
        
        assert data["project_type"] == "game"
        assert "primary_metrics" in data
        assert "evaluation_strategy" in data
    
    def test_contract_to_markdown(self):
        """Test converting contract to markdown."""
        contract = QualityContract(
            project_type="web_ui",
            primary_metrics=[
                {
                    "name": "visual_entropy",
                    "description": "Visual complexity",
                    "target": "0.6-0.8",
                    "weight": 0.2
                }
            ],
            secondary_metrics=[
                {
                    "name": "response_time",
                    "description": "System response",
                    "target": "<0.2s",
                    "weight": 0.1
                }
            ]
        )
        
        markdown = contract.to_markdown()
        
        assert "## Quality Metrics Contract" in markdown
        assert "visual_entropy" in markdown
        assert "response_time" in markdown
        assert "Primary Metrics" in markdown
        assert "Secondary Metrics" in markdown
    
    def test_get_all_metrics(self):
        """Test getting all metrics from contract."""
        contract = QualityContract(
            project_type="test",
            primary_metrics=[{"name": "m1"}],
            secondary_metrics=[{"name": "m2"}, {"name": "m3"}]
        )
        
        all_metrics = contract.get_all_metrics()
        
        assert len(all_metrics) == 3
        assert all_metrics[0]["name"] == "m1"
        assert all_metrics[1]["name"] == "m2"


class TestArchitectIntegration:
    """Integration tests for Architect Agent."""
    
    def test_define_contract_web_project(self):
        """Test defining contract for web project."""
        agent = ArchitectAgent(auto_detect_metrics=True)
        
        prd = """
        # Task Manager Web App
        
        Build a modern task management application with:
        - Clean, intuitive interface
        - Drag-and-drop functionality
        - Real-time updates
        """
        
        contract = agent.define_quality_contract(
            prd=prd,
            project_language="javascript",
            project_domain="web"
        )
        
        assert contract.project_type is not None
        assert len(contract.primary_metrics) > 0
        
        # Should have visual and usability metrics
        all_metrics = contract.get_all_metrics()
        categories = [m.get("category") for m in all_metrics]
        
        assert "visual" in categories or "usability" in categories
    
    def test_define_contract_game_project(self):
        """Test defining contract for game project."""
        agent = ArchitectAgent(auto_detect_metrics=True)
        
        prd = """
        # Action Platformer
        
        Fast-paced 2D platformer with:
        - Dynamic combat
        - Challenging boss fights
        - Smooth movement
        """
        
        contract = agent.define_quality_contract(
            prd=prd,
            project_language="python",
            project_domain="game"
        )
        
        assert "game" in contract.project_type.lower()
        
        # Should have game-specific metrics
        all_metrics = contract.get_all_metrics()
        metric_names = [m["name"] for m in all_metrics]
        
        assert any("pacing" in name or "threat" in name or "action" in name 
                   for name in metric_names)
    
    def test_define_contract_api_project(self):
        """Test defining contract for API project."""
        agent = ArchitectAgent(auto_detect_metrics=True)
        
        prd = """
        # REST API Service
        
        Backend API with:
        - Fast response times
        - High throughput
        - Reliable error handling
        """
        
        contract = agent.define_quality_contract(
            prd=prd,
            project_language="python",
            project_domain="api"
        )
        
        assert "api" in contract.project_type.lower()
        
        # Should have performance metrics
        all_metrics = contract.get_all_metrics()
        metric_names = [m["name"] for m in all_metrics]
        
        assert any("response" in name for name in metric_names)
    
    def test_contract_markdown_format(self):
        """Test that contract markdown is well-formatted."""
        agent = ArchitectAgent(auto_detect_metrics=True)
        
        prd = "Simple web dashboard"
        contract = agent.define_quality_contract(prd, "javascript", "web")
        
        markdown = contract.to_markdown()
        
        # Check structure
        assert markdown.startswith("## Quality Metrics Contract")
        assert "**Project Type:**" in markdown
        assert "### Primary Metrics" in markdown
        
        # Check that each metric has required fields
        for metric in contract.primary_metrics:
            assert metric["name"] in markdown
            assert metric["description"] in markdown


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
