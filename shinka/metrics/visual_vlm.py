"""
VLM-Based Visual Quality Metric.

Uses Vision Language Models to evaluate UI/UX design quality.
"""

import asyncio
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import Metric, MetricResult, MetricCategory

logger = logging.getLogger(__name__)


class VLMVisualQualityMetric(Metric):
    """
    VLM-based visual quality metric.
    
    Evaluates web application design using Vision Language Models.
    Requires the application to be running and accessible via HTTP.
    """
    
    def __init__(
        self,
        app_port: int = 3000,
        routes: Optional[List[str]] = None,
        vlm_provider: str = "openai",
        vlm_model: Optional[str] = None,
        test_buttons: bool = True,
        test_responsive: bool = True
    ):
        """
        Initialize VLM visual quality metric.
        
        Args:
            app_port: Port where application is running
            routes: List of routes to test (defaults to ["/"])
            vlm_provider: VLM provider ("openai", "anthropic", "google")
            vlm_model: Model name (uses default if None)
            test_buttons: Enable button functionality testing
            test_responsive: Enable responsive design testing
        """
        super().__init__(
            name="vlm_visual_quality",
            description="VLM evaluation of UI/UX design quality",
            category=MetricCategory.VISUAL,
            target_range=(7.0, 10.0),
            target_operator=">=",
            weight=0.20
        )
        
        self.app_port = app_port
        self.routes = routes or ["/"]
        self.vlm_provider = vlm_provider
        self.vlm_model = vlm_model
        self.test_buttons = test_buttons
        self.test_responsive = test_responsive
    
    def evaluate(self, data: Dict[str, Any]) -> MetricResult:
        """
        Evaluate visual quality.
        
        Args:
            data: Must contain:
                - 'project_dir': Path to project directory
                - 'artifacts_dir': Path to save artifacts
                - Optional: 'routes': List of routes to test
        
        Returns:
            MetricResult with VLM evaluation scores
        """
        try:
            # Run async visual testing
            result = asyncio.run(self._run_visual_test(data))
            
            overall_score = result["overall_scores"]["average"]
            
            return MetricResult(
                metric_name=self.name,
                value=overall_score,
                passed=overall_score >= 7.0,
                target=self.target_range,
                message=f"VLM Visual Quality: {overall_score:.1f}/10",
                details={
                    "overall_scores": result["overall_scores"],
                    "summary": result["summary"],
                    "pages_tested": len(result["pages"]),
                    "artifacts_dir": result["artifacts_dir"]
                }
            )
        
        except Exception as e:
            logger.error(f"VLM visual testing failed: {e}")
            return MetricResult(
                metric_name=self.name,
                value=0.0,
                passed=False,
                target=self.target_range,
                message=f"Visual testing failed: {str(e)}",
                details={"error": str(e)}
            )
    
    async def _run_visual_test(self, data: Dict) -> Dict:
        """Run visual testing asynchronously."""
        from shinka.visual_testing import VisualTester
        
        # Get configuration from data
        project_dir = Path(data.get("project_dir", "."))
        artifacts_dir = Path(data.get("artifacts_dir", "./artifacts"))
        routes = data.get("routes", self.routes)
        
        # Create visual tester
        tester = VisualTester(
            app_url=f"http://localhost:{self.app_port}",
            routes=routes,
            vlm_provider=self.vlm_provider,
            vlm_model=self.vlm_model,
            artifacts_dir=artifacts_dir / "visual_testing",
            test_buttons=self.test_buttons,
            test_responsive=self.test_responsive
        )
        
        # Run audit
        return await tester.run_full_audit()


class ButtonFunctionalityMetric(Metric):
    """
    Button functionality metric.
    
    Measures percentage of interactive elements that work correctly.
    """
    
    def __init__(self):
        super().__init__(
            name="button_functionality",
            description="Percentage of working interactive elements",
            category=MetricCategory.USABILITY,
            target_range=(0.8, 1.0),
            target_operator=">=",
            weight=0.10
        )
    
    def evaluate(self, data: Dict[str, Any]) -> MetricResult:
        """
        Evaluate button functionality from VLM report.
        
        Args:
            data: Must contain 'vlm_report_path' or 'vlm_report'
        
        Returns:
            MetricResult with button success rate
        """
        try:
            # Load VLM report
            if "vlm_report" in data:
                report = data["vlm_report"]
            elif "vlm_report_path" in data:
                report_path = Path(data["vlm_report_path"])
                report = json.loads(report_path.read_text())
            else:
                raise ValueError("No VLM report provided")
            
            # Extract button success rate
            button_success_rate = report["overall_scores"].get("button_success_rate", 0.0)
            
            return MetricResult(
                metric_name=self.name,
                value=button_success_rate,
                passed=button_success_rate >= 0.8,
                target=self.target_range,
                message=f"Button functionality: {button_success_rate*100:.0f}%",
                details={
                    "button_success_rate": button_success_rate
                }
            )
        
        except Exception as e:
            logger.error(f"Button functionality evaluation failed: {e}")
            return MetricResult(
                metric_name=self.name,
                value=0.0,
                passed=False,
                target=self.target_range,
                message=f"Evaluation failed: {str(e)}",
                details={"error": str(e)}
            )


class ResponsiveDesignMetric(Metric):
    """
    Responsive design metric.
    
    Evaluates design quality across different viewport sizes.
    """
    
    def __init__(self):
        super().__init__(
            name="responsive_design",
            description="Design quality across viewport sizes",
            category=MetricCategory.VISUAL,
            target_range=(7.0, 10.0),
            target_operator=">=",
            weight=0.15
        )
    
    def evaluate(self, data: Dict[str, Any]) -> MetricResult:
        """
        Evaluate responsive design from VLM report.
        
        Args:
            data: Must contain 'vlm_report_path' or 'vlm_report'
        
        Returns:
            MetricResult with responsive design score
        """
        try:
            # Load VLM report
            if "vlm_report" in data:
                report = data["vlm_report"]
            elif "vlm_report_path" in data:
                report_path = Path(data["vlm_report_path"])
                report = json.loads(report_path.read_text())
            else:
                raise ValueError("No VLM report provided")
            
            # Extract responsive score
            responsive_avg = report["overall_scores"].get("responsive_avg", 0.0)
            
            return MetricResult(
                metric_name=self.name,
                value=responsive_avg,
                passed=responsive_avg >= 7.0,
                target=self.target_range,
                message=f"Responsive design: {responsive_avg:.1f}/10",
                details={
                    "responsive_avg": responsive_avg
                }
            )
        
        except Exception as e:
            logger.error(f"Responsive design evaluation failed: {e}")
            return MetricResult(
                metric_name=self.name,
                value=0.0,
                passed=False,
                target=self.target_range,
                message=f"Evaluation failed: {str(e)}",
                details={"error": str(e)}
            )
