"""
Docker Manager for Visual Testing.

Manages Docker Compose lifecycle for visual testing.
"""

import asyncio
import logging
import shutil
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
import requests

logger = logging.getLogger(__name__)


def _get_compose_cmd() -> List[str]:
    """Return the best available docker compose command prefix."""
    # Docker v2 plugin: 'docker compose'
    if shutil.which("docker"):
        try:
            result = subprocess.run(
                ["docker", "compose", "version"],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                return ["docker", "compose"]
        except Exception:
            pass
    # Fallback: legacy standalone binary
    if shutil.which("docker-compose"):
        return ["docker-compose"]
    raise RuntimeError(
        "Neither 'docker compose' (v2 plugin) nor 'docker-compose' (v1) found. "
        "Please install Docker with Compose support."
    )


_COMPOSE_CMD: Optional[List[str]] = None


def get_compose_cmd() -> List[str]:
    """Cached compose command detection."""
    global _COMPOSE_CMD
    if _COMPOSE_CMD is None:
        _COMPOSE_CMD = _get_compose_cmd()
        logger.info(f"Using compose command: {' '.join(_COMPOSE_CMD)}")
    return _COMPOSE_CMD


class DockerManager:
    """
    Manages Docker Compose for visual testing.
    
    Handles:
    - Starting/stopping containers
    - Healthcheck polling
    - Graceful shutdown
    - Log collection
    """
    
    def __init__(
        self,
        project_dir: Path,
        compose_file: Path,
        app_port: int = 3000,
        app_host: str = "localhost",
        healthcheck_timeout: int = 60,
        healthcheck_interval: int = 2
    ):
        """
        Initialize Docker manager.
        
        Args:
            project_dir: Project directory (contains Dockerfile)
            compose_file: Path to docker-compose.yml
            app_port: Application port
            healthcheck_timeout: Max time to wait for app (seconds)
            healthcheck_interval: Time between healthchecks (seconds)
        """
        self.project_dir = Path(project_dir)
        self.compose_file = Path(compose_file)
        self.app_port = app_port
        self.app_host = app_host
        self.healthcheck_timeout = healthcheck_timeout
        self.healthcheck_interval = healthcheck_interval
        
        self.is_running = False
        self.containers = []
        
        logger.info(f"DockerManager initialized: {project_dir}")
    
    async def start(
        self,
        env_vars: Optional[Dict[str, str]] = None,
        services: Optional[List[str]] = None,
    ) -> bool:
        """
        Start Docker Compose services.

        Args:
            env_vars: Environment variables for docker-compose
            services: Explicit list of service names to start.
                      Pass None to start all services in the file.

        Returns:
            True if started successfully
        """
        logger.info("Starting Docker Compose services...")

        try:
            # Build environment
            env = self._build_env(env_vars)

            # Start services
            cmd = get_compose_cmd() + [
                "-f", str(self.compose_file),
                "up",
                "-d",  # Detached mode
                "--build",  # Rebuild if needed
            ]
            if services:
                cmd.extend(services)
            
            result = subprocess.run(
                cmd,
                cwd=self.project_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes max for build
            )
            
            if result.returncode != 0:
                logger.error(f"Docker Compose failed: {result.stderr}")
                return False
            
            logger.info("Docker Compose started")
            self.is_running = True
            
            # Wait for app to be healthy
            if not await self.wait_for_app_ready():
                logger.error("App failed to become healthy")
                logger.error("App logs:\n%s", self.get_logs("app"))
                await self.stop()
                return False
            
            logger.info("Application is ready")
            return True
        
        except subprocess.TimeoutExpired:
            logger.error("Docker Compose startup timed out")
            return False
        except Exception as e:
            logger.error(f"Failed to start Docker Compose: {e}")
            return False
    
    async def stop(self) -> bool:
        """
        Stop Docker Compose services.
        
        Returns:
            True if stopped successfully
        """
        if not self.is_running:
            logger.warning("Docker Compose is not running")
            return True
        
        logger.info("Stopping Docker Compose services...")
        
        try:
            cmd = get_compose_cmd() + [
                "-f", str(self.compose_file),
                "down",
                "-v"  # Remove volumes
            ]
            
            result = subprocess.run(
                cmd,
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                logger.warning(f"Docker Compose stop warning: {result.stderr}")
            
            logger.info("Docker Compose stopped")
            self.is_running = False
            return True
        
        except Exception as e:
            logger.error(f"Failed to stop Docker Compose: {e}")
            return False
    
    async def wait_for_app_ready(self) -> bool:
        """
        Wait for application to be healthy.
        
        Returns:
            True if app became healthy within timeout
        """
        logger.info(f"Waiting for app on port {self.app_port}...")
        
        start_time = time.time()
        
        while time.time() - start_time < self.healthcheck_timeout:
            try:
                response = requests.get(
                    f"http://{self.app_host}:{self.app_port}",
                    timeout=3
                )
                
                if response.status_code < 500:
                    logger.info("App is healthy")
                    return True
            
            except requests.RequestException:
                pass
            
            await asyncio.sleep(self.healthcheck_interval)
        
        logger.error(f"App did not become healthy within {self.healthcheck_timeout}s")
        return False
    
    def get_logs(self, service: str = "app") -> str:
        """
        Get logs from a service.
        
        Args:
            service: Service name
        
        Returns:
            Log output
        """
        try:
            cmd = get_compose_cmd() + [
                "-f", str(self.compose_file),
                "logs",
                "--tail=100",
                service
            ]
            
            result = subprocess.run(
                cmd,
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            return result.stdout
        
        except Exception as e:
            logger.error(f"Failed to get logs: {e}")
            return ""
    
    def _build_env(self, env_vars: Optional[Dict[str, str]]) -> Dict[str, str]:
        """Build environment variables for docker-compose."""
        import os
        
        env = os.environ.copy()
        
        # Add project-specific vars
        env["PROJECT_DIR"] = str(self.project_dir)
        env["APP_PORT"] = str(self.app_port)
        env["APP_HOST"] = self.app_host
        
        # Add custom vars
        if env_vars:
            env.update(env_vars)
        
        return env
    
    async def __aenter__(self):
        """Context manager entry."""
        await self.start()
        return self
    
    async def __aexit__(self, *args):
        """Context manager exit."""
        await self.stop()


class AppStartupError(Exception):
    """Raised when application fails to start."""
    pass


# Convenience function
async def run_visual_test_with_docker(
    project_dir: Path,
    routes: list,
    vlm_provider: str = "openai",
    vlm_model: Optional[str] = None,
    artifacts_dir: Optional[Path] = None,
    app_port: int = 3000,
    app_host: str = "localhost",
    test_buttons: bool = True,
    test_responsive: bool = True,
    max_buttons_per_page: int = 10,
    healthcheck_timeout: int = 60,
    healthcheck_interval: int = 2,
) -> Dict[str, Any]:
    """
    Run visual test with Docker orchestration.
    
    Args:
        project_dir: Project directory
        routes: Routes to test
        vlm_provider: VLM provider
        vlm_model: Optional explicit model name
        artifacts_dir: Artifacts directory
        app_port: Application port
        app_host: Application host
        test_buttons: Enable button testing
        test_responsive: Enable responsive testing
        max_buttons_per_page: Max interactive elements per page
        healthcheck_timeout: App startup timeout
        healthcheck_interval: Polling interval
    
    Returns:
        Visual test results
    """
    from shinka.visual_testing import VisualTester
    
    compose_file = Path(__file__).parent.parent.parent / "docker" / "docker-compose.visual-test.yml"
    
    env_vars = {
        "ROUTES": ",".join(routes),
        "VLM_PROVIDER": vlm_provider,
        "VLM_MODEL": vlm_model or "",
        "TEST_BUTTONS": str(test_buttons).lower(),
        "TEST_RESPONSIVE": str(test_responsive).lower(),
        "MAX_BUTTONS_PER_PAGE": str(max_buttons_per_page),
        "HEALTHCHECK_TIMEOUT": str(healthcheck_timeout),
        "HEALTHCHECK_INTERVAL": str(healthcheck_interval),
    }

    docker = DockerManager(
        project_dir=project_dir,
        compose_file=compose_file,
        app_port=app_port,
        app_host=app_host,
        healthcheck_timeout=healthcheck_timeout,
        healthcheck_interval=healthcheck_interval,
    )

    # Start only the "app" service — the visual tester runs locally via Playwright,
    # so we don't need the "visual-tester" Docker service.
    started = await docker.start(env_vars=env_vars, services=["app"])
    if not started:
        raise AppStartupError(
            f"Failed to start app container for visual testing in {project_dir}"
        )

    try:
        # Run visual testing
        tester = VisualTester(
            app_url=f"http://{docker.app_host}:{docker.app_port}",
            routes=routes,
            vlm_provider=vlm_provider,
            vlm_model=vlm_model,
            artifacts_dir=artifacts_dir,
            test_buttons=test_buttons,
            test_responsive=test_responsive,
            max_buttons_per_page=max_buttons_per_page,
        )

        return await tester.run_full_audit()
    finally:
        await docker.stop()
