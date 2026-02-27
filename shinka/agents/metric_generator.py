"""
Metric Generator - LLM-powered custom metric generation.

Allows Architect Agent to create new metrics for unique project requirements.
"""

import logging
import json
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CustomMetricSpec:
    """Specification for a custom metric."""
    
    name: str
    description: str
    category: str
    target_range: tuple
    target_operator: str
    weight: float
    calculation_code: str
    dependencies: List[str]
    rationale: str


class MetricGenerator:
    """
    Generates custom metrics using LLM.
    
    Can create metrics for:
    - Domain-specific requirements
    - Unique project constraints
    - Novel quality dimensions
    """
    
    def __init__(self, llm_client=None):
        """
        Initialize metric generator.
        
        Args:
            llm_client: LLM client for generation
        """
        self.llm_client = llm_client
        self._cache: Dict[str, CustomMetricSpec] = {}
    
    def generate_custom_metrics(
        self,
        prd: str,
        project_type: str,
        existing_metrics: List[str],
        max_metrics: int = 3
    ) -> List[CustomMetricSpec]:
        """
        Generate custom metrics for project.
        
        Args:
            prd: Product Requirements Document
            project_type: Type of project
            existing_metrics: Already selected metrics
            max_metrics: Maximum custom metrics to generate
        
        Returns:
            List of custom metric specifications
        """
        if not self.llm_client:
            logger.warning("No LLM client - cannot generate custom metrics")
            return []
        
        logger.info(f"Generating up to {max_metrics} custom metrics...")
        
        # Build prompt
        prompt = self._build_generation_prompt(
            prd, project_type, existing_metrics, max_metrics
        )
        
        try:
            # Query LLM
            response = self.llm_client.query(
                prompt,
                max_tokens=2000,
                temperature=0.7
            )
            
            # Parse response
            custom_metrics = self._parse_llm_response(response)
            
            # Validate and cache
            validated = []
            for spec in custom_metrics[:max_metrics]:
                if self._validate_metric_spec(spec):
                    self._cache[spec.name] = spec
                    validated.append(spec)
                    logger.info(f"Generated custom metric: {spec.name}")
            
            return validated
        
        except Exception as e:
            logger.error(f"Custom metric generation failed: {e}")
            return []
    
    def _build_generation_prompt(
        self,
        prd: str,
        project_type: str,
        existing_metrics: List[str],
        max_metrics: int
    ) -> str:
        """Build prompt for LLM."""
        
        prompt = f"""You are an expert software architect defining quality metrics.

PROJECT TYPE: {project_type}

PRD SUMMARY:
{prd[:1500]}...

EXISTING METRICS:
{', '.join(existing_metrics)}

TASK: Generate {max_metrics} CUSTOM quality metrics that are:
1. Specific to this project's unique requirements
2. NOT covered by existing metrics
3. Measurable and quantifiable
4. Relevant to project success

For each metric, provide:
- name: snake_case identifier (e.g., "api_latency_p99")
- description: Clear explanation of what it measures
- category: One of [visual, usability, engagement, game, performance, security, custom]
- target_range: Tuple of (min, max) or (threshold,) for single value
- target_operator: One of ["range", ">", "<", ">=", "<=", "=="]
- weight: Importance weight 0.0-1.0
- calculation_code: Python function to calculate metric (use simple math/statistics)
- dependencies: List of required libraries (e.g., ["numpy", "scipy"])
- rationale: Why this metric matters for THIS project

RESPOND WITH VALID JSON ARRAY:
[
  {{
    "name": "metric_name",
    "description": "What it measures",
    "category": "custom",
    "target_range": [0.5, 0.8],
    "target_operator": "range",
    "weight": 0.15,
    "calculation_code": "def calculate(data):\\n    return sum(data) / len(data)",
    "dependencies": ["numpy"],
    "rationale": "Why it matters"
  }}
]

IMPORTANT:
- Focus on UNIQUE aspects of this project
- Make metrics ACTIONABLE (developer can optimize for them)
- Keep calculation_code SIMPLE (no complex ML models)
- Use standard libraries only (numpy, scipy, statistics)

JSON ARRAY:"""
        
        return prompt
    
    def _parse_llm_response(self, response: str) -> List[CustomMetricSpec]:
        """Parse LLM response into metric specs."""
        
        try:
            # Extract JSON from response
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            
            if json_start == -1 or json_end == 0:
                logger.error("No JSON array found in response")
                return []
            
            json_str = response[json_start:json_end]
            metrics_data = json.loads(json_str)
            
            # Convert to CustomMetricSpec objects
            specs = []
            for data in metrics_data:
                spec = CustomMetricSpec(
                    name=data['name'],
                    description=data['description'],
                    category=data['category'],
                    target_range=tuple(data['target_range']),
                    target_operator=data['target_operator'],
                    weight=float(data['weight']),
                    calculation_code=data['calculation_code'],
                    dependencies=data.get('dependencies', []),
                    rationale=data['rationale']
                )
                specs.append(spec)
            
            return specs
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            logger.debug(f"Response: {response}")
            return []
        
        except KeyError as e:
            logger.error(f"Missing required field: {e}")
            return []
        
        except Exception as e:
            logger.error(f"Unexpected error parsing response: {e}")
            return []
    
    def _validate_metric_spec(self, spec: CustomMetricSpec) -> bool:
        """Validate metric specification."""
        
        # Check name
        if not spec.name or not spec.name.replace('_', '').isalnum():
            logger.warning(f"Invalid metric name: {spec.name}")
            return False
        
        # Check weight
        if not (0.0 <= spec.weight <= 1.0):
            logger.warning(f"Invalid weight: {spec.weight}")
            return False
        
        # Check target_range
        if not spec.target_range or len(spec.target_range) == 0:
            logger.warning(f"Invalid target_range: {spec.target_range}")
            return False
        
        # Check operator
        valid_operators = ["range", ">", "<", ">=", "<=", "=="]
        if spec.target_operator not in valid_operators:
            logger.warning(f"Invalid operator: {spec.target_operator}")
            return False
        
        # Check calculation_code (basic syntax check)
        if not spec.calculation_code or 'def ' not in spec.calculation_code:
            logger.warning(f"Invalid calculation_code")
            return False
        
        return True
    
    def get_cached_metric(self, name: str) -> Optional[CustomMetricSpec]:
        """Get cached custom metric."""
        return self._cache.get(name)
    
    def list_cached_metrics(self) -> List[str]:
        """List all cached custom metric names."""
        return list(self._cache.keys())
    
    def clear_cache(self):
        """Clear metric cache."""
        self._cache.clear()


def create_dynamic_metric_class(spec: CustomMetricSpec):
    """
    Create a Metric class dynamically from specification.
    
    Args:
        spec: Custom metric specification
    
    Returns:
        Metric class instance
    """
    from shinka.metrics.base import Metric, MetricCategory, MetricResult
    
    # Map category string to enum
    category_map = {
        'visual': MetricCategory.VISUAL,
        'usability': MetricCategory.USABILITY,
        'engagement': MetricCategory.ENGAGEMENT,
        'game': MetricCategory.GAME,
        'performance': MetricCategory.PERFORMANCE,
        'security': MetricCategory.CUSTOM,
        'custom': MetricCategory.CUSTOM,
    }

    category = category_map.get(spec.category, MetricCategory.CUSTOM)
    
    # Create calculation function from code
    import ast
    import threading

    def _exec_with_timeout(code: str, namespace: dict, timeout: float = 5.0) -> None:
        """Run exec() in a daemon thread so infinite loops can be abandoned."""
        exc_box: list = []

        def _target():
            try:
                exec(code, namespace)
            except Exception as e:
                exc_box.append(e)

        t = threading.Thread(target=_target, daemon=True)
        t.start()
        t.join(timeout=timeout)
        if t.is_alive():
            raise TimeoutError(
                f"Calculation code exceeded {timeout}s — possible infinite loop"
            )
        if exc_box:
            raise exc_box[0]

    try:
        # Validate syntax before executing
        ast.parse(spec.calculation_code)

        # Restrict builtins to safe math/stats operations only
        safe_builtins = {
            "abs": abs, "min": min, "max": max, "sum": sum, "len": len,
            "round": round, "range": range, "enumerate": enumerate,
            "zip": zip, "map": map, "filter": filter, "sorted": sorted,
            "list": list, "dict": dict, "tuple": tuple, "set": set,
            "int": int, "float": float, "bool": bool, "str": str,
            "isinstance": isinstance, "hasattr": hasattr,
        }
        namespace: dict = {"__builtins__": safe_builtins}
        _exec_with_timeout(spec.calculation_code, namespace, timeout=5.0)

        # Find the function (should be named 'calculate')
        calc_func = namespace.get('calculate')
        if not calc_func:
            # Try to find any function
            for name, obj in namespace.items():
                if callable(obj) and not name.startswith('__'):
                    calc_func = obj
                    break

        if not calc_func:
            logger.error(f"No calculation function found in: {spec.calculation_code}")
            calc_func = lambda data: 0.0

    except (SyntaxError, TimeoutError) as e:
        logger.error(f"Failed to create calculation function: {e}")
        calc_func = lambda data: 0.0
    except Exception as e:
        logger.error(f"Failed to create calculation function: {e}")
        calc_func = lambda data: 0.0
    
    # Create custom metric class
    class DynamicMetric(Metric):
        def __init__(self):
            super().__init__(
                name=spec.name,
                description=spec.description,
                category=category,
                target_range=spec.target_range,
                target_operator=spec.target_operator,
                weight=spec.weight
            )
            self.calculation_func = calc_func
            self.dependencies = spec.dependencies
            self.rationale = spec.rationale
        
        def calculate(self, data: Any) -> float:
            """Calculate metric value using the LLM-generated function."""
            result_box: list = [0.0]
            exc_box: list = []

            def _run() -> None:
                try:
                    result_box[0] = float(self.calculation_func(data))
                except Exception as e:
                    exc_box.append(e)

            t = threading.Thread(target=_run, daemon=True)
            t.start()
            t.join(timeout=5.0)
            if t.is_alive():
                logger.error(f"Metric '{self.name}' calculation exceeded 5s — infinite loop?")
                return 0.0
            if exc_box:
                logger.error(f"Metric '{self.name}' calculation failed: {exc_box[0]}")
                return 0.0
            return result_box[0]
    
    return DynamicMetric()
