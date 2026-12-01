"""Tests for the embedding model and FAISS vector index."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from powersearch.embeddings import EmbeddingModel, VectorIndex, _resolve_repo_id


class _FakeEncoding:
    def __init__(self, ids, attention_mask) -> None:
        self.ids = ids
        self.attention_mask = attention_mask


class _FakeTokenizer:
    """Returns deterministic encodings that exercise attention-mask pooling."""

    def __init__(self, sequences) -> None:
        # sequences: list of (ids, attention_mask) reused per request index.
        self._sequences = sequences

    def encode_batch(self, texts):
        return [
            _FakeEncoding(*self._sequences[index % len(self._sequences)])
            for index in range(len(texts))
        ]


class _FakeSession:
    def __init__(self, token_embeddings, input_names=None) -> None:
        self._token_embeddings = np.asarray(token_embeddings, dtype=np.float32)
        self._input_names = input_names or ("input_ids", "attention_mask")
        self.last_inputs = None

    def get_inputs(self):
        return [SimpleNamespace(name=name) for name in self._input_names]

    def get_outputs(self):
        shape = [None, None, self._token_embeddings.shape[-1]]
        return [SimpleNamespace(shape=shape)]

    def run(self, output_names, inputs):
        self.last_inputs = inputs
        batch_size = inputs["input_ids"].shape[0]
        return [self._token_embeddings[:batch_size]]


def _make_model(session, sequences) -> EmbeddingModel:
    """Build an EmbeddingModel without touching the network or ONNX runtime."""
    model = object.__new__(EmbeddingModel)
    model.model_name = "fake-model"
    model.repo_id = "sentence-transformers/fake-model"
    model.max_length = 256
    model.embedding_dim = 2
    model._tokenizer = _FakeTokenizer(sequences)
    model._session = session
    return model


def test_short_model_name_is_resolved_to_sentence_transformers() -> None:
    assert (
        _resolve_repo_id("all-MiniLM-L6-v2")
        == "sentence-transformers/all-MiniLM-L6-v2"
    )
    assert _resolve_repo_id("org/custom-model") == "org/custom-model"


def test_encode_batch_uses_masked_mean_pooling_and_l2_normalization() -> None:
    token_embeddings = np.array(
        [
            [[3.0, 0.0], [0.0, 4.0], [100.0, 100.0]],
            [[0.0, 5.0], [100.0, 0.0], [0.0, 100.0]],
        ],
        dtype=np.float32,
    )
    sequences = [
        ([101, 2000, 0], [1, 1, 0]),
        ([101, 0, 0], [1, 0, 0]),
    ]
    session = _FakeSession(token_embeddings)
    model = _make_model(session, sequences)

    embeddings = model.encode_batch(["first document", "second document"])

    assert embeddings.shape == (2, 2)
    assert embeddings.dtype == np.float32
    np.testing.assert_allclose(
        embeddings,
        np.array([[0.6, 0.8], [0.0, 1.0]], dtype=np.float32),
        rtol=1e-6,
        atol=1e-6,
    )
    np.testing.assert_allclose(
        np.linalg.norm(embeddings, axis=1),
        np.ones(2, dtype=np.float32),
        rtol=1e-6,
    )

    # MPNet-style graphs reject token_type_ids, so it must not be sent.
    assert set(session.last_inputs) == {"input_ids", "attention_mask"}
    assert session.last_inputs["input_ids"].dtype == np.int64
    assert session.last_inputs["attention_mask"].dtype == np.int64


def test_encode_returns_normalized_one_dimensional_vector() -> None:
    token_embeddings = np.array(
        [[[3.0, 0.0], [0.0, 4.0], [9.0, 9.0]]],
        dtype=np.float32,
    )
    sequences = [([101, 2000, 0], [1, 1, 0])]
    session = _FakeSession(token_embeddings)
    model = _make_model(session, sequences)

    embedding = model.encode("single document")

    assert embedding.shape == (2,)
    assert embedding.dtype == np.float32
    np.testing.assert_allclose(embedding, [0.6, 0.8], rtol=1e-6, atol=1e-6)


def test_token_type_ids_are_sent_when_the_model_accepts_them() -> None:
    token_embeddings = np.array(
        [[[1.0, 0.0], [0.0, 1.0], [7.0, 7.0]]],
        dtype=np.float32,
    )
    sequences = [([101, 2000, 0], [1, 1, 0])]
    session = _FakeSession(
        token_embeddings,
        input_names=("input_ids", "attention_mask", "token_type_ids"),
    )
    model = _make_model(session, sequences)

    model.encode_batch(["document"])

    assert set(session.last_inputs) == {
        "input_ids",
        "attention_mask",
        "token_type_ids",
    }
    np.testing.assert_array_equal(
        session.last_inputs["token_type_ids"],
        np.zeros((1, 3), dtype=np.int64),
    )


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
