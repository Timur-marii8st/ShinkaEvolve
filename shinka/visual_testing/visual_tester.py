"""
Visual Tester - Main orchestrator for visual testing.

Coordinates browser, VLM evaluation, button testing, and responsive checks.
"""

import asyncio
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

from .browser_manager import BrowserManager
from .vlm_evaluator import VLMEvaluator
from .button_tester import ButtonTester
from .responsive_checker import ResponsiveChecker

logger = logging.getLogger(__name__)


class VisualTester:
    """
    Complete visual testing suite for web applications.
    
    Performs:
    - Design quality evaluation (VLM)
    - Interactive element testing (buttons, links)
    - Responsive design checks (desktop, tablet, mobile)
    - Accessibility checks (contrast, sizes)
    """
    
    def __init__(
        self,
        app_url: str,
        routes: List[str],
        vlm_provider: str = "openai",
        vlm_model: Optional[str] = None,
        artifacts_dir: Optional[Path] = None,
        test_buttons: bool = True,
        test_responsive: bool = True,
        max_buttons_per_page: int = 10
    ):
        """
        Initialize visual tester.
        
        Args:
            app_url: Base URL of application (e.g., "http://localhost:3000")
            routes: List of routes to test (e.g., ["/", "/login"])
            vlm_provider: VLM provider ("openai", "anthropic", "google")
            vlm_model: Model name (uses default if None)
            artifacts_dir: Directory to save screenshots and reports
            test_buttons: Enable button functionality testing
            test_responsive: Enable responsive design testing
            max_buttons_per_page: Max buttons to test per page
        """
        self.app_url = app_url.rstrip('/')
        self.routes = routes
        self.test_buttons = test_buttons
        self.test_responsive = test_responsive
        self.max_buttons_per_page = max_buttons_per_page
        
        # Initialize VLM evaluator
        self.vlm_evaluator = VLMEvaluator(
            provider=vlm_provider,
            model=vlm_model
        )
        
        # Setup artifacts directory
        self.artifacts_dir = artifacts_dir or Path("./artifacts/visual_testing")
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(
            f"VisualTester initialized: {len(routes)} routes, "
            f"VLM={vlm_provider}/{self.vlm_evaluator.model}"
        )
    
    async def run_full_audit(self) -> Dict[str, Any]:
        """
        Run complete visual audit of the application.
        
        Returns:
            {
                "pages": [...],
                "overall_scores": {...},
                "summary": {...},
                "artifacts_dir": "..."
            }
        """
        logger.info("=" * 60)
        logger.info("STARTING VISUAL AUDIT")
        logger.info("=" * 60)
        
        results = {
            "pages": [],
            "overall_scores": {},
            "summary": {},
            "artifacts_dir": str(self.artifacts_dir)
        }
        
        async with BrowserManager(headless=True) as browser_mgr:
            for i, route in enumerate(self.routes, 1):
                logger.info(f"\n[{i}/{len(self.routes)}] Testing route: {route}")
                
                try:
                    page_result = await self._test_page(browser_mgr, route)
                    results["pages"].append(page_result)
                except Exception as e:
                    logger.error(f"Page test failed for {route}: {e}")
                    results["pages"].append({
                        "route": route,
                        "status": "error",
                        "error": str(e)
                    })
        
        # Calculate overall scores
        results["overall_scores"] = self._calculate_overall_scores(results["pages"])
        
        # Generate summary
        results["summary"] = self._generate_summary(results)
        
        # Save report
        self._save_report(results)
        
        logger.info("\n" + "=" * 60)
        logger.info("VISUAL AUDIT COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Overall Score: {results['overall_scores'].get('average', 0):.1f}/10")
        logger.info(f"Report saved: {self.artifacts_dir / 'vlm_report.json'}")
        
        return results
    
    async def _test_page(
        self,
        browser_mgr: BrowserManager,
        route: str
    ) -> Dict[str, Any]:
        """
        Test a single page.
        
        Args:
            browser_mgr: BrowserManager instance
            route: Route to test (e.g., "/login")
        
        Returns:
            Page test results
        """
        url = f"{self.app_url}{route}"
        page = await browser_mgr.new_page()
        
        try:
            # 1. Load page
            logger.info(f"  Loading: {url}")
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)  # Wait for animations
            
            # 2. Desktop screenshot and evaluation
            logger.info("  Capturing desktop screenshot...")
            desktop_screenshot = await page.screenshot(
                full_page=True,
                type="png"
            )
            
            logger.info("  Evaluating desktop design with VLM...")
            desktop_eval = self.vlm_evaluator.evaluate_design(
                desktop_screenshot,
                page_name=f"{route} (desktop)",
                context="Web application page - desktop view"
            )
            
            logger.info(
                f"  Desktop score: {desktop_eval.get('overall_score', 0):.1f}/10"
            )
            
            # 3. Button testing (optional)
            button_results = []
            if self.test_buttons:
                logger.info("  Testing interactive elements...")
                button_tester = ButtonTester(page, self.vlm_evaluator)
                button_results = await button_tester.test_all_buttons(
                    max_buttons=self.max_buttons_per_page,
                    return_to_page=True
                )
                logger.info(f"  Tested {len(button_results)} elements")
            
            # 4. Responsive testing (optional)
            responsive_results = []
            responsive_score = None
            if self.test_responsive:
                logger.info("  Testing responsive design...")
                responsive_checker = ResponsiveChecker(page, self.vlm_evaluator)
                responsive_results = await responsive_checker.check_all_viewports(
                    page_name=route,
                    viewports=["mobile", "tablet"]  # Test mobile + tablet
                )
                
                # Calculate responsive score
                responsive_score, responsive_details = \
                    responsive_checker.calculate_responsive_score(responsive_results)
                
                logger.info(f"  Responsive score: {responsive_score:.1f}/10")
            
            # 5. Save screenshots
            self._save_screenshots(route, desktop_screenshot, responsive_results)
            
            # 6. Return results
            return {
                "route": route,
                "url": url,
                "status": "success",
                "desktop": desktop_eval,
                "buttons": button_results,
                "responsive": responsive_results,
                "responsive_score": responsive_score
            }
        
        except Exception as e:
            logger.error(f"  ERROR: {e}")
            return {
                "route": route,
                "url": url,
                "status": "error",
                "error": str(e)
            }
        
        finally:
            await page.close()
    
    def _calculate_overall_scores(self, pages: List[Dict]) -> Dict[str, float]:
        """
        Calculate overall scores across all pages.
        
        Args:
            pages: List of page test results
        
        Returns:
            {
                "average": 7.5,
                "desktop_avg": 7.8,
                "responsive_avg": 7.2,
                "button_success_rate": 0.85
            }
        """
        successful_pages = [p for p in pages if p.get("status") == "success"]
        
        if not successful_pages:
            return {"average": 0.0, "error": "No successful page tests"}
        
        # Desktop scores
        desktop_scores = [
            p["desktop"]["overall_score"]
            for p in successful_pages
            if "desktop" in p and "overall_score" in p["desktop"]
        ]
        desktop_avg = sum(desktop_scores) / len(desktop_scores) if desktop_scores else 0
        
        # Responsive scores
        responsive_scores = [
            p["responsive_score"]
            for p in successful_pages
            if p.get("responsive_score") is not None
        ]
        responsive_avg = sum(responsive_scores) / len(responsive_scores) if responsive_scores else 0
        
        # Button success rate
        total_buttons = sum(len(p.get("buttons", [])) for p in successful_pages)
        successful_clicks = sum(
            sum(1 for b in p.get("buttons", []) if b.get("clicked"))
            for p in successful_pages
        )
        button_success_rate = successful_clicks / total_buttons if total_buttons > 0 else 0
        
        # Overall average
        scores_to_average = [desktop_avg]
        if responsive_avg > 0:
            scores_to_average.append(responsive_avg)
        
        average = sum(scores_to_average) / len(scores_to_average)
        
        return {
            "average": round(average, 2),
            "desktop_avg": round(desktop_avg, 2),
            "responsive_avg": round(responsive_avg, 2),
            "button_success_rate": round(button_success_rate, 2),
            "pages_tested": len(successful_pages),
            "pages_failed": len(pages) - len(successful_pages)
        }
    
    def _generate_summary(self, results: Dict) -> Dict[str, Any]:
        """Generate human-readable summary."""
        overall = results["overall_scores"]
        pages = results["pages"]
        
        # Collect all issues and recommendations
        all_issues = []
        all_recommendations = []
        
        for page in pages:
            if page.get("status") == "success" and "desktop" in page:
                all_issues.extend(page["desktop"].get("issues", []))
                all_recommendations.extend(page["desktop"].get("recommendations", []))
        
        # Deduplicate
        unique_issues = list(set(all_issues))
        unique_recommendations = list(set(all_recommendations))
        
        return {
            "overall_score": overall.get("average", 0),
            "grade": self._score_to_grade(overall.get("average", 0)),
            "pages_tested": overall.get("pages_tested", 0),
            "pages_failed": overall.get("pages_failed", 0),
            "button_success_rate": overall.get("button_success_rate", 0),
            "total_issues": len(unique_issues),
            "total_recommendations": len(unique_recommendations),
            "top_issues": unique_issues[:5],
            "top_recommendations": unique_recommendations[:5]
        }
    
    def _score_to_grade(self, score: float) -> str:
        """Convert numeric score to letter grade."""
        if score >= 9.0:
            return "A+"
        elif score >= 8.0:
            return "A"
        elif score >= 7.0:
            return "B"
        elif score >= 6.0:
            return "C"
        elif score >= 5.0:
            return "D"
        else:
            return "F"
    
    def _save_screenshots(
        self,
        route: str,
        desktop_screenshot: bytes,
        responsive_results: List[Dict]
    ):
        """Save screenshots to artifacts directory."""
        # Create route-specific directory
        route_name = route.strip('/').replace('/', '_') or 'home'
        route_dir = self.artifacts_dir / "screenshots" / route_name
        route_dir.mkdir(parents=True, exist_ok=True)
        
        # Save desktop screenshot
        desktop_path = route_dir / "desktop.png"
        desktop_path.write_bytes(desktop_screenshot)
        
        # Save responsive screenshots
        for result in responsive_results:
            if "screenshot" in result:
                viewport_name = result["viewport"]
                viewport_path = route_dir / f"{viewport_name}.png"
                viewport_path.write_bytes(result["screenshot"])
        
        logger.debug(f"Screenshots saved: {route_dir}")
    
    def _save_report(self, results: Dict):
        """Save JSON report."""
        # Remove screenshot bytes from report (too large)
        report = self._prepare_report_for_json(results)
        
        report_path = self.artifacts_dir / "vlm_report.json"
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False)
        )
        
        logger.info(f"Report saved: {report_path}")
    
    def _prepare_report_for_json(self, results: Dict) -> Dict:
        """Remove binary data from results for JSON serialization."""
        import copy
        report = copy.deepcopy(results)
        
        # Remove screenshot bytes
        for page in report.get("pages", []):
            for responsive_result in page.get("responsive", []):
                if "screenshot" in responsive_result:
                    del responsive_result["screenshot"]
        
        return report


# Convenience function for quick testing
async def quick_test(
    app_url: str,
    routes: List[str] = None,
    vlm_provider: str = "openai"
) -> Dict:
    """
    Quick visual test with default settings.
    
    Args:
        app_url: Application URL
        routes: Routes to test (defaults to ["/"])
        vlm_provider: VLM provider
    
    Returns:
        Test results
    """
    if routes is None:
        routes = ["/"]
    
    tester = VisualTester(
        app_url=app_url,
        routes=routes,
        vlm_provider=vlm_provider
    )
    
    return await tester.run_full_audit()
