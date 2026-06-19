import re
from typing import Dict, Any, List, Set

class JobDescriptionParser:
    """Parses raw job description texts into structured profiles."""
    
    def __init__(self):
        # Predefined dictionaries for skill classification
        self.skills_db = {
            "required": {
                "embeddings", "sentence-transformers", "openai embeddings", "bge", "e5", 
                "vector databases", "vector search", "pinecone", "weaviate", "qdrant", 
                "milvus", "opensearch", "elasticsearch", "faiss", "hybrid search",
                "python",
                "evaluation frameworks", "ndcg", "mrr", "map", "ranking evaluation", 
                "ab testing", "offline-to-online correlation", "information retrieval", 
                "search", "ranking", "recommendation systems", "nlp", "natural language processing"
            },
            "optional": {
                "llm fine-tuning", "lora", "qlora", "peft",
                "learning-to-rank", "xgboost", "neural ranking",
                "hr-tech", "recruiting tech", "marketplace", "talent intelligence",
                "distributed systems", "inference optimization", "large-scale inference",
                "open-source", "github contributions"
            },
            "disallowed": {
                "computer vision", "speech recognition", "robotics", "cv", "audio", "image classification",
                "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini", "wipro technologies", 
                "langchain tutorials", "langchain enthusiast"
            }
        }

    def parse(self, jd_text: str) -> Dict[str, Any]:
        """Parses the job description and extracts structured details."""
        if not jd_text:
            return self._empty_profile()
            
        jd_clean = jd_text.lower()
        
        # 1. Title Extraction
        title = "Senior AI Engineer"
        title_match = re.search(r"(?:job description|role|position|title)\s*:\s*([^\n\r]+)", jd_text, re.IGNORECASE)
        if title_match:
            title = title_match.group(1).strip()
        else:
            # Fallback title search in first few lines
            lines = [l.strip() for l in jd_text.split("\n") if l.strip()]
            if lines:
                title = lines[0].replace("Job Description:", "").replace("Title:", "").strip()
                
        # 2. Seniority & Experience Extraction
        min_exp = 5.0
        max_exp = 9.0
        # Search for patterns like "5-9 years", "5 to 9 years", "5–9 years"
        exp_match = re.search(r"(\d+)\s*[-–to\s]+\s*(\d+)\s*years", jd_clean)
        if exp_match:
            min_exp = float(exp_match.group(1))
            max_exp = float(exp_match.group(2))
        else:
            single_exp = re.search(r"(\d+)\s*\+\s*years", jd_clean)
            if single_exp:
                min_exp = float(single_exp.group(1))
                max_exp = min_exp + 4.0 # default window
                
        # 3. Skills Extraction
        matched_required = []
        matched_optional = []
        
        # Scan for required skills
        for s in self.skills_db["required"]:
            if s in jd_clean or re.search(r'\b' + re.escape(s) + r'\b', jd_clean):
                matched_required.append(s)
                
        # Scan for optional/desired skills
        for s in self.skills_db["optional"]:
            if s in jd_clean or re.search(r'\b' + re.escape(s) + r'\b', jd_clean):
                matched_optional.append(s)
                
        # 4. Location & Relocation Extraction
        locations = []
        for loc in ("pune", "noida", "hyderabad", "mumbai", "bangalore", "bengaluru", "delhi ncr", "delhi"):
            if loc in jd_clean:
                locations.append(loc.replace("bengaluru", "bangalore"))
        locations = list(set(locations))
        
        is_hybrid = "hybrid" in jd_clean
        is_remote = "remote" in jd_clean and "no remote" not in jd_clean
        
        # 5. Extract Responsibilities/Domain
        responsibilities = []
        resp_section = re.search(r"(?:doing|responsibilities|role|mandate|tasks)(.*?)(?:\n\n|\n[A-Z]|$)", jd_text, re.DOTALL | re.IGNORECASE)
        if resp_section:
            responsibilities = [r.strip("-* ").strip() for r in resp_section.group(1).split("\n") if len(r.strip()) > 10]
            
        profile = {
            "title": title,
            "min_experience": min_exp,
            "max_experience": max_exp,
            "required_skills": matched_required if matched_required else ["python", "embeddings", "vector search", "ranking"],
            "optional_skills": matched_optional if matched_optional else ["fine-tuning", "learning-to-rank"],
            "locations": locations if locations else ["pune", "noida"],
            "preferred_work_mode": "hybrid" if is_hybrid else ("remote" if is_remote else "flexible"),
            "responsibilities": responsibilities[:5],
            "raw_text": jd_text
        }
        return profile
        
    def _empty_profile(self) -> Dict[str, Any]:
        return {
            "title": "Senior AI Engineer",
            "min_experience": 5.0,
            "max_experience": 9.0,
            "required_skills": ["python", "embeddings", "vector search", "ranking"],
            "optional_skills": ["fine-tuning", "learning-to-rank"],
            "locations": ["pune", "noida"],
            "preferred_work_mode": "hybrid",
            "responsibilities": [],
            "raw_text": ""
        }
