"""
Tests for visual VLM component behavior in fitness calculation.
"""

from shinka.core.fitness import FitnessCalculator


def test_visual_vlm_missing_defaults_to_zero_and_still_counts():
    calculator = FitnessCalculator(visual_fail_as_zero=True)

    fitness, components = calculator.calculate(
        test_results={"passed": 5, "failed": 5, "total": 10},
        parent_test_results={"passed": 4, "failed": 6, "total": 10},
        code_metrics={"syntax_errors": 0, "complexity_score": 5.0},
        coverage_data={"line_coverage": 0.8, "branch_coverage": 0.6},
        quality_metrics_results={"passed": 2, "total": 4, "details": {}},
        visual_vlm_results=None,
    )

    assert 0.0 <= fitness <= 1.0
    assert components.visual_vlm_metrics == 0.0
    assert components.vlm_error == "missing_visual_vlm_results"


def test_visual_vlm_error_payload_is_recorded():
    calculator = FitnessCalculator(visual_fail_as_zero=True)

    fitness, components = calculator.calculate(
        test_results={"passed": 5, "failed": 5, "total": 10},
        parent_test_results={"passed": 5, "failed": 5, "total": 10},
        code_metrics={"syntax_errors": 0, "complexity_score": 5.0},
        coverage_data={"line_coverage": 0.8, "branch_coverage": 0.6},
        quality_metrics_results={"passed": 2, "total": 4, "details": {}},
        visual_vlm_results={
            "overall_scores": {"average": 0.0},
            "error": "visual_tester_failed",
        },
    )

    assert 0.0 <= fitness <= 1.0
    assert components.vlm_error == "visual_tester_failed"
