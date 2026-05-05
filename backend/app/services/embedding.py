from __future__ import annotations

from typing import Iterable
from PIL import Image

from sentence_transformers import SentenceTransformer

from ..config import Settings

import threading
import logging
from functools import lru_cache

class EmbeddingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None
        self._loading = False
        self._logger = logging.getLogger(__name__)
        self._logger.info("Embedding service initialized – hashed fallback active.")
        
        # Start loading in a separate thread that doesn't block anything
        thread = threading.Thread(target=self._load_model_async, daemon=True)
        thread.start()

    def _load_model_async(self):
        try:
            self._logger.info("Background: Starting CLIP model load...")
            model = SentenceTransformer('clip-ViT-B-32', device='cpu')
            model.max_seq_length = 77
            self._model = model
            self._logger.info("Background: CLIP model ready.")
        except Exception as e:
            self._logger.warning(f"Background: CLIP load failed ({e}). System will continue with Hashed Mode.")

    @property
    def model(self):
        """Return the CLIP model if it has finished loading, otherwise ``None``.
        This property does **not** block – callers should check ``is_model_ready``
        if they need to ensure the model is available.
        """
        return self._model

    def is_model_ready(self) -> bool:
        """Convenient helper used by callers to know whether the heavy model is loaded.
        Returns ``True`` when ``self._model`` is not ``None``.
        """
        return self._model is not None

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        import re
        from ..utils.text import hashed_embedding
        
        items = list(texts)
        if not items:
            return []
            
        model = self.model
        if not model:
            return [hashed_embedding(text, dimensions=512) for text in items]
            
        safe_texts = tuple(
            re.sub(r'\s+', ' ', re.sub(r'[^A-Za-z0-9\s.,?!-]', ' ', text)).strip()[:200]
            for text in items
        )
        
        try:
            # Use cached wrapper if this exact tuple was seen before
            embeddings = self._cached_embed(safe_texts)
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            self._logger.error(f"Encoding error: {e}. Using hashed fallback.")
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
