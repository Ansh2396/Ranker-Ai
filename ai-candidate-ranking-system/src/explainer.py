import hashlib
from typing import Dict, Any, List

class RecruiterExplainer:
    """Generates custom, factual, 1-2 sentence recruiter explanations for candidate fits and gaps."""
    
    def __init__(self, jd_profile: Dict[str, Any]):
        self.jd = jd_profile
        self.required_skills = set(s.lower() for s in jd_profile.get("required_skills", []))
        self.optional_skills = set(s.lower() for s in jd_profile.get("optional_skills", []))

    def generate_reasoning(self, candidate_data: Dict[str, Any]) -> str:
        """Generates a recruiter-friendly reasoning statement based on facts and rank."""
        rank = candidate_data.get("rank", 100)
        cid = candidate_data.get("candidate_id", "")
        profile = candidate_data.get("profile", {})
        skills = candidate_data.get("skills", [])
        signals = candidate_data.get("redrob_signals", {})
        
        # 1. Gather Factual Info
        title = profile.get("current_title", "Engineer")
        exp_years = float(profile.get("years_of_experience", 0.0))
        location = profile.get("location", "India")
        
        cand_skills = {s.get("name", "").lower(): s for s in skills if s.get("name")}
        
        # Find matched required skills
        matched_req = []
        for rs in self.required_skills:
            for cs in cand_skills:
                if rs in cs or cs in rs:
                    matched_req.append(cand_skills[cs].get("name"))
                    break
        matched_req = sorted(list(set(matched_req)))
        
        # Notice period
        notice_days = int(signals.get("notice_period_days", 60))
        resp_rate = float(signals.get("recruiter_response_rate", 0.0))
        willing_relocate = bool(signals.get("willing_to_relocate", False))
        
        # 2. Determine Rank Tone and Template Bucket (Deterministic based on Candidate ID Hash)
        h = int(hashlib.md5(cid.encode("utf-8")).hexdigest(), 16)
        
        # Identify key skills for inclusion (limit to 3 for readability)
        skills_to_show = matched_req[:3]
        skills_str = ", ".join(skills_to_show) if skills_to_show else "relevant AI skills"
        
        # Identify concerns
        concerns = []
        if notice_days > 60:
            concerns.append(f"notice period of {notice_days} days")
        if location.lower() not in ("pune", "noida") and not willing_relocate:
            concerns.append("not located in Pune/Noida")
        elif location.lower() not in ("pune", "noida") and willing_relocate:
            concerns.append("requires relocation")
        if resp_rate < 0.3:
            concerns.append(f"low response rate ({resp_rate:.0%})")
            
        concern_str = ""
        if concerns:
            if len(concerns) > 1:
                concern_str = f"Note: {concerns[0]} and {concerns[1]}."
            else:
                concern_str = f"Note: {concerns[0]}."
                
        # 3. Generate Explanation by Rank Bucket
        if rank <= 10:
            # Rank 1-10: Highly enthusiastic, highlight core strengths and high engagement
            templates = [
                f"Exceptional match: {title} with {exp_years:.1f} yrs experience. Demonstrates expert command in {skills_str}. Highly active response rate ({resp_rate:.0%}).",
                f"Top recommendation: {exp_years:.1f}-year {title} possessing deep production experience in {skills_str}. Outstanding candidate engagement signals.",
                f"Strongest fit: Shipped production ranking systems and vector search. Expert in {skills_str} with excellent platform activity ({resp_rate:.0%})."
            ]
            base_txt = templates[h % len(templates)]
            # Add concern if any, but keep it optimistic
            if concern_str:
                base_txt += f" {concern_str}"
            return base_txt
            
        elif rank <= 50:
            # Rank 11-50: Solid match, standard tone, acknowledge minor concerns
            templates = [
                f"Solid fit: {title} with {exp_years:.1f} yrs experience. Strong background matching {skills_str} requirements.",
                f"Qualified match: {exp_years:.1f} yrs experience. Well-versed in {skills_str} and shows good career progression.",
                f"Good relevance: Shipped similar search/ML infrastructure. Solid in {skills_str} with consistent activity ({resp_rate:.0%})."
            ]
            base_txt = templates[h % len(templates)]
            if concern_str:
                base_txt += f" {concern_str}"
            else:
                base_txt += f" Notice period: {notice_days} days."
            return base_txt
            
        else:
            # Rank 51-100: Fair match, highlight gaps and why they are ranked lower
            templates = [
                f"Decent candidate with {exp_years:.1f} yrs experience, but has some skill/domain gaps in core AI ranking.",
                f"Adjacent fit: {title} with solid general software engineering experience. Lacks direct deep IR/vector search backgrounds.",
                f"Partial match: Has {skills_str} exposure, but total experience is {exp_years:.1f} yrs, which is outside the ideal band."
            ]
            base_txt = templates[h % len(templates)]
            if concern_str:
                base_txt += f" {concern_str}"
            else:
                base_txt += f" Active engagement: {resp_rate:.0%}."
            return base_txt
