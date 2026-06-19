import os
import json
import pandas as pd

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    workspace_root = os.path.dirname(base_dir)
    
    # Try workspace root outputs first, then project local outputs
    breakdown_path = os.path.join(workspace_root, "outputs", "scoring_breakdown.csv")
    if not os.path.exists(breakdown_path):
        breakdown_path = os.path.join(base_dir, "outputs", "scoring_breakdown.csv")
        
    candidates_path = os.path.join(workspace_root, "candidates.jsonl")
    if not os.path.exists(candidates_path):
        candidates_path = os.path.join(workspace_root, "sample_candidates.json")
        if not os.path.exists(candidates_path):
            candidates_path = os.path.join(base_dir, "data", "mock_candidates.json")
            
    if not os.path.exists(breakdown_path):
        print(f"Scoring breakdown not found at {breakdown_path}. Please run ranker first.")
        return

    print(f"Reading ranked breakdowns from: {breakdown_path}")
    df_breakdown = pd.read_csv(breakdown_path)
    
    # Create dict of ranked candidate details
    ranked_details = {}
    for _, row in df_breakdown.iterrows():
        ranked_details[row['candidate_id']] = row.to_dict()
        
    print(f"Loading full profiles from: {candidates_path}")
    profiles = {}
    if candidates_path.endswith('.json'):
        with open(candidates_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            for c in data:
                profiles[c['candidate_id']] = c
    else:
        with open(candidates_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    c = json.loads(line)
                    profiles[c['candidate_id']] = c
                    
    # Compile top 100 candidates with full details
    compiled_candidates = []
    for cid in df_breakdown['candidate_id'].tolist()[:100]:
        if cid not in profiles:
            continue
        c = profiles[cid]
        b = ranked_details[cid]
        
        # Build UI candidate object
        ui_c = {
            "candidate_id": cid,
            "rank": int(b["rank"]),
            "final_score": float(b["final_score"]),
            "semantic_score": float(b["semantic_score"]),
            "skill_score": float(b["skill_score"]),
            "experience_score": float(b["experience_score"]),
            "career_score": float(b["career_score"]),
            "activity_score": float(b["activity_score"]),
            "is_honeypot": bool(b.get("is_honeypot", False)),
            "is_keyword_stuffer": bool(b.get("is_keyword_stuffer", False)),
            "name": c["profile"]["anonymized_name"],
            "headline": c["profile"]["headline"],
            "summary": c["profile"]["summary"],
            "years_exp": float(c["profile"]["years_of_experience"]),
            "location": c["profile"]["location"],
            "response_rate": float(c["redrob_signals"]["recruiter_response_rate"]),
            "avg_response_time": float(c["redrob_signals"]["avg_response_time_hours"]),
            "notice_period_days": int(c["redrob_signals"]["notice_period_days"]),
            "preferred_work_mode": c["redrob_signals"]["preferred_work_mode"],
            "willing_relocate": bool(c["redrob_signals"]["willing_to_relocate"]),
            "github_score": float(c["redrob_signals"]["github_activity_score"]),
            "last_active": c["redrob_signals"]["last_active_date"],
            "reasoning": b["reasoning"],
            "skills": [
                {
                    "name": s["name"],
                    "proficiency": s["proficiency"],
                    "duration_months": s.get("duration_months", 12)
                } for s in c.get("skills", [])
            ],
            "career": [
                {
                    "title": job["title"],
                    "company": job["company"],
                    "start": job["start_date"],
                    "end": job["end_date"],
                    "duration_months": job.get("duration_months", 12),
                    "industry": job.get("industry", ""),
                    "description": job.get("description", "")
                } for job in c.get("career_history", [])
            ]
        }
        compiled_candidates.append(ui_c)
        
    output_js_path = os.path.join(base_dir, "ui", "data.js")
    print(f"Writing javascript data source to: {output_js_path}")
    with open(output_js_path, 'w', encoding='utf-8') as out:
        out.write(f"const CANDIDATES_DATA = {json.dumps(compiled_candidates, indent=2)};\n")
    print("Done!")

if __name__ == '__main__':
    main()
