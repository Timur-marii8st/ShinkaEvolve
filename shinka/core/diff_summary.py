"""
Git Diff Summarization for Novelty Assessment.

Generates concise summaries of code changes for embedding and novelty evaluation.
This reduces token usage by 90% compared to embedding entire codebases.
"""

import logging
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass

from shinka.llm import LLMClient

logger = logging.getLogger(__name__)


@dataclass
class DiffSummary:
    """Summary of git diff."""
    
    diff_hash: str  # Hash of original diff for caching
    summary: str  # Human-readable summary
    semantic_changes: str  # Semantic description of changes
    files_changed: int
    lines_added: int
    lines_deleted: int
    metadata: Dict[str, Any] = None
    
    def to_embedding_text(self) -> str:
        """
        Convert to text suitable for embedding.
        
        Returns compact representation focusing on semantic changes.
        """
        return f"{self.summary}\n\nSemantic changes: {self.semantic_changes}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'diff_hash': self.diff_hash,
            'summary': self.summary,
            'semantic_changes': self.semantic_changes,
            'files_changed': self.files_changed,
            'lines_added': self.lines_added,
            'lines_deleted': self.lines_deleted,
            'metadata': self.metadata or {}
        }


class DiffSummarizer:
    """
    Summarizes git diffs using LLM.
    
    Instead of embedding entire codebase (50k+ tokens), we:
    1. Get git diff (usually <5k tokens)
    2. Summarize diff to ~200 tokens using cheap LLM
    3. Embed the summary
    
    This reduces cost by 90% while maintaining semantic accuracy.
    """
    
    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        model_name: str = "deepseek/deepseek-v3",
        cache_dir: Optional[Path] = None,
        enable_cache: bool = True
    ):
        """
        Initialize diff summarizer.
        
        Args:
            llm_client: LLM client for summarization (creates default if None)
            model_name: Model to use for summarization (cheap model recommended)
            cache_dir: Directory for caching summaries
            enable_cache: Whether to cache summaries
        """
        self.llm_client = llm_client
        self.model_name = model_name
        self.cache_dir = cache_dir
        self.enable_cache = enable_cache
        
        if self.enable_cache and self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def summarize(
        self,
        diff: str,
        context: Optional[str] = None,
        max_summary_length: int = 200
    ) -> DiffSummary:
        """
        Summarize git diff.
        
        Args:
            diff: Git diff string
            context: Optional context (e.g., PRD, project description)
            max_summary_length: Maximum length of summary in tokens
            
        Returns:
            DiffSummary object
        """
        # Calculate diff hash for caching
        diff_hash = hashlib.sha256(diff.encode()).hexdigest()[:16]
        
        # Check cache
        if self.enable_cache and self.cache_dir:
            cached = self._load_from_cache(diff_hash)
            if cached:
                logger.debug(f"Loaded diff summary from cache: {diff_hash}")
                return cached
        
        # Parse diff statistics
        stats = self._parse_diff_stats(diff)
        
        # If diff is empty or very small, return simple summary
        if stats['lines_added'] + stats['lines_deleted'] < 5:
            summary = DiffSummary(
                diff_hash=diff_hash,
                summary="Minor changes",
                semantic_changes="Small modifications with minimal impact",
                **stats
            )
            self._save_to_cache(summary)
            return summary
        
        # Generate summary using LLM
        try:
            summary_text, semantic_changes = self._generate_summary_with_llm(
                diff, context, max_summary_length
            )
        except Exception as e:
            logger.warning(f"LLM summarization failed: {e}. Using fallback.")
            summary_text, semantic_changes = self._generate_fallback_summary(diff)
        
        summary = DiffSummary(
            diff_hash=diff_hash,
            summary=summary_text,
            semantic_changes=semantic_changes,
            **stats
        )
        
        # Save to cache
        if self.enable_cache:
            self._save_to_cache(summary)
        
        return summary
    
    def _generate_summary_with_llm(
        self,
        diff: str,
        context: Optional[str],
        max_length: int
    ) -> tuple[str, str]:
        """Generate summary using LLM."""
        # Create LLM client if not provided
        if not self.llm_client:
            self.llm_client = LLMClient(
                model_names=[self.model_name],
                temperatures=0.3,  # Low temperature for consistent summaries
                max_tokens=max_length * 2  # Allow some buffer
            )
        
        # Construct prompt
        system_msg = """You are a code review assistant. Summarize git diffs concisely.

Focus on:
1. What changed (files, functions, classes)
2. Why it changed (purpose, intent)
3. Semantic impact (behavior changes, new features, bug fixes)

Be concise but informative. Avoid repeating line-by-line changes."""
        
        user_msg = f"""Summarize this git diff:

```diff
{diff[:5000]}  # Limit diff size
```
"""
        
        if context:
            user_msg += f"\n\nContext: {context[:500]}"
        
        user_msg += f"""

Provide:
1. Brief summary (1-2 sentences)
2. Semantic changes (what actually changed in behavior/functionality)

Format:
SUMMARY: <summary>
SEMANTIC: <semantic changes>"""
        
        try:
            # Query LLM
            results = self.llm_client.batch_query(
                num_samples=1,
                msg=user_msg,
                system_msg=system_msg
            )
            
            if results and results[0].response:
                response = results[0].response
                
                # Parse response
                summary = ""
                semantic = ""
                
                for line in response.split('\n'):
                    if line.startswith('SUMMARY:'):
                        summary = line.replace('SUMMARY:', '').strip()
                    elif line.startswith('SEMANTIC:'):
                        semantic = line.replace('SEMANTIC:', '').strip()
                
                if not summary:
                    summary = response[:200]  # Fallback to first 200 chars
                if not semantic:
                    semantic = response[:200]
                
                return summary, semantic
            else:
                raise ValueError("Empty LLM response")
                
        except Exception as e:
            logger.error(f"LLM query failed: {e}")
            raise
    
    def _generate_fallback_summary(self, diff: str) -> tuple[str, str]:
        """Generate simple summary without LLM."""
        stats = self._parse_diff_stats(diff)
        
        # Extract changed files
        files = []
        for line in diff.split('\n'):
            if line.startswith('diff --git'):
                # Extract filename
                parts = line.split()
                if len(parts) >= 4:
                    filename = parts[2].replace('a/', '')
                    files.append(filename)
        
        files_str = ', '.join(files[:5])
        if len(files) > 5:
            files_str += f" and {len(files) - 5} more"
        
        summary = f"Modified {stats['files_changed']} files: {files_str}"
        semantic = f"Added {stats['lines_added']} lines, removed {stats['lines_deleted']} lines"
        
        return summary, semantic
    
    def _parse_diff_stats(self, diff: str) -> Dict[str, int]:
        """Parse diff to extract statistics."""
        files_changed = 0
        lines_added = 0
        lines_deleted = 0
        
        for line in diff.split('\n'):
            if line.startswith('diff --git'):
                files_changed += 1
            elif line.startswith('+') and not line.startswith('+++'):
                lines_added += 1
            elif line.startswith('-') and not line.startswith('---'):
                lines_deleted += 1
        
        return {
            'files_changed': files_changed,
            'lines_added': lines_added,
            'lines_deleted': lines_deleted
        }
    
    def _load_from_cache(self, diff_hash: str) -> Optional[DiffSummary]:
        """Load summary from cache."""
        if not self.cache_dir:
            return None
        
        cache_file = self.cache_dir / f"{diff_hash}.json"
        if not cache_file.exists():
            return None
        
        try:
            import json
            with open(cache_file) as f:
                data = json.load(f)
            return DiffSummary(**data)
        except Exception as e:
            logger.warning(f"Failed to load cache: {e}")
            return None
    
    def _save_to_cache(self, summary: DiffSummary):
        """Save summary to cache."""
        if not self.cache_dir:
            return
        
        cache_file = self.cache_dir / f"{summary.diff_hash}.json"
        
        try:
            import json
            with open(cache_file, 'w') as f:
                json.dump(summary.to_dict(), f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save cache: {e}")


def summarize_diff(
    diff: str,
    context: Optional[str] = None,
    model_name: str = "deepseek/deepseek-v3",
    cache_dir: Optional[Path] = None
) -> DiffSummary:
    """
    Convenience function to summarize diff.
    
    Args:
        diff: Git diff string
        context: Optional context
        model_name: Model for summarization
        cache_dir: Cache directory
        
    Returns:
        DiffSummary object
    """
    summarizer = DiffSummarizer(
        model_name=model_name,
        cache_dir=cache_dir
    )
    return summarizer.summarize(diff, context=context)
