import re
from datetime import datetime
from typing import Dict, Any, Tuple, List
from src.utils import calculate_months_between, clean_text
from src.config import SERVICE_COMPANIES, NON_TECH_TITLES, CURRENT_DATE_STR, MAX_TECH_AGE_MONTHS

class CandidateParser:
    """Parses candidate profiles and runs validation/flagging logic."""
    
    @staticmethod
    def build_rich_profile_text(candidate: Dict[str, Any]) -> str:
        """Combines profile, headline, summary, career, education, and skills into a rich text block."""
        profile = candidate.get("profile", {})
        career = candidate.get("career_history", [])
        skills = candidate.get("skills", [])
        education = candidate.get("education", [])
        certifications = candidate.get("certifications", [])
        
        parts = []
        
        # Profile core
        headline = profile.get("headline", "")
        summary = profile.get("summary", "")
        parts.append(f"Current Title: {profile.get('current_title', '')}")
        if headline:
            parts.append(f"Headline: {headline}")
        if summary:
            parts.append(f"Summary: {summary}")
            
        # Skills
        skill_names = [s.get("name", "") for s in skills if s.get("name")]
        if skill_names:
            parts.append(f"Skills: {', '.join(skill_names)}")
            
        # Career History
        career_parts = []
        for idx, job in enumerate(career):
            job_title = job.get("title", "")
            job_company = job.get("company", "")
            job_desc = job.get("description", "")
            dur = job.get("duration_months", 0)
            
            job_str = f"Job {idx+1}: {job_title} at {job_company} ({dur} months)"
            if job_desc:
                job_str += f" - {job_desc}"
            career_parts.append(job_str)
            
        if career_parts:
            parts.append("Work Experience:\n" + "\n".join(career_parts))
            
        # Education
        edu_parts = []
        for edu in education:
            deg = edu.get("degree", "")
            field = edu.get("field_of_study", "")
            inst = edu.get("institution", "")
            edu_str = f"{deg} in {field} from {inst}"
            edu_parts.append(edu_str)
            
        if edu_parts:
            parts.append("Education: " + "; ".join(edu_parts))
            
        # Certifications
        cert_names = [c.get("name", "") for c in certifications if c.get("name")]
        if cert_names:
            parts.append(f"Certifications: {', '.join(cert_names)}")
            
        return "\n\n".join(parts)

    @staticmethod
    def check_is_honeypot(candidate: Dict[str, Any]) -> Tuple[bool, str]:
        """Detects if a candidate is a honeypot (has impossible, contradictory profile data)."""
        profile = candidate.get("profile", {})
        career = candidate.get("career_history", [])
        skills = candidate.get("skills", [])
        education = candidate.get("education", [])
        
        years_exp = float(profile.get("years_of_experience", 0.0))
        
        # 1. Job Duration Exceeds Calendar Elapsed Time
        for idx, job in enumerate(career):
            start_str = job.get("start_date")
            end_str = job.get("end_date")
            dur_months = job.get("duration_months", 0)
            
            if start_str:
                elapsed_months = calculate_months_between(start_str, end_str, CURRENT_DATE_STR)
                # If claimed duration exceeds actual elapsed time by more than 12 months, it is a honeypot
                if dur_months > elapsed_months + 12:
                    return True, f"Honeypot: Job {idx} duration ({dur_months} mos) exceeds calendar elapsed ({elapsed_months} mos)"

        # 2. Career Job Durations Sum Exceeds Profile Experience significantly
        total_job_months = sum(job.get("duration_months", 0) for job in career)
        if years_exp > 0 and (total_job_months / 12.0) > (years_exp + 2.5):
            return True, f"Honeypot: Career job sum ({total_job_months/12.0:.1f} yrs) exceeds profile experience ({years_exp:.1f} yrs)"
            
        # 3. Skill Duration Exceeds Profile Experience significantly
        for s in skills:
            skill_yrs = s.get("duration_months", 0) / 12.0
            if years_exp > 0 and skill_yrs > (years_exp + 2.5):
                return True, f"Honeypot: Skill '{s.get('name')}' duration ({skill_yrs:.1f} yrs) exceeds profile experience ({years_exp:.1f} yrs)"
                
        # 4. Expert Proficiency with Zero Duration
        expert_zero_duration_skills = [
            s.get("name") for s in skills 
            if s.get("proficiency") == "expert" and s.get("duration_months", 0) == 0
        ]
        if len(expert_zero_duration_skills) >= 3:
            return True, f"Honeypot: Expert in skills {expert_zero_duration_skills} with 0 duration"

        # 5. Modern Technology Experience Age Anomaly (e.g. 7 years of LangChain)
        for s in skills:
            name_lower = s.get("name", "").lower()
            duration_months = s.get("duration_months", 0)
            
            for tech, max_months in MAX_TECH_AGE_MONTHS.items():
                if tech in name_lower and duration_months > max_months:
                    return True, f"Honeypot: Skill '{s.get('name')}' duration ({duration_months} mos) exceeds technology age ({max_months} mos)"
                    
        # 6. Education Dates Anomaly
        for idx, edu in enumerate(education):
            start_yr = edu.get("start_year", 0)
            end_yr = edu.get("end_year", 0)
            if start_yr > 0 and end_yr > 0 and end_yr < start_yr:
                return True, f"Honeypot: Education {idx} end year ({end_yr}) is before start year ({start_yr})"
                
        return False, ""

    @staticmethod
    def check_is_keyword_stuffer(candidate: Dict[str, Any]) -> Tuple[bool, str]:
        """Detects keyword stuffers (non-technical candidates claiming AI/ML expertise)."""
        profile = candidate.get("profile", {})
        skills = candidate.get("skills", [])
        
        current_title = profile.get("current_title", "").lower().strip()
        headline = profile.get("headline", "").lower().strip()
        
        # Check if candidate is in a non-technical role
        is_non_tech = any(title in current_title or title in headline for title in NON_TECH_TITLES)
        
        if is_non_tech:
            # Check if they list multiple AI-native terms in their skills
            ai_keywords = {"ai", "ml", "machine learning", "deep learning", "nlp", "natural language processing", 
                           "embeddings", "retrieval", "rag", "vector search", "pinecone", "weaviate", "qdrant", 
                           "milvus", "llm", "large language models", "generative ai", "langchain"}
            
            matching_ai_skills = [
                s.get("name") for s in skills 
                if s.get("name", "").lower().strip() in ai_keywords
            ]
            
            # If a non-tech profile lists 3 or more AI skills, it's a keyword stuffer trap
            if len(matching_ai_skills) >= 3:
                return True, f"Keyword Stuffer: Non-tech title '{profile.get('current_title')}' but lists AI skills: {matching_ai_skills}"
                
        return False, ""

    @staticmethod
    def calculate_ai_experience_years(candidate: Dict[str, Any]) -> float:
        """Sums the durations of jobs in career history that are AI/ML/NLP/Search related."""
        career = candidate.get("career_history", [])
        ai_pattern = re.compile(
            r"\b(ai|ml|machine learning|deep learning|nlp|natural language processing|computer vision|cv|"
            r"search|ranking|recommendation|retrieval|vector|embeddings|rag|llm|generative ai|data science|"
            r"data scientist|applied ml|applied ai|neural)\b", re.IGNORECASE
        )
        
        total_months = 0
        for job in career:
            title = job.get("title", "")
            desc = job.get("description", "")
            
            if ai_pattern.search(title) or ai_pattern.search(desc):
                total_months += job.get("duration_months", 0)
                
        return total_months / 12.0

    @staticmethod
    def check_service_only_history(candidate: Dict[str, Any]) -> bool:
        """Checks if all career history companies are service/consulting firms."""
        career = candidate.get("career_history", [])
        if not career:
            return False
            
        service_count = 0
        for job in career:
            company = job.get("company", "").lower()
            industry = job.get("industry", "").lower()
            
            is_service = (
                any(sc in company for sc in SERVICE_COMPANIES) or
                "it services" in industry or
                "consulting" in industry
            )
            if is_service:
                service_count += 1
                
        return service_count == len(career)
