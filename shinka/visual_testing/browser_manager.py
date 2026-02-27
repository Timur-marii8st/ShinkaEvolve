"""
Browser Manager for headless browser control.

Manages Playwright browser lifecycle for visual testing.
"""

import logging
from typing import Optional, Dict
from playwright.async_api import async_playwright, Browser, Page, Playwright

logger = logging.getLogger(__name__)


class BrowserManager:
    """
    Manages headless browser for visual testing.
    
    Uses Playwright Chromium for consistent cross-platform rendering.
    Supports both headless and headed modes for debugging.
    """
    
    def __init__(self, headless: bool = True, slow_mo: int = 0):
        """
        Initialize browser manager.
        
        Args:
            headless: Run browser in headless mode (no GUI)
            slow_mo: Slow down operations by N milliseconds (for debugging)
        """
        self.headless = headless
        self.slow_mo = slow_mo
        self.browser: Optional[Browser] = None
        self.playwright: Optional[Playwright] = None
    
    async def __aenter__(self):
        """Start browser (async context manager)."""
        self.playwright = await async_playwright().start()
        
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
            args=[
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--disable-software-rasterizer',
            ]
        )
        
        logger.info(f"Browser launched (headless={self.headless})")
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Stop browser (async context manager)."""
        if self.browser:
            await self.browser.close()
            logger.debug("Browser closed")
        
        if self.playwright:
            await self.playwright.stop()
            logger.debug("Playwright stopped")
    
    async def new_page(
        self,
        viewport: Optional[Dict[str, int]] = None,
        device_scale_factor: int = 2
    ) -> Page:
        """
        Create new browser page.
        
        Args:
            viewport: Viewport size {"width": 1920, "height": 1080}
            device_scale_factor: Pixel density (2 = Retina)
        
        Returns:
            Playwright Page instance
        """
        if not self.browser:
            raise RuntimeError("Browser not started. Use 'async with' context.")
        
        if viewport is None:
            viewport = {"width": 1920, "height": 1080}
        
        context = await self.browser.new_context(
            viewport=viewport,
            device_scale_factor=device_scale_factor,
            # Disable animations for consistent screenshots
            reduced_motion="reduce",
        )

        page = await context.new_page()

        # Set reasonable timeouts
        page.set_default_timeout(30000)  # 30 seconds
        page.set_default_navigation_timeout(30000)

        # Close context when page closes so we don't leak browser contexts
        page.on("close", lambda _: context.close())

        logger.debug(f"New page created: {viewport['width']}x{viewport['height']}")

        return page
