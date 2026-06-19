import logging
from typing import Dict, Any, Tuple
from datetime import datetime
from src.utils import parse_date, calculate_months_between, cosine_similarity
from src.candidate_parser import CandidateParser
from src.config import (
    WEIGHT_SEMANTIC, WEIGHT_SKILLS, WEIGHT_EXPERIENCE, WEIGHT_CAREER, WEIGHT_SIGNALS,
    MIN_TARGET_EXPERIENCE, MAX_TARGET_EXPERIENCE, IDEAL_MIN_EXPERIENCE, IDEAL_MAX_EXPERIENCE,
    CURRENT_DATE_STR
)

logger = logging.getLogger(__name__)

class ScoringEngine:
    """Calculates hybrid scores for candidates against a job description profile."""
    
    def __init__(self, jd_profile: Dict[str, Any]):
        self.jd = jd_profile
        self.required_skills = [s.lower() for s in jd_profile.get("required_skills", [])]
        self.optional_skills = [s.lower() for s in jd_profile.get("optional_skills", [])]

    def compute_scores(self, candidate: Dict[str, Any], candidate_emb=None, jd_emb=None) -> Dict[str, Any]:
        """Computes all individual scores and the final weighted score for a candidate."""
        cid = candidate["candidate_id"]
        
        # 1. Check for Honeypots (Immediate Disqualification)
        is_honeypot, honeypot_reason = CandidateParser.check_is_honeypot(candidate)
        if is_honeypot:
            return {
                "candidate_id": cid,
                "final_score": 0.0,
                "semantic_score": 0.0,
                "skill_score": 0.0,
                "experience_score": 0.0,
                "career_score": 0.0,
                "activity_score": 0.0,
                "is_honeypot": True,
                "is_keyword_stuffer": False,
                "honeypot_reason": honeypot_reason,
                "short_reason": f"Disqualified: {honeypot_reason}"
            }
            
        # 2. Check for Keyword Stuffers (Significant Down-ranking)
        is_stuffer, stuffer_reason = CandidateParser.check_is_keyword_stuffer(candidate)
        
        # 3. Calculate Semantic Score (40%)
        semantic_score = 0.0
        if candidate_emb is not None and jd_emb is not None:
            cosine_sim = cosine_similarity(candidate_emb, jd_emb)
            # Map cosine similarity (typically 0.3 - 0.9) to a clean 0-1 scale
            semantic_score = max(0.0, cosine_sim)
            
        # 4. Calculate Skill Match Score (25%)
        skill_score = self._calculate_skill_score(candidate)
        
        # 5. Calculate Experience Relevance Score (15%)
        experience_score = self._calculate_experience_score(candidate)
        
        # 6. Calculate Career Progression Score (10%)
        career_score = self._calculate_career_score(candidate)
        
        # 7. Calculate Behavioral / Platform Signals Score (10%)
        activity_score = self._calculate_activity_score(candidate)
        
        # Apply stuffer penalty if detected
        if is_stuffer:
            # Drop score to near zero to push to bottom
            semantic_score *= 0.1
            skill_score = 0.05
            experience_score *= 0.1
            career_score *= 0.1
            activity_score *= 0.2
            
        # Compute Weighted Final Score
        final_score = (
            WEIGHT_SEMANTIC * semantic_score +
            WEIGHT_SKILLS * skill_score +
            WEIGHT_EXPERIENCE * experience_score +
            WEIGHT_CAREER * career_score +
            WEIGHT_SIGNALS * activity_score
        )
        
        # Format a short reasoning summary
        short_reason = self._generate_short_reason(candidate, is_stuffer, stuffer_reason)
        
        return {
            "candidate_id": cid,
            "final_score": round(final_score, 4),
            "semantic_score": round(semantic_score, 4),
            "skill_score": round(skill_score, 4),
            "experience_score": round(experience_score, 4),
            "career_score": round(career_score, 4),
            "activity_score": round(activity_score, 4),
            "is_honeypot": False,
            "is_keyword_stuffer": is_stuffer,
            "honeypot_reason": "",
            "short_reason": short_reason
        }

    def _calculate_skill_score(self, candidate: Dict[str, Any]) -> float:
        """Evaluates how well candidate's skills match the JD, weighted by proficiency and tenure."""
        skills = candidate.get("skills", [])
        if not skills:
            return 0.0
            
        cand_skills = {}
        for s in skills:
            name = s.get("name", "").lower().strip()
            if name:
                cand_skills[name] = s
                
        # Proficiency multipliers
        prof_mult = {
            "expert": 1.0,
            "advanced": 0.8,
            "intermediate": 0.6,
            "beginner": 0.3
        }
        
        matched_required_val = 0.0
        matched_optional_val = 0.0
        
        # 1. Match Required Skills
        for req in self.required_skills:
            matched = False
            # Direct or substring match
            for name, details in cand_skills.items():
                if req in name or name in req:
                    # Score based on proficiency, duration (capped at 36 mos), and endorsements
                    prof = details.get("proficiency", "intermediate")
                    duration = details.get("duration_months", 12)
                    endorse = details.get("endorsements", 0)
                    
                    # Ignore skills with 0 duration as they are likely keyword stuffing
                    if duration == 0:
                        continue
                        
                    score = prof_mult.get(prof, 0.6)
                    score *= min(1.0, duration / 36.0) # 3 years experience weight
                    score += min(0.1, endorse / 100.0) # endorsement bonus
                    
                    matched_required_val += min(1.0, score)
                    matched = True
                    break
                    
        # 2. Match Optional Skills
        for opt in self.optional_skills:
            # Direct or substring match
            for name, details in cand_skills.items():
                if opt in name or name in opt:
                    prof = details.get("proficiency", "intermediate")
                    duration = details.get("duration_months", 12)
                    
                    if duration == 0:
                        continue
                        
                    score = prof_mult.get(prof, 0.6)
                    score *= min(1.0, duration / 36.0)
                    
                    matched_optional_val += min(1.0, score)
                    break
                    
        # Normalize: required matches are worth 1.0, optional matches are worth 0.5
        total_req_count = len(self.required_skills)
        if total_req_count == 0:
            return 0.5
            
        max_possible_score = total_req_count * 1.0 + len(self.optional_skills) * 0.5
        earned_score = matched_required_val * 1.0 + matched_optional_val * 0.5
        
        return min(1.0, earned_score / max_possible_score)

    def _calculate_experience_score(self, candidate: Dict[str, Any]) -> float:
        """Evaluates total years of experience, AI/ML relevance, and service vs product background."""
        profile = candidate.get("profile", {})
        years_exp = float(profile.get("years_of_experience", 0.0))
        
        # 1. Total Experience fit (5-9 years)
        if IDEAL_MIN_EXPERIENCE <= years_exp <= IDEAL_MAX_EXPERIENCE:
            base_exp_score = 1.0
        elif MIN_TARGET_EXPERIENCE <= years_exp <= MAX_TARGET_EXPERIENCE:
            base_exp_score = 0.8
        elif years_exp < MIN_TARGET_EXPERIENCE:
            base_exp_score = years_exp / MIN_TARGET_EXPERIENCE
        else: # Over-experienced decay
            base_exp_score = max(0.2, 1.0 - (years_exp - MAX_TARGET_EXPERIENCE) / 10.0)
            
        # 2. AI/ML specific experience (Targeting 4-5 years)
        ai_exp_years = CandidateParser.calculate_ai_experience_years(candidate)
        relevance_multiplier = min(1.0, ai_exp_years / 4.0)
        
        # Combine experience years and relevance
        exp_score = base_exp_score * (0.4 + 0.6 * relevance_multiplier)
        
        # 3. Service Company Penalty (IT services companies check)
        is_service_only = CandidateParser.check_service_only_history(candidate)
        if is_service_only:
            exp_score *= 0.2 # 80% penalty for service-only history
            
        return exp_score

    def _calculate_career_score(self, candidate: Dict[str, Any]) -> float:
        """Evaluates average tenure (penalizing job-hoppers) and seniority progression."""
        career = candidate.get("career_history", [])
        if not career:
            return 0.5
            
        # 1. Calculate Average Job Tenure
        total_months = sum(job.get("duration_months", 0) for job in career)
        avg_tenure_months = total_months / len(career)
        
        # Job hopping penalty (< 1.5 yrs average tenure with multiple companies)
        tenure_score = 1.0
        if len(career) >= 3 and avg_tenure_months < 18.0:
            tenure_score = max(0.2, avg_tenure_months / 18.0)
            
        # Loyalty / stability bonus (any job > 3 years)
        stability_bonus = 0.0
        if any(job.get("duration_months", 0) >= 36 for job in career):
            stability_bonus = 0.2
            
        # 2. Title Progression
        # Check if titles show progression, e.g., containing "senior", "lead", "manager" in current vs past
        progression_score = 0.5
        titles = [job.get("title", "").lower() for job in career]
        
        # Reverse order (earliest job to current job)
        titles.reverse()
        senior_keywords = ["senior", "sr", "lead", "principal", "staff", "manager", "head", "director", "founding"]
        
        # Check if latest job has senior keyword and earlier didn't, or if they hold senior status
        current_title = titles[-1] if titles else ""
        has_senior_status = any(k in current_title for k in senior_keywords)
        
        if has_senior_status:
            progression_score = 1.0
        else:
            progression_score = 0.6
            
        final_career_score = (tenure_score * 0.6 + progression_score * 0.4) + stability_bonus
        return min(1.0, final_career_score)

    def _calculate_activity_score(self, candidate: Dict[str, Any]) -> float:
        """Evaluates platform active days, recruiter response rates, location match, and notice period."""
        signals = candidate.get("redrob_signals", {})
        profile = candidate.get("profile", {})
        
        if not signals:
            return 0.5
            
        # 1. Recruiter Response Rate (30%)
        response_rate = float(signals.get("recruiter_response_rate", 0.0))
        
        # 2. Last Active Date Recency (25%)
        last_active_str = signals.get("last_active_date", CURRENT_DATE_STR)
        days_since_active = 0
        try:
            active_dt = parse_date(last_active_str)
            current_dt = parse_date(CURRENT_DATE_STR)
            if active_dt and current_dt:
                days_since_active = (current_dt - active_dt).days
        except:
            pass
            
        if days_since_active <= 30:
            recency_score = 1.0
        elif days_since_active <= 90:
            recency_score = 0.8
        elif days_since_active <= 180:
            recency_score = 0.5
        else:
            recency_score = 0.1 # Heavily downweight candidates inactive for > 6 months
            
        # 3. Notice Period Score (20%)
        notice_days = int(signals.get("notice_period_days", 60))
        if notice_days <= 30:
            notice_score = 1.0
        elif notice_days <= 60:
            notice_score = 0.8
        elif notice_days <= 90:
            notice_score = 0.5
        else:
            notice_score = 0.2
            
        # 4. Location and Relocation Score (15%)
        # Noida/Pune preferred (hybrid). relocation from tier-1 cities is fine.
        loc_clean = profile.get("location", "").lower().strip()
        country_clean = profile.get("country", "").lower().strip()
        
        willing_relocate = bool(signals.get("willing_to_relocate", False))
        preferred_locations = [l.lower() for l in self.jd.get("locations", ["noida", "pune"])]
        tier1_cities = {"bangalore", "mumbai", "hyderabad", "delhi", "delhi ncr"}
        
        is_preferred_loc = any(pl in loc_clean for pl in preferred_locations)
        is_tier1_loc = any(t in loc_clean for t in tier1_cities)
        
        if is_preferred_loc:
            location_score = 1.0
        elif is_tier1_loc and willing_relocate and country_clean in ("india", "in"):
            location_score = 0.8
        elif is_tier1_loc and not willing_relocate:
            location_score = 0.3
        else:
            location_score = 0.1 # Out of location boundaries
            
        # 5. Profile Completeness and GitHub Activity (10%)
        completeness = float(signals.get("profile_completeness_score", 50.0)) / 100.0
        github = float(signals.get("github_activity_score", -1.0))
        github_score = max(0.0, github / 100.0) if github >= 0 else 0.2 # small baseline for no github
        
        profile_completeness_score = completeness * 0.6 + github_score * 0.4
        
        final_activity = (
            response_rate * 0.30 +
            recency_score * 0.25 +
            notice_score * 0.20 +
            location_score * 0.15 +
            profile_completeness_score * 0.10
        )
        return min(1.0, final_activity)

    def _generate_short_reason(self, candidate: Dict[str, Any], is_stuffer: bool, stuffer_reason: str) -> str:
        """Generates a brief summary explanation for the recruiter dashboard."""
        if is_stuffer:
            return f"Keyword Stuffer: {stuffer_reason}"
            
        profile = candidate.get("profile", {})
        title = profile.get("current_title", "Candidate")
        exp = profile.get("years_of_experience", 0.0)
        signals = candidate.get("redrob_signals", {})
        resp_rate = signals.get("recruiter_response_rate", 0.0)
        
        # Calculate matched skills count
        skills = candidate.get("skills", [])
        cand_skills = {s.get("name", "").lower() for s in skills if s.get("name")}
        
        matched_count = 0
        for req in self.required_skills:
            if any(req in cs or cs in req for cs in cand_skills):
                matched_count += 1
                
        return f"{title} with {exp:.1f} yrs; {matched_count} AI core skills; response rate {resp_rate:.2f}."
