"""
Button and Interactive Element Tester.

Tests functionality of buttons, links, and other interactive elements.
"""

import logging
from typing import List, Dict, Any
from playwright.async_api import Page

logger = logging.getLogger(__name__)


class ButtonTester:
    """
    Tests interactive elements (buttons, links, inputs).
    
    Uses VLM to compare before/after screenshots to verify
    that interactions produce expected visual changes.
    """
    
    def __init__(self, page: Page, vlm_evaluator):
        """
        Initialize button tester.
        
        Args:
            page: Playwright page instance
            vlm_evaluator: VLMEvaluator instance for comparison
        """
        self.page = page
        self.vlm_evaluator = vlm_evaluator
    
    async def discover_interactive_elements(self) -> List[Dict[str, Any]]:
        """
        Find all interactive elements on the page.
        
        Returns:
            List of element info dicts with selector, text, type, etc.
        """
        elements = await self.page.evaluate("""
            () => {
                const interactive = document.querySelectorAll(
                    'a, button, input, select, textarea, [role="button"], [onclick], [tabindex]'
                );
                
                return Array.from(interactive).map((el, index) => {
                    const rect = el.getBoundingClientRect();
                    
                    return {
                        index: index,
                        tag: el.tagName,
                        text: el.textContent?.trim()?.substring(0, 50) || '',
                        selector: el.id ? `#${el.id}` :
                                 el.className ? `.${el.className.split(' ')[0]}` :
                                 `${el.tagName.toLowerCase()}:nth-of-type(${index + 1})`,
                        type: el.type || null,
                        href: el.href || null,
                        visible: el.offsetParent !== null,
                        rect: {
                            x: rect.x,
                            y: rect.y,
                            width: rect.width,
                            height: rect.height
                        }
                    };
                });
            }
        """)
        
        # Filter only visible elements
        visible_elements = [el for el in elements if el['visible']]
        
        logger.info(
            f"Discovered {len(visible_elements)} interactive elements "
            f"({len(elements)} total)"
        )
        
        return visible_elements
    
    async def test_button(
        self,
        selector: str,
        element_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Test a single button/interactive element.
        
        Args:
            selector: CSS selector for the element
            element_info: Element metadata
        
        Returns:
            {
                "element": {...},
                "clicked": true/false,
                "visual_change": {...},
                "error": "..." (if failed)
            }
        """
        logger.debug(f"Testing element: {selector}")
        
        try:
            # Screenshot BEFORE click
            before_screenshot = await self.page.screenshot(type="png")
            
            # Try to click
            try:
                await self.page.click(selector, timeout=5000)
                await self.page.wait_for_timeout(1000)  # Wait for animations
                clicked = True
                error = None
            except Exception as e:
                clicked = False
                error = str(e)
                logger.warning(f"Click failed on {selector}: {e}")
            
            # Screenshot AFTER click
            after_screenshot = await self.page.screenshot(type="png")
            
            # Compare with VLM (only if clicked successfully)
            visual_change = None
            if clicked:
                visual_change = self.vlm_evaluator.compare_screenshots(
                    before_screenshot,
                    after_screenshot,
                    action_description=f"Click on {element_info['tag']}: {element_info['text']}"
                )
            
            return {
                "element": element_info,
                "clicked": clicked,
                "visual_change": visual_change,
                "error": error
            }
        
        except Exception as e:
            logger.error(f"Button test failed for {selector}: {e}")
            return {
                "element": element_info,
                "clicked": False,
                "visual_change": None,
                "error": str(e)
            }
    
    async def test_all_buttons(
        self,
        max_buttons: int = 10,
        return_to_page: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Test multiple interactive elements.
        
        Args:
            max_buttons: Maximum number of elements to test
            return_to_page: Return to original page after each test
        
        Returns:
            List of test results
        """
        # Get current URL for returning
        original_url = self.page.url
        
        # Discover elements
        elements = await self.discover_interactive_elements()
        
        # Limit to max_buttons
        elements_to_test = elements[:max_buttons]
        
        logger.info(f"Testing {len(elements_to_test)} interactive elements")
        
        results = []
        
        for element in elements_to_test:
            # Test element
            result = await self.test_button(element['selector'], element)
            results.append(result)
            
            # Return to original page if needed
            if return_to_page and self.page.url != original_url:
                try:
                    await self.page.goto(original_url, wait_until="networkidle")
                    await self.page.wait_for_timeout(1000)
                except Exception as e:
                    logger.warning(f"Failed to return to page: {e}")
        
        # Summary
        successful_clicks = sum(1 for r in results if r['clicked'])
        visual_changes = sum(
            1 for r in results
            if r.get('visual_change', {}).get('changed', False)
        )
        
        logger.info(
            f"Button testing complete: "
            f"{successful_clicks}/{len(results)} clicked, "
            f"{visual_changes} visual changes detected"
        )
        
        return results
