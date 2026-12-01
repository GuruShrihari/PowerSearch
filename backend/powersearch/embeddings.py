"""Embedding model and FAISS vector index for semantic search.

Embeddings are produced by ONNX Runtime using a Hugging Face tokenizer. All
heavy dependencies are imported lazily so that importing the FastAPI server
does not pay the cost of loading the inference runtime, tokenizer, or FAISS.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import json
import logging
import pickle
import numpy as np

logger = logging.getLogger(__name__)

#: Short model names are resolved against the sentence-transformers org.
DEFAULT_ORG = "sentence-transformers"


def _resolve_repo_id(model_name: str) -> str:
    """Return a full Hugging Face repo id for a short or full model name."""
    return model_name if "/" in model_name else f"{DEFAULT_ORG}/{model_name}"


def _download_required(repo_id: str, filename: str) -> str:
    """Resolve a model file, preferring the local cache for offline startup.

    ``local_files_only=True`` avoids a network round-trip (and the associated
    startup delay) when the file is already cached. Only a cache miss triggers
    a normal download.
    """
    from huggingface_hub import hf_hub_download

    try:
        return hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            local_files_only=True,
        )
    except Exception as local_error:
        logger.info(
            "Model file %s/%s not cached locally (%s); downloading...",
            repo_id,
            filename,
            local_error,
        )
        try:
            return hf_hub_download(repo_id=repo_id, filename=filename)
        except Exception as download_error:
            raise RuntimeError(
                f"Could not resolve '{filename}' for model '{repo_id}'. "
                "Connect to the internet once to cache the model, then "
                "PowerSearch will run fully offline."
            ) from download_error


def _download_optional_json(repo_id: str, filename: str) -> Optional[dict]:
    """Read an optional JSON config file from the model repository.

    Missing files are expected (not every model repo ships every config), so
    failures are swallowed after logging at debug level.
    """
    try:
        path = _download_required(repo_id, filename)
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else None
    except Exception as error:
        logger.debug("Optional config %s/%s unavailable: %s", repo_id, filename, error)
        return None


class EmbeddingModel:
    """Sentence-embedding model backed by ONNX Runtime.

    Uses ``all-MiniLM-L6-v2`` by default — a small, fast model producing
    384-dimensional embeddings. The public API mirrors the previous
    sentence-transformers wrapper so callers remain unchanged.
    """

    DEFAULT_MODEL = "all-MiniLM-L6-v2"

    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model_name = model_name or self.DEFAULT_MODEL
        self.repo_id = _resolve_repo_id(self.model_name)
        logger.info("Loading embedding model: %s", self.repo_id)

        tokenizer_path = _download_required(self.repo_id, "tokenizer.json")
        onnx_path = _download_required(self.repo_id, "onnx/model.onnx")
        self.max_length = self._resolve_max_length()

        # Imported here rather than at module scope: tokenizers and onnxruntime
        # are the two most expensive imports in the backend.
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(tokenizer_path)
        tokenizer.enable_truncation(max_length=self.max_length)
        tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        self._tokenizer = tokenizer

        import onnxruntime as ort

        self._session = ort.InferenceSession(
            onnx_path,
            providers=["CPUExecutionProvider"],
        )

        self.embedding_dim = self._detect_embedding_dim()
        logger.info(
            "Model loaded. Embedding dimension: %s (max length: %s)",
            self.embedding_dim,
            self.max_length,
        )

    def _resolve_max_length(self) -> int:
        """Determine the tokenizer truncation limit for this model."""
        # sentence-transformers stores its preferred limit here (usually 256
        # for MiniLM and 384 for MPNet).
        sentence_config = _download_optional_json(
            self.repo_id, "sentence_bert_config.json"
        )
        if sentence_config:
            max_seq_length = sentence_config.get("max_seq_length")
            if isinstance(max_seq_length, int) and max_seq_length > 0:
                return max_seq_length

        model_config = _download_optional_json(self.repo_id, "config.json")
        if model_config:
            max_position_embeddings = model_config.get("max_position_embeddings")
            if (
                isinstance(max_position_embeddings, int)
                and max_position_embeddings > 0
            ):
                # The position-embedding limit includes special tokens; cap it
                # so we never pad/truncate beyond what the model expects.
                return min(max_position_embeddings, 512)

        # Fallback based on the two supported model families.
        default_length = 384 if "mpnet-base" in self.repo_id else 256
        return default_length

    def _detect_embedding_dim(self) -> int:
        """Read the hidden size from the ONNX output shape."""
        output_shape = self._session.get_outputs()[0].shape
        if output_shape:
            candidate = output_shape[-1]
            if isinstance(candidate, int) and candidate > 0:
                return candidate

        # Dynamic output shapes cannot be introspected statically; encode a
        # tiny input instead to measure the dimension.
        probe = self.encode_batch(["dimension probe"])
        if probe.ndim != 2 or probe.shape[1] <= 0:
            raise ValueError(
                f"Could not determine embedding dimension for model "
                f"'{self.model_name}'."
            )
        return int(probe.shape[1])

    @staticmethod
    def _pool_and_normalize(
        token_embeddings: np.ndarray,
        attention_mask: np.ndarray,
    ) -> np.ndarray:
        """Apply SentenceTransformer mean pooling and L2 normalization.

        Mean pooling uses the attention mask so padding tokens never
        contribute to the sentence vector.
        """
        token_embeddings = np.asarray(token_embeddings, dtype=np.float32)
        mask = np.asarray(attention_mask, dtype=np.float32)
        expanded_mask = np.expand_dims(mask, axis=-1)

        summed = np.sum(token_embeddings * expanded_mask, axis=1)
        counts = np.maximum(np.sum(mask, axis=1, keepdims=True), 1e-9)
        pooled = summed / counts

        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.maximum(norms, 1e-12)).astype(np.float32)

    def _run_batch(self, texts: List[str]) -> np.ndarray:
        encodings = self._tokenizer.encode_batch(texts)
        input_ids = np.asarray(
            [encoding.ids for encoding in encodings], dtype=np.int64
        )
        attention_mask = np.asarray(
            [encoding.attention_mask for encoding in encodings], dtype=np.int64
        )

        inputs = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }

        # MPNet's exported graph does not accept token_type_ids.
        input_names = {item.name for item in self._session.get_inputs()}
        if "token_type_ids" in input_names:
            inputs["token_type_ids"] = np.zeros_like(input_ids)

        outputs = self._session.run(None, inputs)
        token_embeddings = outputs[0]
        return self._pool_and_normalize(token_embeddings, attention_mask)

    def encode(self, text: str) -> np.ndarray:
        """Generate an embedding vector for a single text."""
        return self.encode_batch([text])[0]

    def encode_batch(
        self,
        texts: List[str],
        batch_size: int = 32,
        show_progress: bool = False,
    ) -> np.ndarray:
        """Generate embeddings for multiple texts in batches."""
        if not texts:
            return np.array([])

        # ``show_progress`` is retained for API compatibility. ONNX inference
        # is fast enough that progress reporting is not worth the complexity.
        _ = show_progress

        batch_embeddings = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]
            batch_embeddings.append(self._run_batch(batch))

        return np.vstack(batch_embeddings).astype(np.float32)

    def get_embedding_dimension(self) -> int:
        return self.embedding_dim


class VectorIndex:
    """FAISS vector index using cosine similarity (IndexFlatIP + L2 normalization)."""

    def __init__(self, embedding_dim: int) -> None:
        try:
            import faiss
        except ImportError as error:
            raise ImportError(
                "faiss-cpu not installed. "
                "Install with: pip install faiss-cpu"
            ) from error

        self._faiss = faiss
        self.embedding_dim = embedding_dim
        self.index: Any = faiss.IndexFlatIP(embedding_dim)
        self.file_paths: List[str] = []
        self.file_metadata: List[Dict] = []

        logger.info("Created FAISS index with dimension %s", embedding_dim)

    def add(
        self,
        embeddings: np.ndarray,
        file_paths: List[str],
        metadata: Optional[List[Dict]] = None,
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
        self._faiss.normalize_L2(embeddings)
        self.index.add(embeddings)

        self.file_paths.extend(file_paths)
        self.file_metadata.extend(metadata if metadata else [{} for _ in file_paths])

        logger.info("Added %s items to index. Total: %s", len(file_paths), self.index.ntotal)

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
    ) -> List[Tuple[str, float, Dict]]:
        """Search for most similar items. Returns (path, similarity, metadata)."""
        if self.index.ntotal == 0:
            return []

        query = query_embedding.reshape(1, -1).astype(np.float32)
        self._faiss.normalize_L2(query)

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

        self._faiss.write_index(self.index, str(save_path / "faiss_index.bin"))

        metadata = {
            "file_paths": [str(p) for p in self.file_paths],
            "file_metadata": self.file_metadata,
            "embedding_dim": self.embedding_dim,
        }
        with open(save_path / "metadata.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

        logger.info("Index saved to %s", save_dir)

    def load(self, save_dir: str) -> None:
        """Load a previously saved FAISS index and metadata."""
        save_path = Path(save_dir)

        index_file = save_path / "faiss_index.bin"
        if not index_file.exists():
            raise FileNotFoundError(f"Index file not found: {index_file}")
        self.index = self._faiss.read_index(str(index_file))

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

        logger.info("Index loaded from %s. Total items: %s", save_dir, self.index.ntotal)

    def clear(self) -> None:
        self.index.reset()
        self.file_paths.clear()
        self.file_metadata.clear()

    def get_stats(self) -> dict:
        return {
            "total_items": self.index.ntotal,
            "embedding_dim": self.embedding_dim,
            "is_trained": self.index.is_trained,
        }
