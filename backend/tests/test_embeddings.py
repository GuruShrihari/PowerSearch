"""Tests for the embedding model and FAISS vector index."""

import json
from pathlib import Path

import numpy as np

from powersearch.embeddings import VectorIndex


def test_vector_index_initialization_and_cosine_normalization() -> None:
    index = VectorIndex(4)
    assert index.embedding_dim == 4
    assert index.index.ntotal == 0

    embeddings = np.array(
        [[3.0, 0.0, 0.0, 0.0], [0.0, 2.0, 0.0, 0.0]],
        dtype=np.float32,
    )
    index.add(
        embeddings,
        ["a.txt", "b.txt"],
        [{"name": "a.txt"}, {"name": "b.txt"}],
    )

    assert index.index.ntotal == 2
    stored_vector = index.index.reconstruct(0)
    assert np.isclose(np.linalg.norm(stored_vector), 1.0)

    results = index.search(np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32), top_k=1)
    assert results[0][0] == "a.txt"
    assert np.isclose(results[0][1], 1.0)


def test_json_persistence_round_trip(tmp_path: Path) -> None:
    index = VectorIndex(4)
    index.add(
        np.array([[3.0, 0.0, 0.0, 0.0], [0.0, 2.0, 0.0, 0.0]], dtype=np.float32),
        ["a.txt", "b.txt"],
        [{"name": "a.txt"}, {"name": "b.txt"}],
    )

    index.save(str(tmp_path))

    metadata_path = tmp_path / "metadata.json"
    assert metadata_path.exists()
    assert not (tmp_path / "metadata.pkl").exists()

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert metadata["file_paths"] == ["a.txt", "b.txt"]
    assert metadata["embedding_dim"] == 4

    loaded = VectorIndex(0)
    loaded.load(str(tmp_path))

    assert loaded.embedding_dim == 4
    assert loaded.index.ntotal == 2
    assert loaded.file_paths == ["a.txt", "b.txt"]
    assert loaded.file_metadata == [{"name": "a.txt"}, {"name": "b.txt"}]
