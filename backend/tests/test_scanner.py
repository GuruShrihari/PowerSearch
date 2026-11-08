"""Tests for filesystem scanning and filtering."""

from pathlib import Path

import pytest

from powersearch.scanner import is_valid_file, should_skip_directory


@pytest.mark.parametrize(
    "path",
    [
        Path("C:/Windows"),
        Path("C:/Projects/example/node_modules"),
        Path("C:/Projects/example/.git"),
        Path("C:/Projects/example/.venv"),
    ],
)
def test_system_and_project_directories_are_skipped(path: Path) -> None:
    assert should_skip_directory(path) is True


def test_normal_directory_is_not_skipped() -> None:
    assert should_skip_directory(Path("C:/Users/example/Documents")) is False


@pytest.mark.parametrize("filename", ["notes.txt", "paper.pdf", "report.docx"])
def test_supported_files_are_valid(tmp_path: Path, filename: str) -> None:
    file_path = tmp_path / filename
    file_path.write_text("PowerSearch test content", encoding="utf-8")

    assert is_valid_file(file_path) is True


def test_hidden_file_is_not_valid(tmp_path: Path) -> None:
    hidden_file = tmp_path / ".hidden.txt"
    hidden_file.write_text("hidden", encoding="utf-8")

    assert is_valid_file(hidden_file) is False
