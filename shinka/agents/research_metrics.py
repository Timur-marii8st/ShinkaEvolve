"""
Research Agent - Metrics Proposal Module.

Proposes quality metrics based on research findings.
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def propose_quality_metrics(
    project_idea: str,
    domain: Optional[str],
    target_language: str,
    competitors: List[Dict[str, Any]],
    best_practices: List[str],
    llm_client=None
) -> List[Dict[str, Any]]:
    """
    Propose quality metrics based on research.
    
    Sources:
    1. Competitor metrics (what successful projects measure)
    2. Domain-specific metrics (web, game, api, etc.)
    3. Best practices (industry standards)
    4. Custom metrics (unique to this project, with LLM)
    
    Args:
        project_idea: Project description
        domain: Project domain (web, game, cli, etc.)
        target_language: Programming language
        competitors: Competitor analysis results
        best_practices: Identified best practices
        llm_client: Optional LLM for custom metrics
    
    Returns:
        List of proposed metric specifications
    """
    proposed = []
    
    # 1. Extract metrics from competitors
    competitor_metrics = extract_competitor_metrics(competitors, project_idea)
    proposed.extend(competitor_metrics)
    logger.info(f"Extracted {len(competitor_metrics)} metrics from competitors")
    
    # 2. Identify domain-specific metrics
    domain_metrics = identify_domain_metrics(domain, project_idea)
    proposed.extend(domain_metrics)
    logger.info(f"Identified {len(domain_metrics)} domain-specific metrics")
    
    # 3. Extract metrics from best practices
    practice_metrics = extract_practice_metrics(best_practices, domain)
    proposed.extend(practice_metrics)
    logger.info(f"Extracted {len(practice_metrics)} metrics from best practices")
    
    # 4. Generate custom metrics with LLM (if available)
    if llm_client:
        try:
            custom_metrics = generate_custom_metrics_llm(
                project_idea, domain, competitors, best_practices, llm_client
            )
            proposed.extend(custom_metrics)
            logger.info(f"Generated {len(custom_metrics)} custom metrics with LLM")
        except Exception as e:
            logger.warning(f"Custom metric generation failed: {e}")
    
    # Remove duplicates
    unique_metrics = deduplicate_metrics(proposed)
    logger.info(f"Total unique metrics proposed: {len(unique_metrics)}")
    
    return unique_metrics


def extract_competitor_metrics(
    competitors: List[Dict[str, Any]],
    project_idea: str
) -> List[Dict[str, Any]]:
    """
    Extract metrics from competitor analysis.
    
    Looks for performance numbers, benchmarks, and quality claims
    in competitor descriptions.
    """
    metrics = []
    
    # Keywords that indicate metrics
    metric_keywords = {
        'latency': ('latency', 'response_time', 'performance'),
        'throughput': ('requests', 'qps', 'rps', 'throughput'),
        'users': ('users', 'concurrent', 'capacity'),
        'uptime': ('uptime', 'availability', 'reliability'),
        'speed': ('fast', 'quick', 'instant', 'real-time'),
    }
    
    for comp in competitors:
        desc = comp.get('description', '').lower()
        name = comp.get('name', 'Unknown')
        
        # Extract latency metrics
        if any(kw in desc for kw in ['ms', 'latency', 'response time']):
            metrics.append({
                'name': 'response_latency',
                'description': 'Response time for operations',
                'source': f'competitor_analysis ({name})',
                'rationale': f'Competitor {name} emphasizes low latency',
                'suggested_target': '< 200ms',
                'category': 'performance',
                'priority': 'high'
            })
        
        # Extract throughput metrics
        if any(kw in desc for kw in ['requests', 'throughput', 'qps']):
            metrics.append({
                'name': 'throughput',
                'description': 'Requests handled per second',
                'source': f'competitor_analysis ({name})',
                'rationale': f'Competitor {name} highlights throughput',
                'suggested_target': '> 1000 rps',
                'category': 'performance',
                'priority': 'medium'
            })
        
        # Extract user capacity metrics
        if any(kw in desc for kw in ['users', 'concurrent', 'scale']):
            metrics.append({
                'name': 'concurrent_users',
                'description': 'Maximum concurrent users supported',
                'source': f'competitor_analysis ({name})',
                'rationale': f'Competitor {name} supports many users',
                'suggested_target': '> 100',
                'category': 'performance',
                'priority': 'high'
            })
    
    return metrics


def identify_domain_metrics(
    domain: Optional[str],
    project_idea: str
) -> List[Dict[str, Any]]:
    """
    Identify domain-specific metrics.
    
    Different domains have different quality priorities.
    """
    metrics = []
    
    if not domain:
        # Try to infer domain from project idea
        idea_lower = project_idea.lower()
        if any(kw in idea_lower for kw in ['web', 'website', 'ui', 'interface']):
            domain = 'web'
        elif any(kw in idea_lower for kw in ['game', 'gameplay', 'player']):
            domain = 'game'
        elif any(kw in idea_lower for kw in ['api', 'backend', 'server']):
            domain = 'api'
        elif any(kw in idea_lower for kw in ['cli', 'command', 'terminal']):
            domain = 'cli'
    
    # Web/UI domain
    if domain in ['web', 'web_ui', 'ui']:
        metrics.extend([
            {
                'name': 'visual_entropy',
                'description': 'Visual complexity (Shannon entropy)',
                'source': 'domain_best_practice (web)',
                'rationale': 'Optimal visual complexity improves UX',
                'suggested_target': '0.60 - 0.80',
                'category': 'visual',
                'priority': 'high'
            },
            {
                'name': 'page_load_time',
                'description': 'Time to interactive',
                'source': 'domain_best_practice (web)',
                'rationale': 'Fast loading is critical for web apps',
                'suggested_target': '< 3s',
                'category': 'performance',
                'priority': 'high'
            },
            {
                'name': 'accessibility_score',
                'description': 'WCAG compliance score',
                'source': 'domain_best_practice (web)',
                'rationale': 'Accessibility is essential for inclusive design',
                'suggested_target': '> 90%',
                'category': 'usability',
                'priority': 'medium'
            }
        ])
    
    # Game domain
    elif domain in ['game', 'gaming']:
        metrics.extend([
            {
                'name': 'frame_rate',
                'description': 'Frames per second',
                'source': 'domain_best_practice (game)',
                'rationale': 'Smooth gameplay requires consistent FPS',
                'suggested_target': '>= 60 fps',
                'category': 'performance',
                'priority': 'high'
            },
            {
                'name': 'input_latency',
                'description': 'Input to action latency',
                'source': 'domain_best_practice (game)',
                'rationale': 'Responsive controls are critical',
                'suggested_target': '< 50ms',
                'category': 'usability',
                'priority': 'high'
            },
            {
                'name': 'pacing_variance',
                'description': 'Emotional pacing (RMSSD)',
                'source': 'domain_best_practice (game)',
                'rationale': 'Good pacing keeps players engaged',
                'suggested_target': '0.3 - 0.7',
                'category': 'engagement',
                'priority': 'medium'
            }
        ])
    
    # API domain
    elif domain in ['api', 'backend']:
        metrics.extend([
            {
                'name': 'api_response_time',
                'description': 'API endpoint response time',
                'source': 'domain_best_practice (api)',
                'rationale': 'Fast APIs improve user experience',
                'suggested_target': '< 200ms',
                'category': 'performance',
                'priority': 'high'
            },
            {
                'name': 'error_rate',
                'description': 'Percentage of failed requests',
                'source': 'domain_best_practice (api)',
                'rationale': 'Reliability is critical for APIs',
                'suggested_target': '< 0.1%',
                'category': 'reliability',
                'priority': 'high'
            },
            {
                'name': 'api_uptime',
                'description': 'Service availability',
                'source': 'domain_best_practice (api)',
                'rationale': 'High availability expected for APIs',
                'suggested_target': '> 99.9%',
                'category': 'reliability',
                'priority': 'high'
            }
        ])
    
    return metrics


def extract_practice_metrics(
    best_practices: List[str],
    domain: Optional[str]
) -> List[Dict[str, Any]]:
    """
    Extract metrics from best practices.
    
    Best practices often mention quality standards.
    """
    metrics = []
    
    for practice in best_practices:
        practice_lower = practice.lower()
        
        # Test coverage
        if 'test' in practice_lower or 'coverage' in practice_lower:
            metrics.append({
                'name': 'test_coverage',
                'description': 'Code coverage by tests',
                'source': 'best_practice',
                'rationale': practice,
                'suggested_target': '> 80%',
                'category': 'quality',
                'priority': 'high'
            })
        
        # Performance
        if 'performance' in practice_lower or 'optimize' in practice_lower:
            metrics.append({
                'name': 'performance_score',
                'description': 'Overall performance rating',
                'source': 'best_practice',
                'rationale': practice,
                'suggested_target': '> 90',
                'category': 'performance',
                'priority': 'medium'
            })
        
        # Security
        if 'security' in practice_lower or 'secure' in practice_lower:
            metrics.append({
                'name': 'security_score',
                'description': 'Security audit score',
                'source': 'best_practice',
                'rationale': practice,
                'suggested_target': '> 95%',
                'category': 'security',
                'priority': 'high'
            })
    
    return metrics


def generate_custom_metrics_llm(
    project_idea: str,
    domain: Optional[str],
    competitors: List[Dict],
    best_practices: List[str],
    llm_client
) -> List[Dict[str, Any]]:
    """
    Generate custom metrics using LLM.
    
    LLM analyzes project requirements and proposes unique metrics.
    """
    # Build context
    competitor_summary = "\n".join([
        f"- {c.get('name', 'Unknown')}: {c.get('description', '')[:100]}"
        for c in competitors[:3]
    ])
    
    practices_summary = "\n".join([f"- {p}" for p in best_practices[:5]])
    
    prompt = f"""You are a product quality expert analyzing a new project.

PROJECT: {project_idea}
DOMAIN: {domain or 'general'}

COMPETITORS:
{competitor_summary}

BEST PRACTICES:
{practices_summary}

TASK: Propose 2-3 UNIQUE quality metrics for this project that are:
1. Specific to this project's goals
2. NOT generic (avoid "performance", "quality", etc.)
3. Measurable and quantifiable
4. Derived from competitors or best practices

For each metric, provide:
- name: snake_case identifier
- description: What it measures
- source: Where this metric comes from (competitor name or practice)
- rationale: Why it matters for THIS project
- suggested_target: Realistic target value
- category: [performance, usability, visual, engagement, reliability, security]
- priority: [high, medium, low]

RESPOND WITH VALID JSON ARRAY:
[
  {{
    "name": "metric_name",
    "description": "What it measures",
    "source": "competitor_name or best_practice",
    "rationale": "Why it matters",
    "suggested_target": "< 100ms or > 95%",
    "category": "performance",
    "priority": "high"
  }}
]

JSON ARRAY:"""
    
    try:
        response = llm_client.query(prompt, max_tokens=1000, temperature=0.7)
        
        # Parse JSON
        import json
        json_start = response.find('[')
        json_end = response.rfind(']') + 1
        
        if json_start == -1 or json_end == 0:
            logger.warning("No JSON found in LLM response")
            return []
        
        json_str = response[json_start:json_end]
        metrics = json.loads(json_str)
        
        return metrics
    
    except Exception as e:
        logger.error(f"LLM metric generation failed: {e}")
        return []


def deduplicate_metrics(metrics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Remove duplicate metrics by name."""
    seen = set()
    unique = []
    
    for metric in metrics:
        name = metric.get('name', '')
        if name and name not in seen:
            seen.add(name)
            unique.append(metric)
    
    return unique


def add_metrics_to_prd(prd: str, metrics: List[Dict[str, Any]]) -> str:
    """
    Add metrics section to PRD.
    
    Args:
        prd: Original PRD text
        metrics: Proposed metrics
    
    Returns:
        PRD with metrics section added
    """
    if not metrics:
        return prd
    
    # Build metrics section
    metrics_section = [
        "",
        "## Quality Metrics",
        "",
        "The following metrics will be used to measure project success:",
        ""
    ]
    
    # Group by category
    by_category = {}
    for metric in metrics:
        category = metric.get('category', 'other')
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(metric)
    
    # Add each category
    for category, cat_metrics in sorted(by_category.items()):
        metrics_section.append(f"### {category.title()} Metrics")
        metrics_section.append("")
        
        for metric in cat_metrics:
            name = metric.get('name', 'unknown')
            desc = metric.get('description', '')
            target = metric.get('suggested_target', '')
            source = metric.get('source', '')
            rationale = metric.get('rationale', '')
            priority = metric.get('priority', 'medium')
            
            metrics_section.append(f"#### {name.replace('_', ' ').title()}")
            metrics_section.append(f"- **Description:** {desc}")
            metrics_section.append(f"- **Target:** {target}")
            metrics_section.append(f"- **Priority:** {priority}")
            metrics_section.append(f"- **Source:** {source}")
            metrics_section.append(f"- **Rationale:** {rationale}")
            metrics_section.append("")
    
    # Insert before "Success Criteria" or at end
    if "## Success Criteria" in prd or "## 4. Success Criteria" in prd:
        # Insert before success criteria
        parts = prd.split("## Success Criteria" if "## Success Criteria" in prd else "## 4. Success Criteria")
        return parts[0] + "\n".join(metrics_section) + "\n\n## Success Criteria" + parts[1]
    else:
        # Append at end
        return prd + "\n" + "\n".join(metrics_section)
