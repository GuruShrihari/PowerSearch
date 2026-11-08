"""Embedding model and FAISS vector index for semantic search."""

from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json
import logging
import pickle
import sys
import numpy as np

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

# In PyInstaller frozen builds, sentence_transformers is bundled but its import
# can still fail due to sub-dependency issues (tokenizers native DLLs, torch
# path resolution, etc.). Catch *all* exceptions so the real error surfaces
# instead of a misleading "not installed" message.
_TRANSFORMERS_IMPORT_ERROR: Optional[BaseException] = None
try:
    from sentence_transformers import SentenceTransformer
    TRANSFORMERS_AVAILABLE = True
except Exception as _imp_err:
    TRANSFORMERS_AVAILABLE = False
    _TRANSFORMERS_IMPORT_ERROR = _imp_err
    logging.getLogger(__name__).warning(
        "sentence_transformers import failed: %s", _imp_err, exc_info=True
    )

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """Wrapper for sentence-transformer models.

    Uses 'all-MiniLM-L6-v2' by default — a small, fast model (384-dim embeddings, ~80MB).
    """

    DEFAULT_MODEL = "all-MiniLM-L6-v2"

    def __init__(self, model_name: Optional[str] = None) -> None:
        if not TRANSFORMERS_AVAILABLE:
            # Provide the *real* failure reason, not just "not installed"
            if getattr(sys, "frozen", False) and _TRANSFORMERS_IMPORT_ERROR is not None:
                raise ImportError(
                    f"sentence-transformers failed to load in frozen build: "
                    f"{_TRANSFORMERS_IMPORT_ERROR}"
                ) from _TRANSFORMERS_IMPORT_ERROR
            raise ImportError(
                "sentence-transformers not installed. "
                "Install with: pip install sentence-transformers"
            )

        self.model_name = model_name or self.DEFAULT_MODEL
        logger.info(f"Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name)
        dim = self.model.get_sentence_embedding_dimension()
        if dim is None:
            raise ValueError(
                f"Could not determine embedding dimension for model '{self.model_name}'."
            )
        self.embedding_dim = dim
        logger.info(f"Model loaded. Embedding dimension: {self.embedding_dim}")

    def encode(self, text: str) -> np.ndarray:
        """Generate embedding vector for a single text."""
        return self.model.encode(text, convert_to_numpy=True)

    def encode_batch(
        self,
        texts: List[str],
        batch_size: int = 32,
        show_progress: bool = False
    ) -> np.ndarray:
        """Generate embeddings for multiple texts in batches."""
        if not texts:
            return np.array([])

        return self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True
        )

    def get_embedding_dimension(self) -> int:
        return self.embedding_dim


class VectorIndex:
    """FAISS vector index using cosine similarity (IndexFlatIP + L2 normalization)."""

    def __init__(self, embedding_dim: int) -> None:
        if not FAISS_AVAILABLE:
            raise ImportError(
                "faiss-cpu not installed. "
                "Install with: pip install faiss-cpu"
            )

        self.embedding_dim = embedding_dim
        self.index: faiss.Index = faiss.IndexFlatIP(embedding_dim)
        self.file_paths: List[str] = []
        self.file_metadata: List[Dict] = []

        logger.info(f"Created FAISS index with dimension {embedding_dim}")

    def add(
        self,
        embeddings: np.ndarray,
        file_paths: List[str],
        metadata: Optional[List[Dict]] = None
    ) -> None:
        """Add embeddings with associated file paths and metadata."""
        if embeddings.shape[0] != len(file_paths):
            raise ValueError("Number of embeddings must match number of file paths")
        if embeddings.shape[1] != self.embedding_dim:
            raise ValueError(
                f"Embedding dimension {embeddings.shape[1]} "
                f"doesn't match index dimension {self.embedding_dim}"
            )

        embeddings = embeddings.astype(np.float32)
        faiss.normalize_L2(embeddings)
        self.index.add(embeddings)

        self.file_paths.extend(file_paths)
        self.file_metadata.extend(metadata if metadata else [{} for _ in file_paths])

        logger.info(f"Added {len(file_paths)} items to index. Total: {self.index.ntotal}")

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10
    ) -> List[Tuple[str, float, Dict]]:
        """Search for most similar items. Returns (path, similarity, metadata) tuples."""
        if self.index.ntotal == 0:
            return []

        query = query_embedding.reshape(1, -1).astype(np.float32)
        faiss.normalize_L2(query)

        k = min(top_k, self.index.ntotal)
        similarities, indices = self.index.search(query, k)

        results = []
        for similarity, idx in zip(similarities[0], indices[0]):
            if idx != -1:
                results.append((
                    self.file_paths[idx],
                    float(similarity),
                    self.file_metadata[idx],
                ))

        return results

    def save(self, save_dir: str) -> None:
        """Persist the FAISS index and metadata to disk."""
        save_path = Path(save_dir)
        save_path.mkdir(parents=True, exist_ok=True)

        faiss.write_index(self.index, str(save_path / "faiss_index.bin"))

        metadata = {
            "file_paths": [str(p) for p in self.file_paths],
            "file_metadata": self.file_metadata,
            "embedding_dim": self.embedding_dim,
        }
        with open(save_path / "metadata.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        logger.info(f"Index saved to {save_dir}")

    def load(self, save_dir: str) -> None:
        """Load a previously saved FAISS index and metadata."""
        save_path = Path(save_dir)

        index_file = save_path / "faiss_index.bin"
        if not index_file.exists():
            raise FileNotFoundError(f"Index file not found: {index_file}")
        self.index = faiss.read_index(str(index_file))

        metadata_file = save_path / "metadata.json"
        if metadata_file.exists():
            with open(metadata_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            # Legacy fallback for indexes saved before metadata.pkl removal.
            legacy_file = save_path / "metadata.pkl"
            if not legacy_file.exists():
                raise FileNotFoundError(f"Metadata file not found: {metadata_file}")
            with open(legacy_file, "rb") as f:
                data = pickle.load(f)

        self.file_paths = data["file_paths"]
        self.file_metadata = data["file_metadata"]
        self.embedding_dim = data["embedding_dim"]

        logger.info(f"Index loaded from {save_dir}. Total items: {self.index.ntotal}")

    def clear(self) -> None:
        self.index.reset()
        self.file_paths.clear()
        self.file_metadata.clear()

    def get_stats(self) -> dict:
        return {
            "total_items": self.index.ntotal,
            "embedding_dim": self.embedding_dim,
            "is_trained": self.index.is_trained
        }
