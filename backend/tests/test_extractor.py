"""Tests for text extraction."""

from pathlib import Path

from powersearch.extractor import TextExtractor


def test_plain_text_extraction(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Hello, PowerSearch!", encoding="utf-8")

    assert TextExtractor().extract_text(file_path) == "Hello, PowerSearch!"


def test_text_extraction_respects_default_limit(tmp_path: Path) -> None:
    file_path = tmp_path / "long.txt"
    file_path.write_text("x" * 5000, encoding="utf-8")

    text = TextExtractor().extract_text(file_path)

    assert text is not None
    assert len(text) == 4000
