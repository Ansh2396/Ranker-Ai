import os
import sys
import argparse
import logging
import json
import pandas as pd
from typing import List, Dict, Any

# Ensure parent directory is in path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import DEFAULT_JOBS_FILE, DEFAULT_CANDIDATES_FILE, OUTPUT_DIR
from src.data_loader import load_job_description, load_candidates
from src.jd_parser import JobDescriptionParser
from src.embeddings import EmbeddingEngine
from src.ranker import CandidateRanker
from src.explainer import RecruiterExplainer

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("main")

def generate_mock_data_if_needed():
    """Generates mock job description and candidate files if not found, to allow local testing."""
    mock_jd_path = os.path.join(OUTPUT_DIR, "../data/mock_job_description.txt")
    mock_cand_path = os.path.join(OUTPUT_DIR, "../data/mock_candidates.json")
    
    os.makedirs(os.path.dirname(mock_jd_path), exist_ok=True)
    
    # 1. Mock Job Description
    if not os.path.exists(mock_jd_path):
        logger.info(f"Mock job description not found. Generating default mock JD at {mock_jd_path}...")
        mock_jd = (
            "Job Description: Senior AI Engineer — Founding Team\n"
            "Company: Redrob AI\n"
            "Experience Required: 5-9 years\n"
            "Location: Pune/Noida, India (Hybrid)\n"
            "We are seeking a Senior AI Engineer. Required skills: embeddings, vector databases, Pinecone, python, ndcg, nlp, ranking.\n"
            "Optional skills: fine-tuning, lora, qlora, xgboost, hr-tech, distributed systems.\n"
            "Preferred notice period: sub-30 days."
        )
        with open(mock_jd_path, "w", encoding="utf-8") as f:
            f.write(mock_jd)
            
    # 2. Mock Candidates
    if not os.path.exists(mock_cand_path):
        logger.info(f"Mock candidates file not found. Generating 120 mock candidates at {mock_cand_path}...")
        mock_candidates = []
        
        # A template to generate many candidates
        titles = [
            ("Senior AI Engineer", "AI/ML", 7.2, ["embeddings", "vector databases", "python", "ndcg", "nlp", "ranking", "pinecone"], "pune"),
            ("ML Engineer", "AI/ML", 6.0, ["python", "nlp", "xgboost", "embeddings", "vector search"], "noida"),
            ("Backend Developer", "IT Services", 5.5, ["python", "sql", "aws", "django"], "bangalore"),
            ("Graphic Designer", "Marketing", 4.5, ["photoshop", "figma", "illustrator"], "mumbai"),
            ("HR Manager", "Human Resources", 8.2, ["recruiting", "sourcing", "excel"], "noida"),
            ("Software Engineer", "Technology", 3.0, ["python", "javascript", "react"], "pune")
        ]
        
        for i in range(1, 121):
            cid = f"CAND_{i:07d}"
            # Select title template
            t_idx = (i - 1) % len(titles)
            t_name, ind, exp_y, t_skills, loc = titles[t_idx]
            
            # Insert some traps (Honeypots and Keyword Stuffers)
            is_honeypot = False
            is_stuffer = False
            
            skills_list = [{"name": s, "proficiency": "advanced", "endorsements": 10, "duration_months": int(exp_y * 12)} for s in t_skills]
            career_history = [{
                "company": "Tech Corp" if i % 2 == 0 else "Infosys",
                "title": t_name,
                "start_date": "2020-01-01",
                "end_date": None,
                "duration_months": int(exp_y * 12),
                "is_current": True,
                "industry": ind,
                "company_size": "501-1000",
                "description": f"Worked as {t_name} building core modules and working with team."
            }]
            
            # Anomaly type 1: Honeypot with job duration mismatch (CAND_0000005, etc.)
            if i % 15 == 0:
                is_honeypot = True
                career_history[0]["start_date"] = "2024-01-01"
                career_history[0]["duration_months"] = 144 # 12 years but started in 2024!
                
            # Anomaly type 2: Honeypot with expert skills and 0 duration (CAND_0000010, etc.)
            elif i % 20 == 0:
                is_honeypot = True
                skills_list = [
                    {"name": "Python", "proficiency": "expert", "endorsements": 5, "duration_months": 0},
                    {"name": "ML", "proficiency": "expert", "endorsements": 5, "duration_months": 0},
                    {"name": "NLP", "proficiency": "expert", "endorsements": 5, "duration_months": 0}
                ]
                
            # Anomaly type 3: Keyword stuffer (Graphic Designer claiming AI skills)
            elif i % 13 == 0:
                is_stuffer = True
                t_name = "Graphic Designer"
                ind = "Design"
                skills_list.extend([
                    {"name": "embeddings", "proficiency": "expert", "duration_months": 12},
                    {"name": "vector databases", "proficiency": "expert", "duration_months": 12},
                    {"name": "nlp", "proficiency": "expert", "duration_months": 12}
                ])
                
            # Add signup/active date
            signup_date = "2024-01-01"
            last_active_date = "2026-06-01"
            if is_honeypot and i % 2 == 0:
                last_active_date = "2023-01-01" # last active before signup
                
            mock_candidates.append({
                "candidate_id": cid,
                "profile": {
                    "anonymized_name": f"Candidate {i}",
                    "headline": f"{t_name} | {exp_y}+ yrs experience",
                    "summary": f"Professional with experience as {t_name} in {ind}.",
                    "location": loc,
                    "country": "India",
                    "years_of_experience": exp_y,
                    "current_title": t_name,
                    "current_company": "Tech Corp",
                    "current_company_size": "501-1000",
                    "current_industry": ind
                },
                "career_history": career_history,
                "education": [{
                    "institution": "IIT Bombay" if i % 5 == 0 else "Local College",
                    "degree": "B.Tech" if i % 2 == 0 else "B.E.",
                    "field_of_study": "Computer Science",
                    "start_year": 2016,
                    "end_year": 2020,
                    "grade": "8.5 CGPA",
                    "tier": "tier_1" if i % 5 == 0 else "tier_3"
                }],
                "skills": skills_list,
                "certifications": [],
                "languages": [{"language": "English", "proficiency": "professional"}],
                "redrob_signals": {
                    "profile_completeness_score": 85.0,
                    "signup_date": signup_date,
                    "last_active_date": last_active_date,
                    "open_to_work_flag": True,
                    "profile_views_received_30d": 15,
                    "applications_submitted_30d": 3,
                    "recruiter_response_rate": 0.85 if i % 3 != 0 else 0.15, # mix of active / inactive
                    "avg_response_time_hours": 8.0,
                    "skill_assessment_scores": {},
                    "connection_count": 120,
                    "endorsements_received": 15,
                    "notice_period_days": 15 if i % 4 == 0 else 45,
                    "expected_salary_range_inr_lpa": {"min": 12.0, "max": 25.0},
                    "preferred_work_mode": "hybrid",
                    "willing_to_relocate": True,
                    "github_activity_score": 60.0,
                    "search_appearance_30d": 35,
                    "saved_by_recruiters_30d": 8,
                    "interview_completion_rate": 0.95,
                    "offer_acceptance_rate": 0.8,
                    "verified_email": True,
                    "verified_phone": True,
                    "linkedin_connected": True
                }
            })
            
        with open(mock_cand_path, "w", encoding="utf-8") as f:
            json.dump(mock_candidates, f, indent=2)
            
    return mock_jd_path, mock_cand_path

def main():
    parser = argparse.ArgumentParser(description="AI Candidate Ranking System CLI")
    parser.add_argument("--jobs", type=str, help="Path to job description file (TXT/DOCX)")
    parser.add_argument("--candidates", type=str, help="Path to candidate pool file (JSON/JSONL/CSV)")
    parser.add_argument("--output", type=str, help="Path to save the top 100 ranked candidates CSV")
    args = parser.parse_args()
    
    logger.info("Initializing AI Candidate Ranking System...")
    
    # 1. Resolve paths (support CLI args, config defaults, and mock fallbacks)
    jd_path = args.jobs
    candidates_path = args.candidates
    output_path = args.output
    
    # Check if files exist at root or default paths. If not, generate mock data.
    if not jd_path:
        if os.path.exists(DEFAULT_JOBS_FILE):
            jd_path = DEFAULT_JOBS_FILE
        else:
            mock_jd, _ = generate_mock_data_if_needed()
            jd_path = mock_jd
            
    if not candidates_path:
        if os.path.exists(DEFAULT_CANDIDATES_FILE):
            candidates_path = DEFAULT_CANDIDATES_FILE
        elif os.path.exists(DEFAULT_CANDIDATES_FILE + ".gz"):
            candidates_path = DEFAULT_CANDIDATES_FILE + ".gz"
        else:
            _, mock_cand = generate_mock_data_if_needed()
            candidates_path = mock_cand
            
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "ranked_candidates.csv")
        
    logger.info(f"Loading Job Description from: {jd_path}")
    logger.info(f"Loading Candidate Pool from: {candidates_path}")
    
    # 2. Load and parse JD
    jd_text = load_job_description(jd_path)
    jd_parser = JobDescriptionParser()
    jd_profile = jd_parser.parse(jd_text)
    logger.info(f"Parsed Job: '{jd_profile['title']}' | Targets {jd_profile['min_experience']}-{jd_profile['max_experience']} years exp.")
    logger.info(f"Required Skills: {jd_profile['required_skills']}")
    
    # 3. Load candidates
    candidates = load_candidates(candidates_path)
    logger.info(f"Loaded {len(candidates)} candidate profiles.")
    
    # 4. Initialize embedding model
    embedding_engine = EmbeddingEngine()
    
    # 5. Initialize Ranker & Run ranking pipeline
    ranker = CandidateRanker(jd_profile, embedding_engine)
    ranked_candidates = ranker.rank_candidates(candidates)
    
    # 6. Generate explanations and export output
    logger.info("Generating recruiter reasoning descriptions...")
    explainer = RecruiterExplainer(jd_profile)
    
    final_output_rows = []
    breakdown_rows = []
    
    # Select top 100 or all if less than 100
    top_n = min(100, len(ranked_candidates))
    for i in range(top_n):
        cand = ranked_candidates[i]
        
        # Generate custom reasoning
        reasoning = explainer.generate_reasoning(cand)
        cand["reasoning"] = reasoning
        
        # Submission columns: candidate_id, rank, score, reasoning
        final_output_rows.append({
            "candidate_id": cand["candidate_id"],
            "rank": cand["rank"],
            "score": cand["score"],
            "reasoning": reasoning
        })
        
        # Full breakdown columns
        breakdown_rows.append({
            "candidate_id": cand["candidate_id"],
            "rank": cand["rank"],
            "final_score": cand["score"],
            "semantic_score": cand["semantic_score"],
            "skill_score": cand["skill_score"],
            "experience_score": cand["experience_score"],
            "career_score": cand["career_score"],
            "activity_score": cand["activity_score"],
            "is_honeypot": cand["is_honeypot"],
            "is_keyword_stuffer": cand["is_keyword_stuffer"],
            "short_reason": cand["short_reason"],
            "reasoning": reasoning
        })
        
    # Write ranked_candidates.csv (Submission format)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df_submission = pd.DataFrame(final_output_rows)
    df_submission.to_csv(output_path, index=False, encoding="utf-8")
    logger.info(f"Saved primary ranked candidates to: {output_path}")
    
    # Write top_10_candidates.csv
    top_10_path = os.path.join(os.path.dirname(output_path), "top_10_candidates.csv")
    df_top10 = pd.DataFrame(final_output_rows[:10])
    df_top10.to_csv(top_10_path, index=False, encoding="utf-8")
    logger.info(f"Saved top 10 candidates to: {top_10_path}")
    
    # Write scoring_breakdown.csv
    breakdown_path = os.path.join(os.path.dirname(output_path), "scoring_breakdown.csv")
    df_breakdown = pd.DataFrame(breakdown_rows)
    df_breakdown.to_csv(breakdown_path, index=False, encoding="utf-8")
    logger.info(f"Saved full scoring breakdown to: {breakdown_path}")
    
    # Format and display top 5 summaries
    logger.info("\n================= TOP 5 CANDIDATES MATCH =================\n")
    for r in ranked_candidates[:5]:
        logger.info(f"Rank {r['rank']} | ID: {r['candidate_id']} | Score: {r['score']:.4f}")
        logger.info(f"  Profile: {r['profile']['current_title']} at {r['profile']['current_company']} ({r['profile']['years_of_experience']} yrs)")
        logger.info(f"  Reasoning: {r['reasoning']}\n")
    logger.info("==========================================================\n")
    
    logger.info("Ranking run completed successfully.")

if __name__ == "__main__":
    main()
