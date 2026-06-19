import logging
import time
from typing import List, Dict, Any, Tuple
import numpy as np
from src.config import STAGE1_PRUNE_LIMIT, CURRENT_DATE_STR
from src.candidate_parser import CandidateParser
from src.scoring import ScoringEngine
from src.embeddings import EmbeddingEngine

logger = logging.getLogger(__name__)

class CandidateRanker:
    """Manages the two-stage ranking pipeline for scaling AI ranking to 100k candidates."""
    
    def __init__(self, jd_profile: Dict[str, Any], embedding_engine: EmbeddingEngine):
        self.jd = jd_profile
        self.emb_engine = embedding_engine
        self.scorer = ScoringEngine(jd_profile)
        self.required_skills = set(s.lower() for s in jd_profile.get("required_skills", []))
        self.optional_skills = set(s.lower() for s in jd_profile.get("optional_skills", []))
        
    def _compute_stage1_heuristics(self, candidate: Dict[str, Any]) -> float:
        """Fast heuristic scorer to select the top candidate subset."""
        # 1. Fast Honeypot filter
        is_honeypot, _ = CandidateParser.check_is_honeypot(candidate)
        if is_honeypot:
            return -9999.0  # Force honeypots to the bottom immediately
            
        profile = candidate.get("profile", {})
        skills = candidate.get("skills", [])
        title = profile.get("current_title", "").lower()
        headline = profile.get("headline", "").lower()
        years_exp = float(profile.get("years_of_experience", 0.0))
        
        # 2. Keyword Stuffer filter
        is_stuffer, _ = CandidateParser.check_is_keyword_stuffer(candidate)
        if is_stuffer:
            return -999.0 # Downweight keyword stuffers significantly
            
        # 3. Service Company filter
        is_service_only = CandidateParser.check_service_only_history(candidate)
        service_penalty = -50.0 if is_service_only else 0.0
        
        # 4. Title relevance
        title_score = 0.0
        title_keywords = ["ai", "ml", "machine learning", "deep learning", "nlp", "search", 
                          "retrieval", "ranking", "data scientist", "backend", "software engineer", "developer"]
        if any(kw in title for kw in title_keywords):
            title_score += 20.0
        if any(kw in headline for kw in title_keywords):
            title_score += 10.0
            
        # 5. Experience relevance
        exp_score = 0.0
        if 5.0 <= years_exp <= 9.0:
            exp_score += 15.0
        elif 4.0 <= years_exp <= 15.0:
            exp_score += 8.0
            
        # 6. Skill overlap
        skill_score = 0.0
        cand_skills = set(s.get("name", "").lower().strip() for s in skills if s.get("name"))
        
        # Required skills overlap
        for rs in self.required_skills:
            if any(rs in cs or cs in rs for cs in cand_skills):
                skill_score += 10.0
                
        # Optional skills overlap
        for os in self.optional_skills:
            if any(os in cs or cs in os for cs in cand_skills):
                skill_score += 4.0
                
        # 7. Basic signals (response rate + activity)
        signals = candidate.get("redrob_signals", {})
        resp_rate = float(signals.get("recruiter_response_rate", 0.0))
        signal_score = resp_rate * 10.0
        
        return title_score + exp_score + skill_score + signal_score + service_penalty

    def rank_candidates(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Executes the two-stage ranking pipeline on the full candidate pool."""
        total_candidates = len(candidates)
        logger.info(f"Starting two-stage ranking for {total_candidates} candidates...")
        
        t0 = time.time()
        
        # --- STAGE 1: Heuristic Pruning ---
        logger.info("Stage 1: Running fast heuristics pruning...")
        scored_candidates = []
        for c in candidates:
            h_score = self._compute_stage1_heuristics(c)
            scored_candidates.append((c, h_score))
            
        # Sort by heuristic score descending
        scored_candidates.sort(key=lambda x: x[1], reverse=True)
        
        # Select top K candidates for Stage 2
        prune_limit = min(STAGE1_PRUNE_LIMIT, len(scored_candidates))
        top_k_candidates = [item[0] for item in scored_candidates[:prune_limit]]
        
        t1 = time.time()
        logger.info(f"Stage 1 completed in {t1 - t0:.2f} seconds. Selected top {prune_limit} candidates for re-ranking.")
        
        # --- STAGE 2: Semantic Re-ranking ---
        logger.info("Stage 2: Building rich texts and generating embeddings...")
        
        # Construct rich texts
        rich_texts = [CandidateParser.build_rich_profile_text(c) for c in top_k_candidates]
        
        # Embed candidate profiles and job description
        candidate_embeddings = self.emb_engine.get_embeddings(rich_texts)
        jd_embedding = self.emb_engine.get_embedding(self.jd.get("raw_text", ""))
        
        # Run scoring engine
        logger.info("Stage 2: Computing full hybrid scores...")
        final_scores = []
        for idx, candidate in enumerate(top_k_candidates):
            scores = self.scorer.compute_scores(
                candidate, 
                candidate_emb=candidate_embeddings[idx], 
                jd_emb=jd_embedding
            )
            final_scores.append((candidate, scores))
            
        # Sort by final score descending, and break ties by candidate_id ascending (deterministic)
        # Note: python's sort is stable, so we sort by secondary key first, then primary key.
        final_scores.sort(key=lambda x: x[0]["candidate_id"], reverse=False) # Ascending ID
        final_scores.sort(key=lambda x: x[1]["final_score"], reverse=True)    # Descending Score
        
        # Format results
        ranked_list = []
        for rank, (cand, scores) in enumerate(final_scores, 1):
            result = {
                "rank": rank,
                "candidate_id": cand["candidate_id"],
                "profile": cand["profile"],
                "career_history": cand["career_history"],
                "skills": cand["skills"],
                "redrob_signals": cand["redrob_signals"],
                "score": scores["final_score"],
                "semantic_score": scores["semantic_score"],
                "skill_score": scores["skill_score"],
                "experience_score": scores["experience_score"],
                "career_score": scores["career_score"],
                "activity_score": scores["activity_score"],
                "is_honeypot": scores["is_honeypot"],
                "is_keyword_stuffer": scores["is_keyword_stuffer"],
                "honeypot_reason": scores["honeypot_reason"],
                "short_reason": scores["short_reason"]
            }
            ranked_list.append(result)
            
        t2 = time.time()
        logger.info(f"Stage 2 completed in {t2 - t1:.2f} seconds. Total runtime: {t2 - t0:.2f} seconds.")
        
        return ranked_list
