# AI Candidate Ranking System

The **AI Candidate Ranking System** is a production-quality, fast, and robust talent intelligence engine. It ranks candidate profiles against job descriptions using a two-stage hybrid scoring approach. 

This project was built to meet high-performance constraints and to identify and filter deceptive candidate profiles (such as honeypots, keyword stuffers, and job-hoppers).

---

## 1. Project Overview & Problem Statement

### Why keyword matching fails
Traditional Applicant Tracking Systems (ATS) rely on simple keyword occurrence. This results in two major failure modes:
1. **Keyword Stuffing**: Unqualified candidates copy-paste key terms (like "RAG", "embeddings", or "vector database") into their profile to rank high, despite not having any real experience.
2. **Missing Synonyms**: Expert candidates who describe their accomplishments in plain language (e.g., "built a distributed information retrieval engine") are overlooked because they didn't explicitly write the exact keyword "vector database".

### Deceptive Traps & Honeypots
This system includes explicit detectors for profile inconsistencies:
* **Honeypots**: Profiles with impossible values (e.g., 10 years of experience with LangChain, or claiming 12 years of experience at a company started 2 years ago, or expert skills with 0 duration).
* **Keyword Stuffers**: Non-technical professionals (e.g., HR Managers, Marketing Managers, graphic designers) who copy-paste advanced AI skills lists.
* **Title-Chasers**: Candidates switching companies every 1.2 years to gain quick titles (Senior $\rightarrow$ Staff $\rightarrow$ Principal) instead of shipping production value.

---

## 2. System Architecture

To rank **100,000 candidates on CPU within 5 minutes**, the system utilizes a **Two-Stage Ranking Pipeline**:

```mermaid
graph TD
    A[100,000 Candidates Pool] --> B(Stage 1: Fast Heuristic Pruning)
    B -->|Filter Honeypots & Stuffers| C[Pruned Top 2,000 Candidates]
    C --> D(Stage 2: Semantic Re-ranking)
    D -->|Sentence-Transformers Embedding| E[Compute Cosine Similarity]
    E --> F[Apply Full Hybrid Scoring]
    F --> G[Tie-break by ID Ascending]
    G --> H[Final Ranked Top 100 CSV]
```

* **Stage 1 (Retrieval & Pruning)**: Calculates a fast heuristic overlap score based on keyword match, title relevance, and experience limits. It immediately checks and disqualifies honeypots, pruning the pool to the top **2,000 candidates** in **~2 seconds**.
* **Stage 2 (Re-ranking)**: Generates sentence embeddings (using `BAAI/bge-small-en-v1.5`) *only* for the top 2,000 candidates and calculates the full weighted score. This takes **~5 seconds** and easily fits the CPU budget.

---

## 3. Hybrid Scoring Formula

Candidates are scored out of a maximum of $1.0$ using the following weighted components:

$$\text{Final Score} = 0.40 \cdot S_{\text{semantic}} + 0.25 \cdot S_{\text{skills}} + 0.15 \cdot S_{\text{experience}} + 0.10 \cdot S_{\text{career}} + 0.10 \cdot S_{\text{signals}}$$

1. **Semantic Similarity ($40\%$ weight)**: Cosine similarity between the job description embedding and candidate rich-text profile embedding.
2. **Skill Match ($25\%$ weight)**: Matches required skills (weighted $1.0$) and optional skills (weighted $0.5$), scaled by proficiency levels and duration of use.
3. **Experience Relevance ($15\%$ weight)**: Score is maximized when total experience falls within the target range (5-9 years) and is scaled by the candidate's years of AI/ML-specific experience. A severe $80\%$ penalty is applied to service-only histories.
4. **Career Progression ($10\%$ weight)**: Evaluates candidate stability (penalizes job-hopping tenure $< 1.5$ years) and checks for logical seniority level progression.
5. **Platform Signals ($10\%$ weight)**: Measures recruiter response rates, login recency, notice period, location preferences, and profile completeness.

---

## 4. Installation

Ensure you have Python 3.9+ and run:

```bash
# Clone the repository and navigate to it
cd ai-candidate-ranking-system

# Install dependencies
pip install -r requirements.txt
```

---

## 5. How to Run

### Command Line Interface (CLI)
You can run the system with the default dataset (the system automatically generates mock data if default workspace files are not found):

```bash
python main.py
```

To run with custom datasets:

```bash
python main.py --jobs data/jobs.csv --candidates data/candidates.csv --output outputs/ranked_candidates.csv
```

### Official Evaluation / Reproduction Entrypoint
To reproduce the hackathon results from the repository root:

```bash
python rank.py --candidates ./candidates.jsonl --out ./outputs/ranked_candidates.csv
```

### Streamlit Dashboard
To run the interactive recruitment dashboard:

```bash
streamlit run app.py
```

The dashboard allows recruiters to:
1. Upload/paste a job description.
2. Upload candidates file or use the workspace pool.
3. Inspect top candidate matches, visual scoring breakdowns, and custom factual reasoning.
4. Export the ranked list.

---

## 6. Output Formats

Three files are saved to the `outputs/` folder:
1. **`ranked_candidates.csv`**: Contains the top 100 ranked candidates. Schema:
   `candidate_id,rank,score,reasoning`
2. **`top_10_candidates.csv`**: The top 10 recommended candidate IDs and scores.
3. **`scoring_breakdown.csv`**: Detailed score components for further audits.

---

## 7. Future Improvements
1. **Fine-Tuning Local Models**: Fine-tune a custom sentence-transformer model (e.g. using triplet loss on historical recruiter selections).
2. **Learning-To-Rank (LTR)**: Train an XGBoost Ranker using the components as features against historical hire data.
3. **LLM Re-ranking**: Use a very small quantised local LLM (e.g. LLaMA-3-8B-Instruct via llama.cpp) to re-rank the top 50 candidates for final semantic verification.
