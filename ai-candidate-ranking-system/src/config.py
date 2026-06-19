import os

# Project Directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
SRC_DIR = os.path.join(BASE_DIR, "src")

# Create directories if they don't exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Default Input Paths
DEFAULT_JOBS_FILE = os.path.join(os.path.dirname(BASE_DIR), "job_description.txt") # Fallback to workspace root JD
DEFAULT_CANDIDATES_FILE = os.path.join(os.path.dirname(BASE_DIR), "candidates.jsonl") # Fallback to workspace root pool

# Scoring Weights
# Final Score = 40% semantic + 25% skill + 15% experience + 10% career + 10% signals
WEIGHT_SEMANTIC = 0.40
WEIGHT_SKILLS = 0.25
WEIGHT_EXPERIENCE = 0.15
WEIGHT_CAREER = 0.10
WEIGHT_SIGNALS = 0.10

# AI Embeddings Model
EMBEDDING_MODEL_PRIMARY = "BAAI/bge-small-en-v1.5"
EMBEDDING_MODEL_FALLBACK = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_CACHE_DIR = os.path.join(BASE_DIR, "models")

# Stage 1 Retrieval/Pruning Count
STAGE1_PRUNE_LIMIT = 2000

# Targeted Profile Settings
MIN_TARGET_EXPERIENCE = 5.0
MAX_TARGET_EXPERIENCE = 9.0
IDEAL_MIN_EXPERIENCE = 6.0
IDEAL_MAX_EXPERIENCE = 8.0

# Trap Lists & Filters
SERVICE_COMPANIES = {
    "tcs", "tata consultancy services", "infosys", "wipro", "accenture", 
    "cognizant", "capgemini", "tech mahindra", "hcl", "mphasis", "l&t", 
    "lnt", "cognizant technology solutions", "wipro technologies", "infosys technologies"
}

NON_TECH_TITLES = {
    "marketing", "sales", "hr", "human resources", "recruiter", "accountant", 
    "finance", "content writer", "graphic designer", "mechanical engineer", 
    "civil engineer", "operations manager", "customer support", "telecaller",
    "business development", "social media", "copywriter", "office assistant"
}

# Date constraints (Assuming current evaluation timestamp is mid-2026)
CURRENT_DATE_STR = "2026-06-19"

# Maximum valid experience duration (months) for modern LLM tools
MAX_TECH_AGE_MONTHS = {
    "langchain": 42,
    "chatgpt": 42,
    "llama": 36,
    "rag": 48,
    "generative ai": 60,
    "fine-tuning llms": 60,
    "vector search": 80,
    "pinecone": 80,
    "weaviate": 80,
    "qdrant": 80,
    "milvus": 80,
    "faiss": 80
}
