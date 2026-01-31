"""
Ensemble Judge for Novelty Assessment.

Supports multiple LLM judges with different voting strategies:
- Weighted average (default)
- Majority voting
- Unanimous voting
- Cascading (cheap models first, expensive if uncertain)
"""

import logging
import asyncio
from typing import Optional, List, Tuple, Dict, Any
from enum import Enum
from dataclasses import dataclass
import numpy as np

from shinka.database import Program
from shinka.llm import LLMClient
from shinka.prompts import NOVELTY_SYSTEM_MSG, NOVELTY_USER_MSG

logger = logging.getLogger(__name__)


class VotingStrategy(Enum):
    """Voting strategies for ensemble judges."""
    WEIGHTED_AVERAGE = "weighted_average"  # Weighted average of scores
    MAJORITY = "majority"  # Simple majority vote
    UNANIMOUS = "unanimous"  # All judges must agree
    CASCADING = "cascading"  # Cheap first, expensive if uncertain


@dataclass
class JudgeVote:
    """Represents a single judge's vote."""
    judge_name: str
    is_novel: bool
    score: float  # 0.0 to 1.0
    explanation: str
    cost: float
    error: Optional[str] = None


@dataclass
class EnsembleDecision:
    """Represents the ensemble's final decision."""
    is_novel: bool
    confidence: float  # 0.0 to 1.0
    votes: List[JudgeVote]
    total_cost: float
    explanation: str
    metadata: Dict[str, Any]


class EnsembleNoveltyJudge:
    """
    Ensemble-based novelty judge using multiple LLMs.
    
    Features:
    - Multiple voting strategies
    - Parallel async queries for speed
    - Weighted voting
    - Confidence scoring
    - Cost optimization
    """

    def __init__(
        self,
        judge_models: Optional[List[str]] = None,
        judge_weights: Optional[List[float]] = None,
        voting_strategy: VotingStrategy = VotingStrategy.WEIGHTED_AVERAGE,
        decision_threshold: float = 0.5,
        llm_kwargs: Optional[Dict[str, Any]] = None,
        language: str = "python",
        similarity_threshold: float = 1.0,
        max_novelty_attempts: int = 3,
        verbose: bool = False
    ):
        """
        Initialize ensemble novelty judge.
        
        Args:
            judge_models: List of LLM model names
            judge_weights: Optional weights for each judge (auto-normalized)
            voting_strategy: How to aggregate votes
            decision_threshold: Threshold for accepting novelty (0.0-1.0)
            llm_kwargs: Common LLM parameters
            language: Programming language
            similarity_threshold: Similarity threshold for novelty check
            max_novelty_attempts: Maximum novelty check attempts
            verbose: Enable verbose logging
        """
        self.language = language
        self.similarity_threshold = similarity_threshold
        self.max_novelty_attempts = max_novelty_attempts
        self.verbose = verbose
        self.voting_strategy = voting_strategy
        self.decision_threshold = decision_threshold
        
        self.judges = []
        self.weights = []
        
        # Initialize judges
        if judge_models:
            # Setup weights
            if judge_weights and len(judge_weights) == len(judge_models):
                self.weights = judge_weights
            else:
                if judge_weights:
                    logger.warning(
                        f"Weight count ({len(judge_weights)}) doesn't match "
                        f"model count ({len(judge_models)}). Using uniform weights."
                    )
                self.weights = [1.0] * len(judge_models)
            
            # Normalize weights to sum to 1.0
            total_weight = sum(self.weights)
            self.weights = [w / total_weight for w in self.weights]
            
            # Create judge clients
            llm_kwargs = llm_kwargs or {}
            for i, model_name in enumerate(judge_models):
                try:
                    client = LLMClient(
                        model_names=[model_name],
                        **llm_kwargs,
                        verbose=verbose
                    )
                    self.judges.append(client)
                    
                    if self.verbose:
                        logger.info(
                            f"Initialized judge {i+1}/{len(judge_models)}: "
                            f"{model_name} (weight: {self.weights[i]:.2f})"
                        )
                except Exception as e:
                    logger.error(f"Failed to initialize judge {model_name}: {e}")
        
        if not self.judges:
            logger.warning("No judges initialized - novelty checks will be skipped")
        
        if self.verbose:
            logger.info(
                f"Ensemble judge initialized with {len(self.judges)} judges, "
                f"strategy: {voting_strategy.value}"
            )
    
    def should_check_novelty(
        self,
        code_embedding: List[float],
        generation: int,
        parent_program: Optional[Program],
        database
    ) -> bool:
        """Check if novelty assessment should be performed."""
        if not code_embedding or generation == 0 or not parent_program:
            return False
        
        if (
            parent_program.island_idx is not None
            and hasattr(database, "island_manager")
            and database.island_manager is not None
            and hasattr(database.island_manager, "are_all_islands_initialized")
            and database.island_manager.are_all_islands_initialized()
        ):
            return True
        
        return False
    
    async def _query_judge_async(
        self,
        judge_client: LLMClient,
        judge_name: str,
        user_msg: str,
        system_msg: str
    ) -> JudgeVote:
        """Query a single judge asynchronously."""
        try:
            kwargs = judge_client.get_kwargs()
            
            # Query LLM
            response = judge_client.query(
                msg=user_msg,
                system_msg=system_msg,
                llm_kwargs=kwargs
            )
            
            if response and response.content:
                content = response.content.strip()
                
                # Parse response
                is_novel = (
                    content.upper().startswith("NOVEL") or
                    content.upper().startswith("**NOVEL**") or
                    "NOVEL" in content.upper().split()[0]
                )
                
                score = 1.0 if is_novel else 0.0
                cost = response.cost or 0.0
                
                return JudgeVote(
                    judge_name=judge_name,
                    is_novel=is_novel,
                    score=score,
                    explanation=content[:200],  # Truncate for brevity
                    cost=cost
                )
            else:
                logger.warning(f"Judge {judge_name} returned empty response")
                return JudgeVote(
                    judge_name=judge_name,
                    is_novel=False,
                    score=0.5,  # Neutral vote
                    explanation="Empty response",
                    cost=0.0,
                    error="Empty response"
                )
                
        except Exception as e:
            logger.error(f"Error querying judge {judge_name}: {e}")
            return JudgeVote(
                judge_name=judge_name,
                is_novel=False,
                score=0.5,  # Neutral vote
                explanation="",
                cost=0.0,
                error=str(e)
            )
    
    def _query_judge_sync(
        self,
        judge_client: LLMClient,
        judge_name: str,
        user_msg: str,
        system_msg: str
    ) -> JudgeVote:
        """Query a single judge synchronously (fallback)."""
        try:
            kwargs = judge_client.get_kwargs()
            
            response = judge_client.query(
                msg=user_msg,
                system_msg=system_msg,
                llm_kwargs=kwargs
            )
            
            if response and response.content:
                content = response.content.strip()
                is_novel = (
                    content.upper().startswith("NOVEL") or
                    content.upper().startswith("**NOVEL**")
                )
                score = 1.0 if is_novel else 0.0
                cost = response.cost or 0.0
                
                return JudgeVote(
                    judge_name=judge_name,
                    is_novel=is_novel,
                    score=score,
                    explanation=content[:200],
                    cost=cost
                )
            else:
                return JudgeVote(
                    judge_name=judge_name,
                    is_novel=False,
                    score=0.5,
                    explanation="Empty response",
                    cost=0.0,
                    error="Empty response"
                )
        except Exception as e:
            logger.error(f"Error querying judge {judge_name}: {e}")
            return JudgeVote(
                judge_name=judge_name,
                is_novel=False,
                score=0.5,
                explanation="",
                cost=0.0,
                error=str(e)
            )
    
    def check_llm_novelty(
        self,
        proposed_code: str,
        most_similar_program: Program,
        use_async: bool = False
    ) -> Tuple[bool, str, float]:
        """
        Query all judges and aggregate their votes.
        
        Args:
            proposed_code: Code to evaluate
            most_similar_program: Most similar existing program
            use_async: Use async queries for parallel execution
            
        Returns:
            Tuple of (is_novel, explanation, total_cost)
        """
        if not self.judges:
            logger.debug("No judges configured, skipping novelty check")
            return True, "No judges configured", 0.0
        
        # Prepare messages
        user_msg = NOVELTY_USER_MSG.format(
            language=self.language,
            existing_code=most_similar_program.code,
            proposed_code=proposed_code
        )
        
        # Query all judges
        if use_async:
            # Async parallel queries (faster!)
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            tasks = [
                self._query_judge_async(
                    judge,
                    judge.model_names[0],
                    user_msg,
                    NOVELTY_SYSTEM_MSG
                )
                for judge in self.judges
            ]
            votes = loop.run_until_complete(asyncio.gather(*tasks))
        else:
            # Sync sequential queries (fallback)
            votes = [
                self._query_judge_sync(
                    judge,
                    judge.model_names[0],
                    user_msg,
                    NOVELTY_SYSTEM_MSG
                )
                for judge in self.judges
            ]
        
        # Make ensemble decision
        decision = self._aggregate_votes(votes)
        
        if self.verbose:
            logger.info(
                f"Ensemble decision: {'NOVEL' if decision.is_novel else 'NOT_NOVEL'} "
                f"(confidence: {decision.confidence:.2f}, cost: ${decision.total_cost:.4f})"
            )
        
        return decision.is_novel, decision.explanation, decision.total_cost
    
    def _aggregate_votes(self, votes: List[JudgeVote]) -> EnsembleDecision:
        """Aggregate votes using the configured strategy."""
        if self.voting_strategy == VotingStrategy.WEIGHTED_AVERAGE:
            return self._weighted_average_decision(votes)
        elif self.voting_strategy == VotingStrategy.MAJORITY:
            return self._majority_decision(votes)
        elif self.voting_strategy == VotingStrategy.UNANIMOUS:
            return self._unanimous_decision(votes)
        elif self.voting_strategy == VotingStrategy.CASCADING:
            return self._cascading_decision(votes)
        else:
            logger.warning(f"Unknown strategy {self.voting_strategy}, using weighted average")
            return self._weighted_average_decision(votes)
    
    def _weighted_average_decision(self, votes: List[JudgeVote]) -> EnsembleDecision:
        """Weighted average voting strategy."""
        # Calculate weighted score
        weighted_score = sum(
            vote.score * weight
            for vote, weight in zip(votes, self.weights)
        )
        
        # Decision based on threshold
        is_novel = weighted_score > self.decision_threshold
        
        # Calculate confidence (distance from threshold)
        confidence = abs(weighted_score - self.decision_threshold) / 0.5
        confidence = min(confidence, 1.0)
        
        # Total cost
        total_cost = sum(vote.cost for vote in votes)
        
        # Build explanation
        decision_str = "NOVEL" if is_novel else "NOT_NOVEL"
        explanation_parts = [
            f"**Ensemble Decision: {decision_str}**",
            f"Weighted Score: {weighted_score:.3f} (threshold: {self.decision_threshold})",
            f"Confidence: {confidence:.2f}",
            "",
            "Judge Votes:"
        ]
        
        for vote, weight in zip(votes, self.weights):
            status = "✓ NOVEL" if vote.is_novel else "✗ NOT_NOVEL"
            explanation_parts.append(
                f"  [{vote.judge_name}] {status} (weight: {weight:.2f})"
            )
            if vote.error:
                explanation_parts.append(f"    Error: {vote.error}")
        
        explanation = "\n".join(explanation_parts)
        
        return EnsembleDecision(
            is_novel=is_novel,
            confidence=confidence,
            votes=votes,
            total_cost=total_cost,
            explanation=explanation,
            metadata={
                "weighted_score": weighted_score,
                "threshold": self.decision_threshold,
                "strategy": "weighted_average"
            }
        )
    
    def _majority_decision(self, votes: List[JudgeVote]) -> EnsembleDecision:
        """Simple majority voting strategy."""
        novel_count = sum(1 for vote in votes if vote.is_novel)
        total_count = len(votes)
        
        is_novel = novel_count > (total_count / 2)
        confidence = abs(novel_count - total_count / 2) / (total_count / 2)
        confidence = min(confidence, 1.0)
        
        total_cost = sum(vote.cost for vote in votes)
        
        decision_str = "NOVEL" if is_novel else "NOT_NOVEL"
        explanation = (
            f"**Ensemble Decision: {decision_str}**\n"
            f"Majority Vote: {novel_count}/{total_count} judges voted NOVEL\n"
            f"Confidence: {confidence:.2f}"
        )
        
        return EnsembleDecision(
            is_novel=is_novel,
            confidence=confidence,
            votes=votes,
            total_cost=total_cost,
            explanation=explanation,
            metadata={
                "novel_count": novel_count,
                "total_count": total_count,
                "strategy": "majority"
            }
        )
    
    def _unanimous_decision(self, votes: List[JudgeVote]) -> EnsembleDecision:
        """Unanimous voting strategy (all must agree)."""
        is_novel = all(vote.is_novel for vote in votes)
        confidence = 1.0 if is_novel else 0.0
        
        total_cost = sum(vote.cost for vote in votes)
        
        decision_str = "NOVEL" if is_novel else "NOT_NOVEL"
        explanation = (
            f"**Ensemble Decision: {decision_str}**\n"
            f"Unanimous: {'All judges agree' if is_novel else 'Not all judges agree'}\n"
            f"Confidence: {confidence:.2f}"
        )
        
        return EnsembleDecision(
            is_novel=is_novel,
            confidence=confidence,
            votes=votes,
            total_cost=total_cost,
            explanation=explanation,
            metadata={"strategy": "unanimous"}
        )
    
    def _cascading_decision(self, votes: List[JudgeVote]) -> EnsembleDecision:
        """
        Cascading strategy: use cheap models first, expensive if uncertain.
        
        Note: This requires votes to be ordered by cost (cheap to expensive).
        """
        # For now, fall back to weighted average
        # TODO: Implement true cascading with early stopping
        return self._weighted_average_decision(votes)
    
    def assess_novelty_with_rejection_sampling(
        self,
        exec_fname: str,
        code_embedding: List[float],
        parent_program: Program,
        database,
        use_async: bool = False
    ) -> Tuple[bool, dict]:
        """
        Perform novelty assessment with rejection sampling.
        
        Args:
            exec_fname: Path to executable file
            code_embedding: Code embedding vector
            parent_program: Parent program
            database: Database instance
            use_async: Use async queries
            
        Returns:
            Tuple of (should_accept, novelty_metadata)
        """
        novelty_metadata = {
            "novelty_checks_performed": 0,
            "novelty_total_cost": 0.0,
            "novelty_explanation": "",
            "max_similarity": 0.0,
            "similarity_scores": [],
            "ensemble_votes": []
        }
        
        for attempt in range(self.max_novelty_attempts):
            # Compute similarities
            similarity_scores = database.compute_similarity(
                code_embedding, parent_program.island_idx
            )
            
            if not similarity_scores:
                logger.info(
                    f"NOVELTY CHECK {attempt + 1}/{self.max_novelty_attempts}: "
                    "Accepting - no similarity scores"
                )
                return True, novelty_metadata
            
            # Find most similar program
            max_similarity = max(similarity_scores)
            most_similar_idx = similarity_scores.index(max_similarity)
            
            novelty_metadata["max_similarity"] = max_similarity
            novelty_metadata["similarity_scores"] = similarity_scores
            
            # Check if below threshold
            if max_similarity < self.similarity_threshold:
                logger.info(
                    f"NOVELTY CHECK {attempt + 1}/{self.max_novelty_attempts}: "
                    f"Accepting - similarity {max_similarity:.3f} < {self.similarity_threshold}"
                )
                return True, novelty_metadata
            
            # Get most similar program
            island_programs = database.get_programs_by_island(parent_program.island_idx)
            most_similar_program = island_programs[most_similar_idx]
            
            # Read proposed code
            try:
                with open(exec_fname, "r", encoding="utf-8") as f:
                    proposed_code = f.read()
            except Exception as e:
                logger.error(f"Failed to read code from {exec_fname}: {e}")
                return False, novelty_metadata
            
            # Query ensemble
            is_novel, explanation, cost = self.check_llm_novelty(
                proposed_code,
                most_similar_program,
                use_async=use_async
            )
            
            novelty_metadata["novelty_checks_performed"] += 1
            novelty_metadata["novelty_total_cost"] += cost
            novelty_metadata["novelty_explanation"] = explanation
            
            if is_novel:
                logger.info(
                    f"NOVELTY CHECK {attempt + 1}/{self.max_novelty_attempts}: "
                    f"Accepting - ensemble voted NOVEL"
                )
                return True, novelty_metadata
            else:
                logger.info(
                    f"NOVELTY CHECK {attempt + 1}/{self.max_novelty_attempts}: "
                    f"Rejecting - ensemble voted NOT_NOVEL"
                )
        
        # Max attempts reached
        logger.info(
            f"NOVELTY CHECK: Rejecting after {self.max_novelty_attempts} attempts"
        )
        return False, novelty_metadata
    
    def log_novelty_skip_message(self, reason: str) -> None:
        """Log a message about skipping novelty check."""
        logger.info(f"NOVELTY CHECK: Skipping rejection sampling - {reason}")
