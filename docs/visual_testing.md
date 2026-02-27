# Visual Testing with VLM

## Overview

The Visual Testing module provides **automated UI/UX quality assessment** using Vision Language Models (VLM). It evaluates web applications without human intervention, testing design quality, interactive elements, and responsive behavior.

## Key Features

- **🎨 Design Quality Evaluation**: VLM analyzes screenshots and rates design on 8 criteria
- **🖱️ Interactive Element Testing**: Automatically tests buttons, links, and forms
- **📱 Responsive Design Checks**: Tests across desktop, tablet, and mobile viewports
- **♿ Accessibility Detection**: Identifies contrast, size, and WCAG compliance issues
- **🐳 Docker Support**: Runs in headless environment without physical display

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Visual Tester                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Browser    │  │     VLM      │  │   Button     │      │
│  │   Manager    │──│  Evaluator   │──│   Tester     │      │
│  │ (Playwright) │  │ (GPT-4o/etc) │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│                            │                                 │
│                   ┌────────▼────────┐                        │
│                   │   Responsive    │                        │
│                   │    Checker      │                        │
│                   └─────────────────┘                        │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
pip install playwright pillow openai
playwright install chromium
```

### 2. Basic Usage

```python
import asyncio
from shinka.visual_testing import VisualTester

async def test_my_app():
    tester = VisualTester(
        app_url="http://localhost:3000",
        routes=["/", "/login", "/dashboard"],
        vlm_provider="openai"  # or "anthropic", "google"
    )
    
    results = await tester.run_full_audit()
    
    print(f"Overall Score: {results['overall_scores']['average']:.1f}/10")

asyncio.run(test_my_app())
```

### 3. With Docker Compose

```bash
# Set environment
export OPENAI_API_KEY='your-key'
export PROJECT_DIR='./my_project'
export ROUTES='/, /login, /dashboard'

# Run
docker-compose -f docker/docker-compose.visual-test.yml up
```

## Design Evaluation Criteria

The VLM evaluates design on 8 criteria (1-10 scale):

1. **Visual Hierarchy** - Clear structure and organization
2. **Color Harmony** - Consistent color scheme
3. **Typography** - Text readability and style
4. **Whitespace Usage** - Effective use of spacing
5. **Consistency** - UI element uniformity
6. **Accessibility** - Contrast, sizes, WCAG compliance
7. **Modernity** - Contemporary design trends
8. **Usability** - Intuitive navigation

## VLM Providers

### OpenAI (GPT-4o)
- **Best for**: Balanced quality and speed
- **Cost**: ~$0.01-0.02 per screenshot
- **Speed**: 2-3 seconds per evaluation
- **Model**: `gpt-4o` (default)

```python
tester = VisualTester(
    app_url="...",
    routes=[...],
    vlm_provider="openai",
    vlm_model="gpt-4o"  # or "gpt-4-turbo"
)
```

### Anthropic (Claude)
- **Best for**: Highest quality analysis
- **Cost**: ~$0.02-0.03 per screenshot
- **Speed**: 3-4 seconds per evaluation
- **Model**: `claude-sonnet-4-20250514` (default)

```python
tester = VisualTester(
    app_url="...",
    routes=[...],
    vlm_provider="anthropic",
    vlm_model="claude-sonnet-4-20250514"
)
```

### Google (Gemini)
- **Best for**: Fastest and cheapest
- **Cost**: ~$0.005-0.01 per screenshot
- **Speed**: 1-2 seconds per evaluation
- **Model**: `gemini-2.0-flash-exp` (default)

```python
tester = VisualTester(
    app_url="...",
    routes=[...],
    vlm_provider="google",
    vlm_model="gemini-2.0-flash-exp"
)
```

## Integration with Fitness

### As a Metric

```python
from shinka.metrics.visual_vlm import VLMVisualQualityMetric

metric = VLMVisualQualityMetric(
    app_port=3000,
    routes=["/", "/dashboard"],
    vlm_provider="openai"
)

result = metric.evaluate({
    "project_dir": "./my_project",
    "artifacts_dir": "./artifacts"
})

print(f"Score: {result.value:.2f}")
print(f"Passed: {result.passed}")
```

### In FitnessCalculator

```python
from shinka.core.fitness import FitnessWeights

weights = FitnessWeights(
    test_pass_rate=0.25,
    quality_metrics=0.15,
    visual_vlm_metrics=0.20,  # NEW!
    code_coverage=0.10,
    syntax_valid=0.10,
    complexity_penalty=0.10,
    test_improvement=0.10
)
```

## Button Testing

Automatically tests interactive elements:

```python
from shinka.visual_testing import BrowserManager, ButtonTester, VLMEvaluator

async def test_buttons():
    async with BrowserManager() as browser:
        page = await browser.new_page()
        await page.goto("http://localhost:3000")
        
        vlm = VLMEvaluator(provider="openai")
        tester = ButtonTester(page, vlm)
        
        # Discover all interactive elements
        elements = await tester.discover_interactive_elements()
        print(f"Found {len(elements)} interactive elements")
        
        # Test all buttons
        results = await tester.test_all_buttons(max_buttons=10)
        
        successful = sum(1 for r in results if r['clicked'])
        print(f"Successfully clicked: {successful}/{len(results)}")
```

## Responsive Testing

Tests across multiple viewports:

```python
from shinka.visual_testing import ResponsiveChecker

async def test_responsive():
    async with BrowserManager() as browser:
        page = await browser.new_page()
        await page.goto("http://localhost:3000")
        
        vlm = VLMEvaluator(provider="openai")
        checker = ResponsiveChecker(page, vlm)
        
        # Test all viewports
        results = await checker.check_all_viewports(
            page_name="/",
            viewports=["desktop", "tablet", "mobile"]
        )
        
        # Calculate score
        score, details = checker.calculate_responsive_score(results)
        print(f"Responsive Score: {score:.1f}/10")
```

## Output Structure

### VLM Report

```json
{
  "pages": [
    {
      "route": "/",
      "status": "success",
      "desktop": {
        "overall_score": 7.5,
        "scores": {
          "visual_hierarchy": 8,
          "color_harmony": 7,
          "typography": 8,
          "whitespace_usage": 7,
          "consistency": 8,
          "accessibility": 7,
          "modernity": 7,
          "usability": 8
        },
        "recommendations": [
          "Increase contrast for better accessibility",
          "Add more whitespace around buttons"
        ],
        "issues": [
          "Some text is too small on mobile"
        ]
      },
      "buttons": [...],
      "responsive": [...]
    }
  ],
  "overall_scores": {
    "average": 7.5,
    "desktop_avg": 7.8,
    "responsive_avg": 7.2,
    "button_success_rate": 0.85
  },
  "summary": {
    "overall_score": 7.5,
    "grade": "B",
    "pages_tested": 3,
    "total_issues": 5,
    "top_issues": [...]
  }
}
```

### Artifacts

```
artifacts/visual_testing/
├── vlm_report.json
└── screenshots/
    ├── home/
    │   ├── desktop.png
    │   ├── mobile.png
    │   └── tablet.png
    ├── login/
    │   ├── desktop.png
    │   ├── mobile.png
    │   └── tablet.png
    └── dashboard/
        ├── desktop.png
        ├── mobile.png
        └── tablet.png
```

## Configuration Options

### VisualTester

```python
tester = VisualTester(
    app_url="http://localhost:3000",
    routes=["/", "/login"],
    vlm_provider="openai",
    vlm_model="gpt-4o",
    artifacts_dir=Path("./artifacts"),
    test_buttons=True,
    test_responsive=True,
    max_buttons_per_page=10
)
```

### Docker Compose Environment Variables

```bash
# Required
OPENAI_API_KEY=your-key
PROJECT_DIR=./my_project

# Optional
ROUTES=/,/login,/dashboard  # default: /
VLM_PROVIDER=openai          # default: openai
VLM_MODEL=gpt-4o             # default: gpt-4o
TEST_BUTTONS=true            # default: true
TEST_RESPONSIVE=true         # default: true
MAX_BUTTONS_PER_PAGE=10      # default: 10
ARTIFACTS_DIR=./artifacts    # default: ./artifacts
```

## Best Practices

### 1. Route Selection

Test the most important pages:
```python
routes = [
    "/",              # Home page
    "/login",         # Authentication
    "/dashboard",     # Main interface
    "/settings",      # Configuration
]
```

### 2. Cost Optimization

Use hybrid strategy:
```python
# Test only top-N candidates
if program.fitness_rank <= 5:
    run_visual_testing(program)
```

### 3. Error Handling

```python
try:
    results = await tester.run_full_audit()
except Exception as e:
    logger.warning(f"Visual testing failed: {e}")
    # Continue with other metrics
```

### 4. Caching

Cache VLM evaluations to avoid redundant API calls:
```python
# Check if already evaluated
vlm_report_path = artifacts_dir / "vlm_report.json"
if vlm_report_path.exists():
    results = json.loads(vlm_report_path.read_text())
else:
    results = await tester.run_full_audit()
```

## Troubleshooting

### Application Won't Start

```python
# Add healthcheck
import requests
import time

def wait_for_app(url, timeout=30):
    start = time.time()
    while time.time() - start < timeout:
        try:
            response = requests.get(url)
            if response.status_code == 200:
                return True
        except:
            pass
        time.sleep(1)
    return False

if not wait_for_app("http://localhost:3000"):
    raise RuntimeError("Application failed to start")
```

### Playwright Issues

```bash
# Reinstall browsers
playwright install --force chromium

# Check system dependencies
playwright install-deps chromium
```

### VLM API Errors

```python
# Add retry logic
import backoff

@backoff.on_exception(
    backoff.expo,
    Exception,
    max_tries=3
)
def evaluate_with_retry(screenshot, page_name):
    return vlm_evaluator.evaluate_design(screenshot, page_name)
```

## Examples

See `examples/visual_testing_demo.py` for complete examples.

## Limitations

1. **Requires Running Application**: App must be accessible via HTTP
2. **VLM API Costs**: Each screenshot costs $0.005-0.03 depending on provider
3. **Execution Time**: 30-60 seconds per generation (with 3 routes)
4. **Web Applications Only**: Does not support native desktop apps

## Future Enhancements

- [ ] Support for authenticated routes (login flow)
- [ ] A/B testing comparison
- [ ] Historical trend analysis
- [ ] Custom evaluation criteria
- [ ] Multi-language support
- [ ] Performance metrics (LCP, FID, CLS)

## References

- [Playwright Documentation](https://playwright.dev/)
- [OpenAI Vision API](https://platform.openai.com/docs/guides/vision)
- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
