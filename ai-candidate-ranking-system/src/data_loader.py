import json
import gzip
import csv
import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
from typing import List, Dict, Any, Union

def read_docx(file_path: str) -> str:
    """Reads DOCX file using built-in zipfile and XML parser (no python-docx dependency needed)."""
    try:
        with zipfile.ZipFile(file_path) as z:
            xml_content = z.read('word/document.xml')
            root = ET.fromstring(xml_content)
            
            # Namespace map
            ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            
            paragraphs = []
            for p in root.findall('.//w:p', ns):
                p_text = []
                for r in p.findall('.//w:r', ns):
                    for t in r.findall('.//w:t', ns):
                        if t.text:
                            p_text.append(t.text)
                paragraphs.append("".join(p_text))
            return "\n".join(paragraphs)
    except Exception as e:
        raise OSError(f"Failed to read DOCX file {file_path}: {e}")

def load_job_description(file_path: str) -> str:
    """Loads job description text from TXT, DOCX, CSV, or JSON."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Job description file not found at: {file_path}")
        
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == ".docx":
        return read_docx(file_path)
    elif ext in (".txt", ".md"):
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    elif ext == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                # Try to extract common fields
                for key in ("description", "job_description", "text", "jd", "requirements"):
                    if key in data:
                        return str(data[key])
                return json.dumps(data)
            return str(data)
    elif ext == ".csv":
        df = pd.read_csv(file_path)
        if not df.empty:
            # Map first cell of first text column or search for jd-like columns
            for col in df.columns:
                if any(k in col.lower() for k in ("description", "jd", "text", "requirements")):
                    return str(df[col].iloc[0])
            return str(df.iloc[0, 0])
    
    # Fallback
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def detect_columns(columns: List[str]) -> Dict[str, str]:
    """Dynamically map CSV/DataFrame column names to standard keys."""
    mapping = {}
    
    id_patterns = {"candidate_id", "candidateid", "id", "cid", "uid", "user_id"}
    title_patterns = {"current_title", "title", "headline", "job_title", "role"}
    skills_patterns = {"skills", "skill_set", "skills_list", "key_skills", "technologies"}
    exp_patterns = {"years_of_experience", "experience", "exp", "total_experience", "exp_years", "work_experience"}
    edu_patterns = {"education", "degree", "qualification", "university", "college"}
    career_patterns = {"career_history", "work_history", "experience_history", "previous_jobs", "jobs"}
    cert_patterns = {"certifications", "certs", "courses"}
    signals_patterns = {"redrob_signals", "signals", "activity", "platform_signals", "behavioral_signals"}
    
    for col in columns:
        col_lower = col.lower().strip()
        if col_lower in id_patterns:
            mapping["candidate_id"] = col
        elif any(p == col_lower or p in col_lower for p in title_patterns) and "current_title" not in mapping:
            mapping["current_title"] = col
        elif any(p in col_lower for p in skills_patterns) and "skills" not in mapping:
            mapping["skills"] = col
        elif any(p in col_lower for p in exp_patterns) and "years_of_experience" not in mapping:
            mapping["years_of_experience"] = col
        elif any(p in col_lower for p in edu_patterns) and "education" not in mapping:
            mapping["education"] = col
        elif any(p in col_lower for p in career_patterns) and "career_history" not in mapping:
            mapping["career_history"] = col
        elif any(p in col_lower for p in cert_patterns) and "certifications" not in mapping:
            mapping["certifications"] = col
        elif any(p in col_lower for p in signals_patterns) and "redrob_signals" not in mapping:
            mapping["redrob_signals"] = col
            
    # Fallback heuristics for crucial fields
    if "candidate_id" not in mapping and columns:
        mapping["candidate_id"] = columns[0] # assume first column is ID
        
    return mapping

def load_candidates_from_csv(file_path: str) -> List[Dict[str, Any]]:
    """Loads candidates from CSV, mapping columns flexibly to match candidate schema."""
    df = pd.read_csv(file_path)
    col_mapping = detect_columns(df.columns.tolist())
    
    candidates = []
    for _, row in df.iterrows():
        # Parse fields with fallbacks
        candidate_id = str(row[col_mapping["candidate_id"]]) if "candidate_id" in col_mapping else f"CAND_{len(candidates)+1:07d}"
        
        # Build standard schema structure
        profile = {
            "anonymized_name": row.get("anonymized_name", row.get("name", "Anonymized Candidate")),
            "headline": str(row[col_mapping["current_title"]]) if "current_title" in col_mapping else "",
            "summary": str(row.get("summary", "")),
            "location": str(row.get("location", "Unknown")),
            "country": str(row.get("country", "India")),
            "years_of_experience": float(row[col_mapping["years_of_experience"]]) if "years_of_experience" in col_mapping else 0.0,
            "current_title": str(row[col_mapping["current_title"]]) if "current_title" in col_mapping else "",
            "current_company": str(row.get("current_company", "Unknown")),
            "current_company_size": str(row.get("current_company_size", "11-50")),
            "current_industry": str(row.get("current_industry", "Technology"))
        }
        
        # Skills parsing: can be comma-separated string, JSON string, or list
        skills_raw = row.get(col_mapping.get("skills", ""), [])
        skills = []
        if isinstance(skills_raw, str):
            if skills_raw.strip().startswith("["):
                try:
                    skills = json.loads(skills_raw)
                except:
                    skills = [{"name": s.strip(), "proficiency": "intermediate", "endorsements": 0, "duration_months": 12} for s in skills_raw.split(",")]
            else:
                skills = [{"name": s.strip(), "proficiency": "intermediate", "endorsements": 0, "duration_months": 12} for s in skills_raw.split(",") if s.strip()]
        elif isinstance(skills_raw, list):
            skills = skills_raw
            
        # Career History parsing
        career_raw = row.get(col_mapping.get("career_history", ""), [])
        career_history = []
        if isinstance(career_raw, str) and career_raw.strip().startswith("["):
            try:
                career_history = json.loads(career_raw)
            except:
                pass
        elif isinstance(career_raw, list):
            career_history = career_raw
        else:
            # Fallback mock career record from profile title
            career_history = [{
                "company": profile["current_company"],
                "title": profile["current_title"],
                "start_date": "2022-01-01",
                "end_date": None,
                "duration_months": int(profile["years_of_experience"] * 12),
                "is_current": True,
                "industry": profile["current_industry"],
                "company_size": profile["current_company_size"],
                "description": profile["summary"]
            }]
            
        # Education parsing
        edu_raw = row.get(col_mapping.get("education", ""), [])
        education = []
        if isinstance(edu_raw, str) and edu_raw.strip().startswith("["):
            try:
                education = json.loads(edu_raw)
            except:
                pass
        elif isinstance(edu_raw, list):
            education = edu_raw
            
        # Signals parsing
        signals_raw = row.get(col_mapping.get("redrob_signals", ""), {})
        redrob_signals = {}
        if isinstance(signals_raw, str) and signals_raw.strip().startswith("{"):
            try:
                redrob_signals = json.loads(signals_raw)
            except:
                pass
        elif isinstance(signals_raw, dict):
            redrob_signals = signals_raw
            
        # Ensure crucial default signals exist
        default_signals = {
            "profile_completeness_score": 80.0,
            "signup_date": "2024-01-01",
            "last_active_date": "2026-06-01",
            "open_to_work_flag": True,
            "profile_views_received_30d": 10,
            "applications_submitted_30d": 5,
            "recruiter_response_rate": 0.8,
            "avg_response_time_hours": 12.0,
            "skill_assessment_scores": {},
            "connection_count": 100,
            "endorsements_received": 10,
            "notice_period_days": 30,
            "expected_salary_range_inr_lpa": {"min": 10.0, "max": 20.0},
            "preferred_work_mode": "hybrid",
            "willing_to_relocate": True,
            "github_activity_score": 50.0,
            "search_appearance_30d": 20,
            "saved_by_recruiters_30d": 5,
            "interview_completion_rate": 0.9,
            "offer_acceptance_rate": 0.8,
            "verified_email": True,
            "verified_phone": True,
            "linkedin_connected": True
        }
        for k, v in default_signals.items():
            if k not in redrob_signals:
                redrob_signals[k] = v
                
        # Certifications
        cert_raw = row.get(col_mapping.get("certifications", ""), [])
        certifications = []
        if isinstance(cert_raw, str) and cert_raw.strip().startswith("["):
            try:
                certifications = json.loads(cert_raw)
            except:
                pass
        elif isinstance(cert_raw, list):
            certifications = cert_raw
            
        candidates.append({
            "candidate_id": candidate_id,
            "profile": profile,
            "career_history": career_history,
            "education": education,
            "skills": skills,
            "certifications": certifications,
            "languages": [],
            "redrob_signals": redrob_signals
        })
        
    return candidates

def load_candidates(file_path: str) -> List[Dict[str, Any]]:
    """Loads candidates pool from JSONL, GZipped JSONL, JSON, or CSV."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Candidates file not found at: {file_path}")
        
    ext = os.path.splitext(file_path)[1].lower()
    
    # Handle CSV
    if ext == ".csv":
        return load_candidates_from_csv(file_path)
        
    # Handle JSON
    if ext == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and "candidates" in data:
                return data["candidates"]
            return [data]
            
    # Handle JSONL / JSONL.GZ
    candidates = []
    
    if file_path.endswith(".gz"):
        opener = gzip.open(file_path, "rt", encoding="utf-8")
    else:
        opener = open(file_path, "r", encoding="utf-8")
        
    with opener as f:
        for line in f:
            if line.strip():
                try:
                    candidates.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
                    
    return candidates
