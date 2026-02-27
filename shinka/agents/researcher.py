"""
Researcher Agent for Evo-Software-Factory.

This agent performs deep research before implementation:
- Searches for similar projects and competitors
- Analyzes technology stacks
- Generates Product Requirements Document (PRD)
- Identifies best practices and patterns
- Proposes quality metrics based on research
"""

import logging
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

# Import metrics proposal module
from shinka.agents.research_metrics import (
    propose_quality_metrics,
    add_metrics_to_prd
)

logger = logging.getLogger(__name__)


@dataclass
class ResearchResult:
    """Result from research agent execution."""
    
    success: bool
    prd: Optional[str] = None  # Product Requirements Document
    competitors: List[Dict[str, Any]] = None
    tech_stack: Dict[str, Any] = None
    best_practices: List[str] = None
    proposed_metrics: List[Dict[str, Any]] = None  # NEW: Proposed quality metrics
    error_message: Optional[str] = None
    research_log: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.competitors is None:
            self.competitors = []
        if self.tech_stack is None:
            self.tech_stack = {}
        if self.best_practices is None:
            self.best_practices = []
        if self.proposed_metrics is None:
            self.proposed_metrics = []
        if self.metadata is None:
            self.metadata = {}


class ResearchAgent:
    """
    Research agent that performs deep analysis before implementation.
    
    This agent can:
    - Search for similar projects and competitors
    - Analyze technology stacks and patterns
    - Generate comprehensive PRD
    - Identify best practices
    """

    def __init__(
        self,
        llm_client=None,
        search_tool=None,
        verbose: bool = True
    ):
        """
        Initialize the research agent.
        
        Args:
            llm_client: Optional LLM client for enhanced research
            search_tool: Optional search tool (DuckDuckGo, Tavily, etc.)
                        If None, will auto-create on first use
            verbose: Enable verbose logging
        """
        self.llm_client = llm_client
        self.search_tool = search_tool
        self.verbose = verbose
        
        # Track if search tool has been initialized
        self._search_tool_initialized = (search_tool is not None)
        
        if self.verbose:
            logger.info("Research agent initialized")
            if self.llm_client:
                logger.info("LLM-powered mode enabled")
            else:
                logger.info("Template mode (no LLM)")
            
            if self.search_tool:
                logger.info(f"Search tool provided: {type(self.search_tool).__name__}")
            else:
                logger.info("Search tool will be auto-created on first use")

    def research_project(
        self,
        project_idea: str,
        target_language: str = "python",
        domain: Optional[str] = None,
        constraints: Optional[List[str]] = None
    ) -> ResearchResult:
        """
        Perform comprehensive research for a project idea.
        
        Args:
            project_idea: High-level description of the project
            target_language: Programming language to use
            domain: Optional domain/category (e.g., "web", "ml", "cli")
            constraints: Optional list of constraints or requirements
            
        Returns:
            ResearchResult with PRD and analysis
        """
        if self.verbose:
            logger.info(f"Starting research for: {project_idea[:100]}...")
        
        research_log = []
        
        try:
            # Step 1: Search for competitors and similar projects
            competitors = self._search_competitors(project_idea, target_language)
            research_log.append(f"Found {len(competitors)} competitors")
            
            # Step 2: Analyze technology stacks
            tech_stack = self._analyze_tech_stack(
                project_idea, 
                target_language, 
                competitors
            )
            research_log.append(f"Analyzed tech stack: {list(tech_stack.keys())}")
            
            # Step 3: Identify best practices
            best_practices = self._identify_best_practices(
                project_idea,
                target_language,
                domain,
                competitors
            )
            research_log.append(f"Identified {len(best_practices)} best practices")
            
            # Step 4: Generate PRD
            prd = self._generate_prd(
                project_idea=project_idea,
                target_language=target_language,
                domain=domain,
                constraints=constraints,
                competitors=competitors,
                tech_stack=tech_stack,
                best_practices=best_practices
            )
            research_log.append("Generated PRD")
            
            # Step 5: Propose quality metrics (NEW!)
            proposed_metrics = self._propose_quality_metrics(
                project_idea=project_idea,
                domain=domain,
                target_language=target_language,
                competitors=competitors,
                best_practices=best_practices
            )
            research_log.append(f"Proposed {len(proposed_metrics)} quality metrics")
            
            # Step 6: Add metrics section to PRD
            if proposed_metrics:
                prd = self._add_metrics_to_prd(prd, proposed_metrics)
                research_log.append("Added metrics section to PRD")
            
            if self.verbose:
                logger.info("Research completed successfully")
            
            return ResearchResult(
                success=True,
                prd=prd,
                competitors=competitors,
                tech_stack=tech_stack,
                best_practices=best_practices,
                proposed_metrics=proposed_metrics,  # NEW!
                research_log="\n".join(research_log),
                metadata={
                    "project_idea": project_idea[:200],
                    "target_language": target_language,
                    "domain": domain
                }
            )
            
        except Exception as e:
            logger.error(f"Research failed: {e}")
            return ResearchResult(
                success=False,
                error_message=str(e),
                research_log="\n".join(research_log)
            )

    def _search_competitors(
        self,
        project_idea: str,
        target_language: str
    ) -> List[Dict[str, Any]]:
        """
        Search for competitor projects and similar implementations.
        
        Uses real search API (DuckDuckGo, Tavily) to find actual projects.
        Falls back to mock data only if search is unavailable.
        
        Args:
            project_idea: Project description
            target_language: Programming language
            
        Returns:
            List of competitor information
        """
        # Initialize search tool if needed
        if not self._search_tool_initialized:
            from shinka.tools.search import create_search_tool
            self.search_tool = create_search_tool(verbose=self.verbose)
            self._search_tool_initialized = True
        
        # Try real search
        if self.search_tool:
            try:
                # Craft intelligent search query
                query = f"top {target_language} libraries for {project_idea} github alternatives"
                
                if self.verbose:
                    logger.info(f"Searching for competitors: {query}")
                
                search_results = self.search_tool.search(query, max_results=5)
                
                if search_results:
                    competitors = []
                    for result in search_results:
                        competitors.append({
                            "name": result.title or "Unknown Project",
                            "url": result.url or "",
                            "description": result.snippet[:200] if result.snippet else "",
                            "relevance": "high" if result.relevance_score > 0.7 else "medium",
                            "source": result.metadata.get("source", "unknown")
                        })
                    
                    if self.verbose:
                        logger.info(f"Found {len(competitors)} competitors via search")
                    
                    return competitors
                else:
                    logger.warning("Search returned no results")
                    
            except Exception as e:
                logger.warning(f"Search failed: {e}, falling back to mock data")
        
        # Fallback to mock data (only for testing/development)
        logger.warning("Using mock competitor data - install duckduckgo-search for real results")
        return [
            {
                "name": f"Similar {target_language.title()} Project",
                "url": "https://github.com/example/project",
                "description": f"A {target_language} implementation of similar functionality",
                "relevance": "high",
                "source": "mock"
            },
            {
                "name": "Alternative Implementation",
                "url": "https://github.com/example/alternative",
                "description": "Different approach to the same problem",
                "relevance": "medium",
                "source": "mock"
            }
        ]

    def _analyze_tech_stack(
        self,
        project_idea: str,
        target_language: str,
        competitors: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze and recommend technology stack.
        
        Args:
            project_idea: Project description
            target_language: Programming language
            competitors: List of competitor projects
            
        Returns:
            Recommended tech stack
        """
        # Base tech stack by language
        tech_stacks = {
            "python": {
                "language": "Python 3.11+",
                "testing": ["pytest", "unittest"],
                "linting": ["ruff", "black", "mypy"],
                "dependencies": ["requirements.txt", "pyproject.toml"],
                "packaging": ["setuptools", "poetry"]
            },
            "javascript": {
                "language": "JavaScript/TypeScript",
                "testing": ["jest", "vitest"],
                "linting": ["eslint", "prettier"],
                "dependencies": ["package.json"],
                "packaging": ["npm", "yarn", "pnpm"]
            },
            "rust": {
                "language": "Rust",
                "testing": ["cargo test"],
                "linting": ["clippy", "rustfmt"],
                "dependencies": ["Cargo.toml"],
                "packaging": ["cargo"]
            },
            "cpp": {
                "language": "C++17/20",
                "testing": ["gtest", "catch2"],
                "linting": ["clang-tidy", "clang-format"],
                "dependencies": ["CMakeLists.txt", "conan"],
                "packaging": ["cmake"]
            }
        }
        
        base_stack = tech_stacks.get(target_language.lower(), {
            "language": target_language,
            "testing": ["standard testing framework"],
            "linting": ["standard linter"],
            "dependencies": ["dependency file"],
            "packaging": ["standard package manager"]
        })
        
        # Add project-specific recommendations
        if "web" in project_idea.lower() or "api" in project_idea.lower():
            if target_language.lower() == "python":
                base_stack["frameworks"] = ["fastapi", "flask"]
            elif target_language.lower() == "javascript":
                base_stack["frameworks"] = ["express", "nestjs"]
        
        if "data" in project_idea.lower() or "ml" in project_idea.lower():
            if target_language.lower() == "python":
                base_stack["libraries"] = ["numpy", "pandas", "scikit-learn"]
        
        return base_stack

    def _identify_best_practices(
        self,
        project_idea: str,
        target_language: str,
        domain: Optional[str],
        competitors: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Identify best practices for the project.
        
        Args:
            project_idea: Project description
            target_language: Programming language
            domain: Project domain
            competitors: Competitor projects
            
        Returns:
            List of best practices
        """
        practices = [
            "Use version control (git) from the start",
            "Write comprehensive tests (aim for >80% coverage)",
            "Follow language-specific style guides",
            "Document code with clear docstrings/comments",
            "Use type hints/annotations where applicable",
            "Implement error handling and logging",
            "Keep functions small and focused (single responsibility)",
            "Use meaningful variable and function names",
            "Avoid premature optimization",
            "Write README with clear usage examples"
        ]
        
        # Add language-specific practices
        if target_language.lower() == "python":
            practices.extend([
                "Follow PEP 8 style guide",
                "Use virtual environments",
                "Type hints with mypy checking",
                "Use dataclasses for data structures"
            ])
        elif target_language.lower() == "javascript":
            practices.extend([
                "Use TypeScript for type safety",
                "Follow ESLint rules",
                "Use async/await for asynchronous code",
                "Implement proper error boundaries"
            ])
        
        # Add domain-specific practices
        if domain == "web":
            practices.extend([
                "Implement proper authentication/authorization",
                "Use HTTPS in production",
                "Validate all user inputs",
                "Implement rate limiting"
            ])
        elif domain == "ml":
            practices.extend([
                "Version your datasets and models",
                "Use reproducible random seeds",
                "Document model architecture and hyperparameters",
                "Implement model validation and testing"
            ])
        
        return practices

    def _generate_prd(
        self,
        project_idea: str,
        target_language: str,
        domain: Optional[str],
        constraints: Optional[List[str]],
        competitors: List[Dict[str, Any]],
        tech_stack: Dict[str, Any],
        best_practices: List[str]
    ) -> str:
        """
        Generate Product Requirements Document.
        
        Args:
            project_idea: Project description
            target_language: Programming language
            domain: Project domain
            constraints: Project constraints
            competitors: Competitor analysis
            tech_stack: Recommended tech stack
            best_practices: Best practices to follow
            
        Returns:
            PRD as markdown string
        """
        if self.llm_client:
            # Use LLM to generate comprehensive PRD
            try:
                prd = self._generate_prd_with_llm(
                    project_idea, target_language, domain, constraints,
                    competitors, tech_stack, best_practices
                )
                return prd
            except Exception as e:
                logger.warning(f"LLM PRD generation failed: {e}, using template")
        
        # Template-based PRD generation
        prd_sections = []
        
        # Header
        prd_sections.append("# Product Requirements Document (PRD)")
        prd_sections.append("")
        prd_sections.append(f"**Generated:** {self._get_timestamp()}")
        prd_sections.append(f"**Language:** {target_language}")
        if domain:
            prd_sections.append(f"**Domain:** {domain}")
        prd_sections.append("")
        
        # Project Overview
        prd_sections.append("## 1. Project Overview")
        prd_sections.append("")
        prd_sections.append(project_idea)
        prd_sections.append("")
        
        # Objectives
        prd_sections.append("## 2. Objectives")
        prd_sections.append("")
        prd_sections.append("- Implement core functionality as described")
        prd_sections.append("- Ensure code quality and maintainability")
        prd_sections.append("- Achieve high test coverage (>80%)")
        prd_sections.append("- Follow best practices and coding standards")
        prd_sections.append("")
        
        # Constraints
        if constraints:
            prd_sections.append("## 3. Constraints")
            prd_sections.append("")
            for constraint in constraints:
                prd_sections.append(f"- {constraint}")
            prd_sections.append("")
        
        # Competitive Analysis
        if competitors:
            prd_sections.append("## 4. Competitive Analysis")
            prd_sections.append("")
            for comp in competitors:
                prd_sections.append(f"### {comp['name']}")
                prd_sections.append(f"- **URL:** {comp['url']}")
                prd_sections.append(f"- **Description:** {comp['description']}")
                prd_sections.append(f"- **Relevance:** {comp['relevance']}")
                prd_sections.append("")
        
        # Technology Stack
        prd_sections.append("## 5. Technology Stack")
        prd_sections.append("")
        for category, items in tech_stack.items():
            prd_sections.append(f"### {category.title()}")
            if isinstance(items, list):
                for item in items:
                    prd_sections.append(f"- {item}")
            else:
                prd_sections.append(f"- {items}")
            prd_sections.append("")
        
        # Requirements
        prd_sections.append("## 6. Functional Requirements")
        prd_sections.append("")
        prd_sections.append("### Core Features")
        prd_sections.append("- [ ] Implement main functionality")
        prd_sections.append("- [ ] Add error handling")
        prd_sections.append("- [ ] Implement logging")
        prd_sections.append("- [ ] Write comprehensive tests")
        prd_sections.append("")
        prd_sections.append("### Quality Requirements")
        prd_sections.append("- [ ] Code coverage > 80%")
        prd_sections.append("- [ ] All tests passing")
        prd_sections.append("- [ ] No linting errors")
        prd_sections.append("- [ ] Documentation complete")
        prd_sections.append("")
        
        # Best Practices
        prd_sections.append("## 7. Best Practices to Follow")
        prd_sections.append("")
        for practice in best_practices[:10]:  # Top 10
            prd_sections.append(f"- {practice}")
        prd_sections.append("")
        
        # Success Criteria
        prd_sections.append("## 8. Success Criteria")
        prd_sections.append("")
        prd_sections.append("The project will be considered successful when:")
        prd_sections.append("1. All functional requirements are implemented")
        prd_sections.append("2. Test coverage exceeds 80%")
        prd_sections.append("3. All tests pass consistently")
        prd_sections.append("4. Code follows style guidelines")
        prd_sections.append("5. Documentation is complete and clear")
        prd_sections.append("")
        
        # Implementation Plan
        prd_sections.append("## 9. Implementation Plan")
        prd_sections.append("")
        prd_sections.append("### Phase 1: Foundation")
        prd_sections.append("- Set up project structure")
        prd_sections.append("- Configure development environment")
        prd_sections.append("- Implement basic functionality")
        prd_sections.append("")
        prd_sections.append("### Phase 2: Core Features")
        prd_sections.append("- Implement main features")
        prd_sections.append("- Add error handling")
        prd_sections.append("- Write unit tests")
        prd_sections.append("")
        prd_sections.append("### Phase 3: Polish")
        prd_sections.append("- Improve code quality")
        prd_sections.append("- Add integration tests")
        prd_sections.append("- Complete documentation")
        prd_sections.append("")
        
        return "\n".join(prd_sections)

    def _generate_prd_with_llm(
        self,
        project_idea: str,
        target_language: str,
        domain: Optional[str],
        constraints: Optional[List[str]],
        competitors: List[Dict[str, Any]],
        tech_stack: Dict[str, Any],
        best_practices: List[str]
    ) -> str:
        """Generate PRD using LLM."""
        prompt = self._build_prd_prompt(
            project_idea, target_language, domain, constraints,
            competitors, tech_stack, best_practices
        )
        
        response = self.llm_client.query(
            msg=prompt,
            system_msg="You are an expert product manager and technical architect. "
                      "Generate comprehensive, actionable PRDs.",
            llm_kwargs={"temperature": 0.7, "max_tokens": 3000}
        )
        
        if response and response.content:
            return response.content
        
        raise ValueError("LLM failed to generate PRD")

    def _build_prd_prompt(
        self,
        project_idea: str,
        target_language: str,
        domain: Optional[str],
        constraints: Optional[List[str]],
        competitors: List[Dict[str, Any]],
        tech_stack: Dict[str, Any],
        best_practices: List[str]
    ) -> str:
        """Build prompt for LLM PRD generation."""
        prompt_parts = [
            "Generate a comprehensive Product Requirements Document (PRD) for the following project:",
            "",
            f"**Project Idea:** {project_idea}",
            f"**Target Language:** {target_language}",
        ]
        
        if domain:
            prompt_parts.append(f"**Domain:** {domain}")
        
        if constraints:
            prompt_parts.append("")
            prompt_parts.append("**Constraints:**")
            for constraint in constraints:
                prompt_parts.append(f"- {constraint}")
        
        if competitors:
            prompt_parts.append("")
            prompt_parts.append("**Competitive Analysis:**")
            for comp in competitors[:3]:
                prompt_parts.append(f"- {comp['name']}: {comp['description']}")
        
        prompt_parts.extend([
            "",
            "**Recommended Tech Stack:**",
            json.dumps(tech_stack, indent=2),
            "",
            "Please generate a PRD with the following sections:",
            "1. Project Overview",
            "2. Objectives",
            "3. Functional Requirements (detailed)",
            "4. Non-Functional Requirements",
            "5. Technology Stack",
            "6. Success Criteria",
            "7. Implementation Plan",
            "",
            "Make it actionable and specific. Include concrete acceptance criteria."
        ])
        
        return "\n".join(prompt_parts)

    def _get_timestamp(self) -> str:
        """Get current timestamp as string."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def save_prd(self, prd: str, output_path: str) -> None:
        """
        Save PRD to file.
        
        Args:
            prd: PRD content
            output_path: Path to save PRD
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(prd, encoding="utf-8")
        
        if self.verbose:
            logger.info(f"PRD saved to: {output_path}")

    
    def _propose_quality_metrics(
        self,
        project_idea: str,
        domain: Optional[str],
        target_language: str,
        competitors: List[Dict[str, Any]],
        best_practices: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Propose quality metrics based on research findings.
        
        Delegates to research_metrics module.
        """
        return propose_quality_metrics(
            project_idea=project_idea,
            domain=domain,
            target_language=target_language,
            competitors=competitors,
            best_practices=best_practices,
            llm_client=self.llm_client
        )
    
    def _add_metrics_to_prd(
        self,
        prd: str,
        metrics: List[Dict[str, Any]]
    ) -> str:
        """
        Add metrics section to PRD.
        
        Delegates to research_metrics module.
        """
        return add_metrics_to_prd(prd, metrics)
