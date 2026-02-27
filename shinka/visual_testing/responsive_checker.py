"""
Responsive Design Checker.

Tests application across different viewport sizes (desktop, tablet, mobile).
"""

import logging
from typing import List, Dict, Tuple
from playwright.async_api import Page

logger = logging.getLogger(__name__)


class ResponsiveChecker:
    """
    Checks responsive design across multiple viewport sizes.
    
    Tests common breakpoints:
    - Desktop: 1920x1080
    - Laptop: 1366x768
    - Tablet: 768x1024
    - Mobile: 375x812 (iPhone X)
    """
    
    VIEWPORTS = {
        "desktop": {"width": 1920, "height": 1080},
        "laptop": {"width": 1366, "height": 768},
        "tablet": {"width": 768, "height": 1024},
        "mobile": {"width": 375, "height": 812},
    }
    
    def __init__(self, page: Page, vlm_evaluator):
        """
        Initialize responsive checker.
        
        Args:
            page: Playwright page instance
            vlm_evaluator: VLMEvaluator for design assessment
        """
        self.page = page
        self.vlm_evaluator = vlm_evaluator
    
    async def check_viewport(
        self,
        viewport_name: str,
        viewport_size: Dict[str, int],
        page_name: str
    ) -> Dict:
        """
        Check design at specific viewport size.
        
        Args:
            viewport_name: Name of viewport (e.g., "mobile")
            viewport_size: {"width": 375, "height": 812}
            page_name: Name of the page being tested
        
        Returns:
            {
                "viewport": "mobile",
                "size": {"width": 375, "height": 812},
                "screenshot": <bytes>,
                "design_eval": {...},
                "layout_issues": [...]
            }
        """
        logger.debug(f"Checking {viewport_name} viewport: {viewport_size}")
        
        try:
            # Set viewport
            await self.page.set_viewport_size(viewport_size)
            await self.page.wait_for_timeout(1000)  # Wait for reflow
            
            # Take screenshot
            screenshot = await self.page.screenshot(
                full_page=True,
                type="png"
            )
            
            # VLM evaluation
            design_eval = self.vlm_evaluator.evaluate_design(
                screenshot,
                page_name=f"{page_name} ({viewport_name})",
                context=f"Viewport: {viewport_size['width']}x{viewport_size['height']}"
            )
            
            # Check for layout issues
            layout_issues = await self._detect_layout_issues(viewport_size)
            
            return {
                "viewport": viewport_name,
                "size": viewport_size,
                "screenshot": screenshot,
                "design_eval": design_eval,
                "layout_issues": layout_issues
            }
        
        except Exception as e:
            logger.error(f"Viewport check failed for {viewport_name}: {e}")
            return {
                "viewport": viewport_name,
                "size": viewport_size,
                "error": str(e)
            }
    
    async def check_all_viewports(
        self,
        page_name: str,
        viewports: List[str] = None
    ) -> List[Dict]:
        """
        Check design across multiple viewports.
        
        Args:
            page_name: Name of the page
            viewports: List of viewport names to test (None = all)
        
        Returns:
            List of viewport check results
        """
        if viewports is None:
            viewports = list(self.VIEWPORTS.keys())
        
        logger.info(f"Checking {len(viewports)} viewports for {page_name}")
        
        results = []
        
        for viewport_name in viewports:
            if viewport_name not in self.VIEWPORTS:
                logger.warning(f"Unknown viewport: {viewport_name}")
                continue
            
            viewport_size = self.VIEWPORTS[viewport_name]
            result = await self.check_viewport(
                viewport_name, viewport_size, page_name
            )
            results.append(result)
        
        return results
    
    async def _detect_layout_issues(
        self,
        viewport_size: Dict[str, int]
    ) -> List[str]:
        """
        Detect common responsive layout issues.
        
        Args:
            viewport_size: Current viewport size
        
        Returns:
            List of detected issues
        """
        issues = []
        
        try:
            # Check for horizontal overflow
            has_overflow = await self.page.evaluate("""
                () => {
                    return document.documentElement.scrollWidth > window.innerWidth;
                }
            """)
            
            if has_overflow:
                issues.append("Horizontal overflow detected (content wider than viewport)")
            
            # Check for tiny text (< 12px on mobile)
            if viewport_size['width'] <= 768:
                tiny_text = await self.page.evaluate("""
                    () => {
                        const allText = document.querySelectorAll('p, span, div, a, button');
                        const tiny = Array.from(allText).filter(el => {
                            const size = parseFloat(window.getComputedStyle(el).fontSize);
                            return size < 12;
                        });
                        return tiny.length;
                    }
                """)
                
                if tiny_text > 0:
                    issues.append(f"Found {tiny_text} elements with text < 12px (hard to read on mobile)")
            
            # Check for tiny tap targets (< 44x44px on mobile)
            if viewport_size['width'] <= 768:
                tiny_buttons = await self.page.evaluate("""
                    () => {
                        const interactive = document.querySelectorAll('button, a, input[type="button"]');
                        const tiny = Array.from(interactive).filter(el => {
                            const rect = el.getBoundingClientRect();
                            return rect.width < 44 || rect.height < 44;
                        });
                        return tiny.length;
                    }
                """)
                
                if tiny_buttons > 0:
                    issues.append(
                        f"Found {tiny_buttons} tap targets < 44x44px "
                        f"(WCAG 2.1 minimum for mobile)"
                    )
            
            # Check for fixed positioning issues
            fixed_elements = await self.page.evaluate("""
                () => {
                    const fixed = document.querySelectorAll('*');
                    return Array.from(fixed).filter(el => {
                        return window.getComputedStyle(el).position === 'fixed';
                    }).length;
                }
            """)
            
            if fixed_elements > 5:
                issues.append(
                    f"Many fixed position elements ({fixed_elements}) "
                    f"may cause layout issues"
                )
        
        except Exception as e:
            logger.warning(f"Layout issue detection failed: {e}")
        
        return issues
    
    def calculate_responsive_score(
        self,
        viewport_results: List[Dict]
    ) -> Tuple[float, Dict]:
        """
        Calculate overall responsive design score.
        
        Args:
            viewport_results: Results from check_all_viewports()
        
        Returns:
            (score, details) where score is 0-10
        """
        if not viewport_results:
            return 0.0, {"error": "No viewport results"}
        
        # Average design scores across viewports
        design_scores = []
        for result in viewport_results:
            if "design_eval" in result and "overall_score" in result["design_eval"]:
                design_scores.append(result["design_eval"]["overall_score"])
        
        avg_design_score = sum(design_scores) / len(design_scores) if design_scores else 0
        
        # Count layout issues
        total_issues = sum(
            len(result.get("layout_issues", []))
            for result in viewport_results
        )
        
        # Penalty for layout issues
        issue_penalty = min(total_issues * 0.5, 3.0)  # Max -3 points
        
        # Final score
        responsive_score = max(0, avg_design_score - issue_penalty)
        
        details = {
            "avg_design_score": avg_design_score,
            "total_layout_issues": total_issues,
            "issue_penalty": issue_penalty,
            "viewports_tested": len(viewport_results)
        }
        
        return responsive_score, details
