import os
import logging
from typing import List, Union
import numpy as np
from sentence_transformers import SentenceTransformer
from src.config import EMBEDDING_MODEL_PRIMARY, EMBEDDING_MODEL_FALLBACK, MODEL_CACHE_DIR

logger = logging.getLogger(__name__)

class EmbeddingEngine:
    """Manages the SentenceTransformer model for generating text embeddings offline."""
    
    def __init__(self, model_name: str = EMBEDDING_MODEL_PRIMARY):
        self.model_name = model_name
        self.local_model_path = os.path.join(MODEL_CACHE_DIR, model_name.replace("/", "_"))
        self.model = None
        self._load_model()
        
    def _load_model(self):
        """Loads the embedding model from the local cache folder or downloads it if missing."""
        os.makedirs(MODEL_CACHE_DIR, exist_ok=True)
        
        # Check if local path exists
        if os.path.exists(self.local_model_path):
            try:
                logger.info(f"Loading embedding model from local cache: {self.local_model_path}")
                self.model = SentenceTransformer(self.local_model_path)
                return
            except Exception as e:
                logger.warning(f"Failed to load model from local path {self.local_model_path}: {e}. Retrying download...")
                
        # Download and save locally
        try:
            logger.info(f"Downloading model {self.model_name} from Hugging Face...")
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Saving model to local cache: {self.local_model_path}")
            self.model.save(self.local_model_path)
        except Exception as e:
            logger.warning(f"Failed to load primary model {self.model_name}: {e}. Trying fallback model...")
            fallback_path = os.path.join(MODEL_CACHE_DIR, EMBEDDING_MODEL_FALLBACK.replace("/", "_"))
            if os.path.exists(fallback_path):
                logger.info(f"Loading fallback model from local cache: {fallback_path}")
                self.model = SentenceTransformer(fallback_path)
            else:
                logger.info(f"Downloading fallback model {EMBEDDING_MODEL_FALLBACK}...")
                self.model = SentenceTransformer(EMBEDDING_MODEL_FALLBACK)
                self.model.save(fallback_path)
                
    def get_embedding(self, text: str) -> np.ndarray:
        """Generates embedding for a single text string."""
        if not text:
            text = "empty"
        return self.model.encode(text, convert_to_numpy=True, show_progress_bar=False)
        
    def get_embeddings(self, texts: List[str], batch_size: int = 64) -> np.ndarray:
        """Generates embeddings for a list of text strings in batches."""
        if not texts:
            return np.array([])
        # Clean any None/empty values in texts list
        cleaned_texts = [t if t and t.strip() else "empty" for t in texts]
        return self.model.encode(
            cleaned_texts, 
            batch_size=batch_size, 
            convert_to_numpy=True, 
            show_progress_bar=False
        )
