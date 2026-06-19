import os
import sys
import tempfile
import streamlit as st
import pandas as pd
import numpy as np

# Ensure src modules are discoverable
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.data_loader import load_job_description, load_candidates
from src.jd_parser import JobDescriptionParser
from src.embeddings import EmbeddingEngine
from src.ranker import CandidateRanker
from src.explainer import RecruiterExplainer

# Page Config
st.set_page_config(
    page_title="AI Candidate Ranking Dashboard",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Styling
st.markdown("""
<style>
    /* Dark glassmorphism header */
    .main-title {
        font-family: 'Outfit', 'Inter', sans-serif;
        font-size: 2.8rem;
        font-weight: 800;
        background: linear-gradient(135deg, #6366f1 0%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    
    .subtitle {
        font-family: 'Inter', sans-serif;
        font-size: 1.1rem;
        color: #6b7280;
        margin-bottom: 2rem;
    }
    
    /* Elegant cards for details */
    .metric-card {
        background-color: #f9fafb;
        border-left: 5px solid #6366f1;
        padding: 1.2rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    
    .metric-card.honeypot {
        border-left-color: #ef4444;
        background-color: #fef2f2;
    }
    
    .metric-card.stuffer {
        border-left-color: #f59e0b;
        background-color: #fffbeb;
    }
    
    .reasoning-box {
        background-color: #eff6ff;
        border: 1px solid #bfdbfe;
        border-radius: 8px;
        padding: 1rem;
        font-size: 1rem;
        color: #1e3a8a;
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# App Title
st.markdown('<div class="main-title">AI Candidate Ranking System</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Production-quality talent intelligence ranker & explanation engine.</div>', unsafe_allow_html=True)

# Sidebar configurations
st.sidebar.image("https://img.icons8.com/clouds/100/job.png", width=80)
st.sidebar.header("Data Sources")

jd_source = st.sidebar.radio("Job Description Source", ["Upload File", "Paste Text"])
candidate_source = st.sidebar.radio("Candidates Pool Source", ["Upload File", "Use Default Pool (100k)"])

# 1. Load Job Description
jd_text = ""
if jd_source == "Upload File":
    jd_file = st.sidebar.file_uploader("Upload JD (TXT/DOCX)", type=["txt", "docx"])
    if jd_file:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(jd_file.name)[1]) as temp_jd:
            temp_jd.write(jd_file.read())
            temp_jd_path = temp_jd.name
        try:
            jd_text = load_job_description(temp_jd_path)
            os.unlink(temp_jd_path)
        except Exception as e:
            st.sidebar.error(f"Error reading JD: {e}")
else:
    jd_text = st.sidebar.text_area("Paste Job Description here:", height=200, value=(
        "Job Description: Senior AI Engineer — Founding Team\n"
        "Company: Redrob AI\n"
        "Experience Required: 5-9 years\n"
        "Location: Pune/Noida, India (Hybrid)\n"
        "Required skills: embeddings, vector databases, Pinecone, python, ndcg, nlp, ranking.\n"
        "Optional skills: fine-tuning, lora, qlora, xgboost, hr-tech, distributed systems."
    ))

# 2. Load Candidates
candidates_pool = []
candidates_loaded = False

if candidate_source == "Upload File":
    candidates_file = st.sidebar.file_uploader("Upload Candidates (JSON/JSONL/CSV)", type=["json", "jsonl", "csv"])
    if candidates_file:
        suffix = os.path.splitext(candidates_file.name)[1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_cand:
            temp_cand.write(candidates_file.read())
            temp_cand_path = temp_cand.name
        try:
            with st.spinner("Loading candidate profiles..."):
                candidates_pool = load_candidates(temp_cand_path)
                candidates_loaded = True
            os.unlink(temp_cand_path)
        except Exception as e:
            st.sidebar.error(f"Error loading candidates: {e}")
else:
    # Try default workspace path
    workspace_candidates = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "candidates.jsonl")
    if os.path.exists(workspace_candidates):
        try:
            with st.spinner("Loading default 100k candidates pool..."):
                candidates_pool = load_candidates(workspace_candidates)
                candidates_loaded = True
        except Exception as e:
            st.sidebar.error(f"Error loading default candidates: {e}")
    else:
        st.sidebar.warning("Default 100k pool not found in workspace root. Please upload a candidate pool or run main.py first to generate mock data.")

# 3. Main content tabs
tab1, tab2 = st.tabs(["📊 Candidate Rankings", "🔍 Search & Profile Deep Dive"])

with tab1:
    if candidates_loaded and jd_text:
        st.info(f"Loaded {len(candidates_pool)} candidate profiles against the Job Description.")
        
        # Run ranking button
        if st.button("🚀 Run Candidate Ranking Engine"):
            with st.spinner("Initializing models and scoring candidates..."):
                # Parse JD
                jd_parser = JobDescriptionParser()
                jd_profile = jd_parser.parse(jd_text)
                
                # Load models
                embedding_engine = EmbeddingEngine()
                
                # Ranker
                ranker = CandidateRanker(jd_profile, embedding_engine)
                ranked_candidates = ranker.rank_candidates(candidates_pool)
                
                # Generate explanations
                explainer = RecruiterExplainer(jd_profile)
                for cand in ranked_candidates[:100]:
                    cand["reasoning"] = explainer.generate_reasoning(cand)
                    
                st.session_state["ranked_results"] = ranked_candidates
                st.success("Ranking completed successfully!")
                
        # Display ranked candidates
        if "ranked_results" in st.session_state:
            results = st.session_state["ranked_results"]
            
            # Show summary metrics
            c1, c2, c3 = st.columns(3)
            c1.metric("Scanned Candidates", len(candidates_pool))
            c2.metric("Ranked recommendations", min(100, len(results)))
            
            # Count honeypots filtered in full pool (since Stage 1 filters them, let's show how many honeypots we caught)
            # Find honeypots count
            hp_count = sum(1 for c in results if c["is_honeypot"])
            # Keyword stuffers count in top 100
            stuffer_count = sum(1 for c in results[:100] if c["is_keyword_stuffer"])
            
            c3.metric("Deceptive Traps Filtered", hp_count + stuffer_count)
            
            # Create interactive table
            df_rows = []
            for c in results[:100]:
                df_rows.append({
                    "Rank": c["rank"],
                    "Candidate ID": c["candidate_id"],
                    "Name": c["profile"]["anonymized_name"],
                    "Headline": c["profile"]["headline"],
                    "Years Exp": c["profile"]["years_of_experience"],
                    "Location": c["profile"]["location"],
                    "Response Rate": f"{c['redrob_signals']['recruiter_response_rate']:.0%}",
                    "Score": c["score"]
                })
            df_display = pd.DataFrame(df_rows)
            
            st.markdown("### Top 100 Candidate Fits")
            st.dataframe(df_display, use_container_width=True)
            
            # Export CSV button
            csv_rows = []
            for c in results[:100]:
                csv_rows.append({
                    "candidate_id": c["candidate_id"],
                    "rank": c["rank"],
                    "score": c["score"],
                    "reasoning": c["reasoning"]
                })
            df_csv = pd.DataFrame(csv_rows)
            csv_data = df_csv.to_csv(index=False, encoding="utf-8")
            
            st.download_button(
                label="📥 Download Submission CSV (ranked_candidates.csv)",
                data=csv_data,
                file_name="ranked_candidates.csv",
                mime="text/csv"
            )
            
            # Scoring Breakdown chart
            st.markdown("### Top 10 Candidates - Scoring Breakdown")
            breakdown_data = []
            for c in results[:10]:
                breakdown_data.append({
                    "Candidate": f"Rank {c['rank']}: {c['profile']['anonymized_name']}",
                    "Semantic Sim (40%)": c["semantic_score"],
                    "Skill Match (25%)": c["skill_score"],
                    "Experience Rel (15%)": c["experience_score"],
                    "Career Prog (10%)": c["career_score"],
                    "Platform Signals (10%)": c["activity_score"]
                })
            df_breakdown = pd.DataFrame(breakdown_data).set_index("Candidate")
            st.bar_chart(df_breakdown, height=400)
            
    else:
        st.warning("Please upload a candidate pool (or ensure default pool is available) and configure the Job Description to start.")

with tab2:
    if "ranked_results" in st.session_state:
        results = st.session_state["ranked_results"]
        st.markdown("### Profile Deep Dive Explorer")
        
        # Selection dropdown
        candidate_options = [f"Rank {c['rank']}: {c['profile']['anonymized_name']} ({c['candidate_id']})" for c in results[:100]]
        selected_option = st.selectbox("Select Candidate to Inspect", candidate_options)
        
        # Get selected candidate
        selected_rank = int(selected_option.split(":")[0].replace("Rank", "").strip())
        c = results[selected_rank - 1]
        
        st.markdown("---")
        
        # Display Candidate Details
        col_left, col_right = st.columns([2, 1])
        
        with col_left:
            st.markdown(f"## {c['profile']['anonymized_name']}")
            st.markdown(f"#### {c['profile']['headline']}")
            
            st.markdown("##### 💼 Recruiter Reasoning Explanation")
            st.markdown(f'<div class="reasoning-box">{c["reasoning"]}</div>', unsafe_allow_html=True)
            
            # Summary
            st.markdown("##### 📝 Summary")
            st.write(c["profile"]["summary"])
            
            # Career History
            st.markdown("##### 🏢 Career History")
            for idx, job in enumerate(c["career_history"]):
                st.markdown(f"**{job['title']}** at **{job['company']}**")
                st.caption(f"{job['start_date']} to {job['end_date'] if job['end_date'] else 'Present'} ({job['duration_months']} months) | {job['industry']} ({job['company_size']})")
                st.write(job["description"])
                st.markdown("")
                
            # Education
            st.markdown("##### 🎓 Education")
            for edu in c.get("education", []):
                st.markdown(f"**{edu['degree']} in {edu['field_of_study']}**")
                st.caption(f"{edu['institution']} | {edu['start_year']}–{edu['end_year']} | Grade: {edu.get('grade')} | Tier: {edu.get('tier')}")
                
        with col_right:
            # Score details
            st.markdown("### Score Details")
            st.metric("Final Fit Score", f"{c['score']:.4f}")
            
            st.write(f"- **Semantic Similarity (40%)**: {c['semantic_score']:.4f}")
            st.write(f"- **Skill Match (25%)**: {c['skill_score']:.4f}")
            st.write(f"- **Experience Relevance (15%)**: {c['experience_score']:.4f}")
            st.write(f"- **Career Progression (10%)**: {c['career_score']:.4f}")
            st.write(f"- **Behavioral Signals (10%)**: {c['activity_score']:.4f}")
            
            # Status flags
            st.markdown("### System Flags")
            if c["is_honeypot"]:
                st.markdown(f'<div class="metric-card honeypot"><strong>🚨 Disqualified Honeypot</strong><br/>Reason: {c["honeypot_reason"]}</div>', unsafe_allow_html=True)
            elif c["is_keyword_stuffer"]:
                st.markdown('<div class="metric-card stuffer"><strong>⚠️ Keyword Stuffer</strong><br/>Candidate has non-tech title but stuffed AI skills list.</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="metric-card"><strong>✅ Valid Profile</strong><br/>No inconsistencies detected.</div>', unsafe_allow_html=True)
                
            # Skills list
            st.markdown("### Declared Skills")
            skills_df = pd.DataFrame(c["skills"])
            if not skills_df.empty:
                st.dataframe(skills_df[["name", "proficiency", "duration_months", "endorsements"]], use_container_width=True)
            else:
                st.write("No skills listed.")
                
            # Behavioral Signals
            st.markdown("### Platform Signals")
            sig = c["redrob_signals"]
            st.write(f"- **Notice Period**: {sig['notice_period_days']} days")
            st.write(f"- **Preferred Mode**: {sig['preferred_work_mode']}")
            st.write(f"- **Willing to Relocate**: {'Yes' if sig['willing_to_relocate'] else 'No'}")
            st.write(f"- **Recruiter Response Rate**: {sig['recruiter_response_rate']:.0%}")
            st.write(f"- **Avg Response Time**: {sig['avg_response_time_hours']:.1f} hours")
            st.write(f"- **GitHub Activity**: {sig['github_activity_score']}/100" if sig['github_activity_score'] >= 0 else "- **GitHub**: Not Linked")
            st.write(f"- **Last Active**: {sig['last_active_date']}")
    else:
        st.warning("Please run the ranking on Tab 1 first to explore candidate details.")
