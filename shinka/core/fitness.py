"""
Multi-component Fitness Calculator for Evo-Software-Factory.

Provides gradient-based fitness instead of binary pass/fail.
This allows evolution to make progress even when tests are failing.
"""

import logging
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class FitnessWeights:
    """Weights for fitness components."""
    
    test_pass_rate: float = 0.25
    test_improvement: float = 0.15
    code_coverage: float = 0.10
    syntax_valid: float = 0.10
    complexity_penalty: float = 0.10
    quality_metrics: float = 0.10  # Quality metrics from Architect
    visual_vlm_metrics: float = 0.20  # NEW: VLM-based visual quality
    
    def __post_init__(self):
        """Validate weights sum to 1.0."""
        total = (
            self.test_pass_rate +
            self.test_improvement +
            self.code_coverage +
            self.syntax_valid +
            self.complexity_penalty +
            self.quality_metrics +
            self.visual_vlm_metrics
        )
        if abs(total - 1.0) > 0.01:
            logger.warning(f"Fitness weights sum to {total}, not 1.0. Normalizing...")
            # Normalize
            self.test_pass_rate /= total
            self.test_improvement /= total
            self.code_coverage /= total
            self.syntax_valid /= total
            self.complexity_penalty /= total
            self.quality_metrics /= total
            self.visual_vlm_metrics /= total
    
    def redistribute_if_missing(self, missing_components: list) -> 'FitnessWeights':
        """
        Redistribute weights if some components are unavailable.
        
        Args:
            missing_components: List of component names that are unavailable
            
        Returns:
            New FitnessWeights with redistributed weights
        """
        weights_dict = {
            'test_pass_rate': self.test_pass_rate,
            'test_improvement': self.test_improvement,
            'code_coverage': self.code_coverage,
            'syntax_valid': self.syntax_valid,
            'complexity_penalty': self.complexity_penalty,
            'quality_metrics': self.quality_metrics,
            'visual_vlm_metrics': self.visual_vlm_metrics
        }
        
        # Calculate total weight of missing components
        missing_weight = sum(weights_dict[comp] for comp in missing_components if comp in weights_dict)
        
        # Remove missing components
        for comp in missing_components:
            if comp in weights_dict:
                weights_dict[comp] = 0.0
        
        # Redistribute to remaining components proportionally
        remaining_weight = 1.0 - missing_weight
        if remaining_weight > 0:
            for comp in weights_dict:
                if weights_dict[comp] > 0:
                    weights_dict[comp] = weights_dict[comp] / remaining_weight
        
        return FitnessWeights(**weights_dict)


@dataclass
class FitnessComponents:
    """Individual fitness components."""
    
    test_pass_rate: float = 0.0
    test_improvement: float = 0.0
    code_coverage: float = 0.0
    syntax_valid: float = 1.0  # Default to valid
    complexity_penalty: float = 0.0
    quality_metrics: float = 0.0  # Quality metrics score
    visual_vlm_metrics: float = 0.0  # NEW: VLM visual quality score
    
    # Metadata
    tests_passed: int = 0
    tests_failed: int = 0
    tests_total: int = 0
    coverage_line: float = 0.0
    coverage_branch: float = 0.0
    syntax_errors: int = 0
    complexity_score: float = 0.0
    metrics_passed: int = 0
    metrics_total: int = 0
    metrics_details: Dict[str, Any] = field(default_factory=dict)
    vlm_score: float = 0.0  # NEW: VLM overall score (0-10)
    vlm_details: Dict[str, Any] = field(default_factory=dict)  # NEW: VLM detailed results
    vlm_error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'components': {
                'test_pass_rate': self.test_pass_rate,
                'test_improvement': self.test_improvement,
                'code_coverage': self.code_coverage,
                'syntax_valid': self.syntax_valid,
                'complexity_penalty': self.complexity_penalty,
                'quality_metrics': self.quality_metrics,
                'visual_vlm_metrics': self.visual_vlm_metrics
            },
            'metadata': {
                'tests_passed': self.tests_passed,
                'tests_failed': self.tests_failed,
                'tests_total': self.tests_total,
                'coverage_line': self.coverage_line,
                'coverage_branch': self.coverage_branch,
                'syntax_errors': self.syntax_errors,
                'complexity_score': self.complexity_score,
                'metrics_passed': self.metrics_passed,
                'metrics_total': self.metrics_total,
                'metrics_details': self.metrics_details,
                'vlm_score': self.vlm_score,
                'vlm_details': self.vlm_details,
                'vlm_error': self.vlm_error,
            }
        }


class FitnessCalculator:
    """
    Calculates multi-component fitness for project evolution.
    
    Instead of binary pass/fail, provides gradient for evolution:
    - Even if tests fail, code that compiles gets points
    - Improving from 0/10 to 5/10 tests is rewarded
    - Coverage and code quality contribute to fitness
    """
    
    def __init__(
        self,
        weights: Optional[FitnessWeights] = None,
        complexity_threshold: float = 10.0,  # Cyclomatic complexity threshold
        enable_coverage: bool = True,
        visual_fail_as_zero: bool = True,
    ):
        """
        Initialize fitness calculator.
        
        Args:
            weights: Custom fitness weights (uses defaults if None)
            complexity_threshold: Threshold for complexity penalty
            enable_coverage: Whether to calculate coverage (requires pytest-cov)
        """
        self.weights = weights or FitnessWeights()
        self.complexity_threshold = complexity_threshold
        self.enable_coverage = enable_coverage
        self.visual_fail_as_zero = visual_fail_as_zero
    
    def calculate(
        self,
        test_results: Dict[str, Any],
        parent_test_results: Optional[Dict[str, Any]] = None,
        code_metrics: Optional[Dict[str, Any]] = None,
        coverage_data: Optional[Dict[str, Any]] = None,
        quality_metrics_results: Optional[Dict[str, Any]] = None,
        visual_vlm_results: Optional[Dict[str, Any]] = None
    ) -> Tuple[float, FitnessComponents]:
        """
        Calculate multi-component fitness.
        
        Args:
            test_results: Current test results
            parent_test_results: Parent's test results (for improvement calculation)
            code_metrics: Code quality metrics (complexity, etc.)
            coverage_data: Code coverage data
            quality_metrics_results: Quality metrics from Architect Agent
            visual_vlm_results: VLM visual testing results
            
        Returns:
            Tuple of (combined_fitness, components)
        """
        components = FitnessComponents()
        
        # Determine which components are available
        missing_components = []
        
        # 1. Test Pass Rate
        if 'passed' in test_results and 'total' in test_results:
            total = test_results['total']
            passed = test_results['passed']
            
            if total > 0:
                components.test_pass_rate = passed / total
            else:
                components.test_pass_rate = 0.5  # No tests = neutral
            
            components.tests_passed = passed
            components.tests_failed = test_results.get('failed', 0)
            components.tests_total = total
        else:
            missing_components.append('test_pass_rate')
        
        # 2. Test Improvement (compared to parent)
        if parent_test_results and 'passed' in parent_test_results and 'total' in parent_test_results:
            parent_total = parent_test_results['total']
            parent_passed = parent_test_results['passed']
            current_total = test_results.get('total', 0)
            current_passed = test_results.get('passed', 0)
            
            if parent_total > 0 and current_total > 0:
                parent_rate = parent_passed / parent_total
                current_rate = current_passed / current_total
                improvement = current_rate - parent_rate
                
                # Normalize improvement to [0, 1]
                # +50% improvement = 1.0, -50% = 0.0, no change = 0.5
                components.test_improvement = max(0.0, min(1.0, 0.5 + improvement))
            else:
                components.test_improvement = 0.5  # No comparison possible
        else:
            # No parent or first generation - neutral score
            components.test_improvement = 0.5
            if not parent_test_results:
                missing_components.append('test_improvement')
        
        # 3. Code Coverage
        if coverage_data and self.enable_coverage:
            line_coverage = coverage_data.get('line_coverage', 0.0)
            branch_coverage = coverage_data.get('branch_coverage', 0.0)
            
            # Weighted average: line coverage more important
            components.code_coverage = line_coverage * 0.7 + branch_coverage * 0.3
            components.coverage_line = line_coverage
            components.coverage_branch = branch_coverage
        else:
            missing_components.append('code_coverage')
        
        # 4. Syntax Valid
        if code_metrics:
            syntax_errors = code_metrics.get('syntax_errors', 0)
            components.syntax_errors = syntax_errors
            
            if syntax_errors == 0:
                components.syntax_valid = 1.0
            else:
                # Penalize based on number of errors
                components.syntax_valid = max(0.0, 1.0 - (syntax_errors * 0.1))
        else:
            # Assume valid if no metrics provided
            components.syntax_valid = 1.0
            missing_components.append('syntax_valid')
        
        # 5. Complexity Penalty
        if code_metrics and 'complexity_score' in code_metrics:
            complexity = code_metrics['complexity_score']
            components.complexity_score = complexity
            
            # Penalty increases as complexity exceeds threshold
            if complexity > self.complexity_threshold:
                excess = complexity - self.complexity_threshold
                # Penalty: 0.0 at threshold, 1.0 at 2x threshold
                penalty = min(1.0, excess / self.complexity_threshold)
                components.complexity_penalty = 1.0 - penalty
            else:
                components.complexity_penalty = 1.0  # No penalty
        else:
            # No penalty if no metrics
            components.complexity_penalty = 1.0
            missing_components.append('complexity_penalty')
        
        # 6. Quality Metrics (NEW)
        if quality_metrics_results:
            metrics_passed = quality_metrics_results.get('passed', 0)
            metrics_total = quality_metrics_results.get('total', 0)
            metrics_details = quality_metrics_results.get('details', {})
            
            if metrics_total > 0:
                components.quality_metrics = metrics_passed / metrics_total
            else:
                components.quality_metrics = 0.5  # No metrics = neutral
            
            components.metrics_passed = metrics_passed
            components.metrics_total = metrics_total
            components.metrics_details = metrics_details
        else:
            missing_components.append('quality_metrics')
        
        # 7. Visual VLM Metrics (NEW)
        if visual_vlm_results is not None:
            vlm_score = self._calculate_vlm_score(visual_vlm_results)
            components.visual_vlm_metrics = vlm_score
            overall_scores = visual_vlm_results.get('overall_scores') or {}
            components.vlm_score = overall_scores.get('average', 0.0)
            components.vlm_details = {
                'desktop_avg': overall_scores.get('desktop_avg', 0.0),
                'responsive_avg': overall_scores.get('responsive_avg', 0.0),
                'button_success_rate': overall_scores.get('button_success_rate', 0.0),
                'pages_tested': overall_scores.get('pages_tested', 0),
                'pages_failed': overall_scores.get('pages_failed', 0),
            }
            components.vlm_error = visual_vlm_results.get('error')
        else:
            components.visual_vlm_metrics = 0.0
            components.vlm_score = 0.0
            components.vlm_error = "missing_visual_vlm_results"
            if not self.visual_fail_as_zero:
                missing_components.append('visual_vlm_metrics')
        
        # Redistribute weights if components are missing
        effective_weights = self.weights
        if missing_components:
            logger.debug(f"Missing fitness components: {missing_components}")
            effective_weights = self.weights.redistribute_if_missing(missing_components)
        
        # Calculate combined fitness
        combined_fitness = (
            components.test_pass_rate * effective_weights.test_pass_rate +
            components.test_improvement * effective_weights.test_improvement +
            components.code_coverage * effective_weights.code_coverage +
            components.syntax_valid * effective_weights.syntax_valid +
            components.complexity_penalty * effective_weights.complexity_penalty +
            components.quality_metrics * effective_weights.quality_metrics +
            components.visual_vlm_metrics * effective_weights.visual_vlm_metrics
        )
        
        # Ensure fitness is in [0, 1]
        combined_fitness = max(0.0, min(1.0, combined_fitness))
        
        return combined_fitness, components
    
    def _calculate_vlm_score(self, visual_vlm_results: Dict[str, Any]) -> float:
        """
        Calculate normalized VLM score from visual testing results.
        
        Args:
            visual_vlm_results: VLM visual testing results
        
        Returns:
            Normalized score 0.0-1.0
        """
        try:
            # Get overall score (0-10 scale)
            overall_score = visual_vlm_results.get('overall_scores', {}).get('average', 0.0)
            
            # Normalize to 0-1
            normalized = overall_score / 10.0
            
            # Ensure in valid range
            normalized = max(0.0, min(1.0, normalized))
            
            logger.info(f"VLM score: {overall_score:.1f}/10 (normalized: {normalized:.3f})")
            
            return normalized
        
        except Exception as e:
            logger.error(f"Failed to calculate VLM score: {e}")
            return 0.0
    
    def calculate_from_test_output(
        self,
        test_output: str,
        parent_test_results: Optional[Dict[str, Any]] = None
    ) -> Tuple[float, FitnessComponents]:
        """
        Calculate fitness from pytest output string.
        
        Args:
            test_output: Raw pytest output
            parent_test_results: Parent's test results
            
        Returns:
            Tuple of (combined_fitness, components)
        """
        # Parse pytest output
        test_results = self._parse_pytest_output(test_output)
        
        # Calculate fitness
        return self.calculate(
            test_results=test_results,
            parent_test_results=parent_test_results
        )
    
    def _parse_pytest_output(self, output: str) -> Dict[str, Any]:
        """Parse pytest output to extract test results."""
        passed = output.count(" PASSED")
        failed = output.count(" FAILED")
        errors = output.count(" ERROR")
        skipped = output.count(" SKIPPED")
        
        total = passed + failed + errors
        
        return {
            'passed': passed,
            'failed': failed,
            'errors': errors,
            'skipped': skipped,
            'total': total,
            'status': 'completed' if total > 0 else 'no_tests'
        }


def calculate_fitness(
    test_results: Dict[str, Any],
    parent_test_results: Optional[Dict[str, Any]] = None,
    code_metrics: Optional[Dict[str, Any]] = None,
    coverage_data: Optional[Dict[str, Any]] = None,
    quality_metrics_results: Optional[Dict[str, Any]] = None,
    visual_vlm_results: Optional[Dict[str, Any]] = None,
    weights: Optional[FitnessWeights] = None,
    visual_fail_as_zero: bool = True,
) -> Tuple[float, Dict[str, Any]]:
    """
    Convenience function to calculate fitness.
    
    Args:
        test_results: Current test results
        parent_test_results: Parent's test results
        code_metrics: Code quality metrics
        coverage_data: Coverage data
        quality_metrics_results: Quality metrics results
        visual_vlm_results: VLM visual testing results
        weights: Custom weights
        
    Returns:
        Tuple of (fitness_score, components_dict)
    """
    calculator = FitnessCalculator(
        weights=weights,
        visual_fail_as_zero=visual_fail_as_zero,
    )
    fitness, components = calculator.calculate(
        test_results=test_results,
        parent_test_results=parent_test_results,
        code_metrics=code_metrics,
        coverage_data=coverage_data,
        quality_metrics_results=quality_metrics_results,
        visual_vlm_results=visual_vlm_results
    )
    return fitness, components.to_dict()
