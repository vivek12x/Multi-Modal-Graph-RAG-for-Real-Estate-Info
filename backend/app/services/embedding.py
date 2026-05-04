from __future__ import annotations

from typing import Iterable
from PIL import Image

from sentence_transformers import SentenceTransformer

from ..config import Settings

import threading

class EmbeddingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None
        self._loading = False
        print("Embedding service initialized. Hashed Fallback is active (Zero Blocking).")
        
        # Start loading in a separate thread that doesn't block anything
        thread = threading.Thread(target=self._load_model_async, daemon=True)
        thread.start()

    def _load_model_async(self):
        try:
            print("Background: Starting CLIP model load...")
            model = SentenceTransformer('clip-ViT-B-32', device='cpu')
            model.max_seq_length = 77
            self._model = model
            print("Background: CLIP model ready.")
        except Exception as e:
            print(f"Background: CLIP load failed ({e}). System will continue with Hashed Mode.")

    @property
    def model(self):
        # Simply returns the model if ready, otherwise None. No waiting!
        return self._model

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        import re
        from ..utils.text import hashed_embedding
        
        items = list(texts)
        if not items:
            return []
            
        model = self.model
        if not model:
            return [hashed_embedding(text, dimensions=512) for text in items]
            
        safe_texts = []
        for text in items:
            clean_text = re.sub(r'[^A-Za-z0-9\s.,?!-]', ' ', text)
            clean_text = re.sub(r'\s+', ' ', clean_text).strip()
            safe_texts.append(clean_text[:200])
        
        try:
            embeddings = model.encode(safe_texts, convert_to_tensor=False)
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            print(f"Encoding error: {e}. Using hashed fallback.")
            return [hashed_embedding(text, dimensions=512) for text in items]

    def embed_query(self, text: str) -> list[float]:
        embeddings = self.embed_texts([text])
        return embeddings[0] if embeddings else [0.0] * 512

    def embed_image(self, image_path: str) -> list[float]:
        from ..utils.text import hashed_embedding
        from pathlib import Path
        
        model = self.model
        if not model:
            return hashed_embedding(Path(image_path).name, dimensions=512)
            
        try:
            image = Image.open(image_path)
            embedding = model.encode(image, convert_to_tensor=False)
            return embedding.tolist()
        except Exception as e:
            print(f"Image encoding error: {e}")
            return hashed_embedding(Path(image_path).name, dimensions=512)
