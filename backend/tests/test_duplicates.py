"""Tests for duplicate detection."""

import hashlib
from pathlib import Path

from powersearch.duplicates import DuplicateDetector


def test_size_grouping_and_sha256_detection(tmp_path: Path) -> None:
    contents = {
        "a.txt": b"same",
        "b.txt": b"same",
        "c.txt": b"diff",
        "d.txt": b"nope",
    }

    detector = DuplicateDetector()
    paths = {}

    for name, content in contents.items():
        file_path = tmp_path / name
        file_path.write_bytes(content)
        paths[name] = str(file_path)
        detector.add_file(str(file_path), len(content))

    assert len(detector.size_map[4]) == 4

    groups = detector.find_duplicates()

    assert len(groups) == 1
    assert set(groups[0].file_paths) == {paths["a.txt"], paths["b.txt"]}
    assert groups[0].size_bytes == 4
    assert groups[0].file_hash == hashlib.sha256(b"same").hexdigest()
    assert detector.compute_hash(paths["a.txt"]) == detector.compute_hash(paths["b.txt"])
    assert detector.compute_hash(paths["c.txt"]) != detector.compute_hash(paths["d.txt"])
