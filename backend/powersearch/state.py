"""Application state manager for PowerSearch.

Holds in-memory singletons for the embedding model, vector index,
and indexing status. Provides methods to initialize, update, and
query the application state.
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
import threading

from powersearch.config import AppConfig
from powersearch.core.scanner import FileScanner, FileInfo
from powersearch.core.extractor import TextExtractor
from powersearch.core.embeddings import EmbeddingModel, VectorIndex
from powersearch.core.analysis import DuplicateDetector, DuplicateGroup

logger = logging.getLogger(__name__)


class IndexingStatus:
    """Tracks the current indexing operation's progress."""

    def __init__(self) -> None:
        self.is_indexing: bool = False
        self.current_folder: str = ""
        self.total_files: int = 0
        self.processed_files: int = 0
        self.phase: str = "idle"  # idle | scanning | extracting | embedding | complete | error
        self.error_message: str = ""
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "is_indexing": self.is_indexing,
            "current_folder": self.current_folder,
            "total_files": self.total_files,
            "processed_files": self.processed_files,
            "phase": self.phase,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "progress": (self.processed_files / self.total_files * 100)
                        if self.total_files > 0 else 0,
        }


class AppState:
    """Singleton application state manager."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.embedding_model: Optional[EmbeddingModel] = None
        self.vector_index: Optional[VectorIndex] = None
        self.indexing_status = IndexingStatus()
        self.recent_searches: List[Dict] = []
        self.indexed_files: List[Dict] = []
        self.last_index_time: Optional[datetime] = None
        self._lock = threading.RLock()

        # Try to load existing index from disk
        self._load_index_if_exists()

    def _load_index_if_exists(self) -> None:
        """Load a previously saved FAISS index from disk."""
        index_dir = str(self.config.index_dir)
        index_file = Path(index_dir) / "faiss_index.bin"

        if index_file.exists():
            try:
                with self._lock:
                    # Initialize with dummy dimension; .load() will overwrite it
                    loaded_index = VectorIndex(0)
                    loaded_index.load(index_dir)
                    self.vector_index = loaded_index
                    item_count = loaded_index.index.ntotal
                logger.info(
                    f"Loaded existing index with {item_count} items"
                )
            except Exception as e:
                logger.warning(f"Failed to load existing index: {e}")
                with self._lock:
                    self.vector_index = None

    def _ensure_model(self) -> None:
        """Lazily load the embedding model."""
        if self.embedding_model is None:
            logger.info("Loading embedding model (first use)...")
            self.embedding_model = EmbeddingModel(self.config.embedding_model)
            logger.info("Embedding model loaded.")

    def index_folder(self, folder_path: str) -> None:
        """Index a single folder: scan → extract → embed → store.

        Runs in-thread (caller should dispatch to a background thread).
        """
        with self._lock:
            if self.indexing_status.is_indexing:
                raise RuntimeError("An indexing operation is already in progress")

            self.indexing_status.is_indexing = True
            self.indexing_status.current_folder = folder_path
            self.indexing_status.phase = "scanning"
            self.indexing_status.error_message = ""
            self.indexing_status.started_at = datetime.now()
            self.indexing_status.completed_at = None
            self.indexing_status.processed_files = 0
            self.indexing_status.total_files = 0

        try:
            # 1. Scan
            logger.info(f"Scanning folder: {folder_path}")
            scanner = FileScanner()
            files = scanner.scan_directory(
                root_path=folder_path,
                recursive=True,
            )
            logger.info(f"Scan complete: {len(files)} files found")

            # 2. Filter to text-extractable files
            text_files = [
                f for f in files
                if f.extension.lower() in {".txt", ".pdf", ".docx"}
            ]

            self.indexing_status.total_files = len(text_files)
            self.indexing_status.phase = "extracting"

            if not text_files:
                logger.info("No text files found to index")
                self.indexing_status.phase = "complete"
                self.indexing_status.is_indexing = False
                self.indexing_status.completed_at = datetime.now()
                self.last_index_time = datetime.now()
                return

            # 3. Extract text
            extractor = TextExtractor()
            texts: List[str] = []
            valid_paths: List[str] = []
            file_metadata: List[Dict] = []

            for idx, file_info in enumerate(text_files):
                text = extractor.extract_text(
                    Path(file_info.full_path),
                    max_chars=self.config.max_chars,
                )
                if text and len(text.strip()) > 0:
                    texts.append(text[:5000])
                    valid_paths.append(file_info.full_path)
                    file_metadata.append({
                        "name": file_info.name,
                        "extension": file_info.extension,
                        "size": file_info.size_bytes,
                        "last_accessed": file_info.last_accessed.isoformat(),
                    })
                self.indexing_status.processed_files = idx + 1

            if not texts:
                logger.info("No text content could be extracted")
                self.indexing_status.phase = "complete"
                self.indexing_status.is_indexing = False
                self.indexing_status.completed_at = datetime.now()
                self.last_index_time = datetime.now()
                return

            # 4. Generate embeddings
            self.indexing_status.phase = "embedding"
            self._ensure_model()
            assert self.embedding_model is not None

            import numpy as np
            embeddings = self.embedding_model.encode_batch(
                texts,
                batch_size=self.config.batch_size,
                show_progress=False,
            )

            # 5. Add to index
            with self._lock:
                if self.vector_index is None:
                    self.vector_index = VectorIndex(
                        self.embedding_model.get_embedding_dimension()
                    )

                self.vector_index.add(embeddings, valid_paths, file_metadata)

                # Store indexed file info for dashboard
                for path, meta in zip(valid_paths, file_metadata):
                    self.indexed_files.append({"path": path, **meta})

                # 6. Persist index to disk
                self.vector_index.save(str(self.config.index_dir))

            # 7. Update config with folder
            folders = self.config.indexed_folders
            if folder_path not in folders:
                folders.append(folder_path)
                self.config.indexed_folders = folders
                self.config.save()

            self.last_index_time = datetime.now()
            self.indexing_status.phase = "complete"
            logger.info(f"Indexing complete: {len(valid_paths)} files indexed")

        except Exception as e:
            logger.error(f"Indexing failed: {e}", exc_info=True)
            self.indexing_status.phase = "error"
            self.indexing_status.error_message = str(e)
        finally:
            self.indexing_status.is_indexing = False
            self.indexing_status.completed_at = datetime.now()

    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Perform semantic search and return results."""
        with self._lock:
            if self.vector_index is None or self.vector_index.index.ntotal == 0:
                return []

        self._ensure_model()
        assert self.embedding_model is not None

        query_embedding = self.embedding_model.encode(query)

        with self._lock:
            # The index may have been cleared while the embedding was computed.
            if self.vector_index is None or self.vector_index.index.ntotal == 0:
                return []

            results = self.vector_index.search(query_embedding, top_k=top_k)

            # Track in recent searches
            self.recent_searches.insert(0, {
                "query": query,
                "results_count": len(results),
                "timestamp": datetime.now().isoformat(),
            })
            self.recent_searches = self.recent_searches[:20]  # Keep last 20

        return [
            {
                "file_path": path,
                "similarity": round(similarity, 4),
                "similarity_percent": round(similarity * 100, 1),
                "metadata": metadata,
            }
            for path, similarity, metadata in results
        ]

    def remove_folder(self, folder_path: str) -> None:
        """Remove a folder from the index and rebuild."""
        folders = self.config.indexed_folders
        if folder_path in folders:
            folders.remove(folder_path)
            self.config.indexed_folders = folders
            self.config.save()

            # Rebuild index without the removed folder
            self.rebuild_index()

    def rebuild_index(self) -> None:
        """Clear and rebuild the entire index from all indexed folders."""
        with self._lock:
            if self.vector_index is not None:
                self.vector_index.clear()

            self.indexed_files.clear()

        for folder in self.config.indexed_folders:
            if Path(folder).exists():
                self.index_folder(folder)

    def get_dashboard_stats(self) -> dict:
        """Return dashboard statistics."""
        with self._lock:
            total_items = 0
            if self.vector_index is not None:
                total_items = self.vector_index.index.ntotal
            recent_searches = self.recent_searches[:10]
            last_index_time = self.last_index_time

        # Calculate index size on disk
        index_size = 0
        index_dir = Path(self.config.index_dir)
        if index_dir.exists():
            for f in index_dir.iterdir():
                if f.is_file():
                    index_size += f.stat().st_size

        return {
            "indexed_files": total_items,
            "indexed_folders": len(self.config.indexed_folders),
            "database_size_bytes": index_size,
            "recent_searches": recent_searches,
            "last_index_time": last_index_time.isoformat() if last_index_time else None,
        }

    def find_duplicates(self, folder_path: str) -> List[Dict]:
        """Find duplicate files in a folder."""
        scanner = FileScanner()
        files = scanner.scan_directory(
            root_path=folder_path,
            recursive=True,
        )

        detector = DuplicateDetector()
        for file_info in files:
            detector.add_file(file_info.full_path, file_info.size_bytes)

        groups = detector.find_duplicates()

        return [
            {
                "file_hash": group.file_hash,
                "file_paths": group.file_paths,
                "size_bytes": group.size_bytes,
                "count": len(group.file_paths),
            }
            for group in groups
        ]
