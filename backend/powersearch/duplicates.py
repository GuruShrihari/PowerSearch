"""Duplicate file detection using SHA-256 content hashing."""

import hashlib
from typing import Dict, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class DuplicateGroup:
    """Group of files with identical content."""
    file_hash: str
    file_paths: List[str]
    size_bytes: int

    def __repr__(self) -> str:
        return f"DuplicateGroup(count={len(self.file_paths)}, size={self.size_bytes})"


class DuplicateDetector:
    """Detect duplicate files by grouping by size, then comparing SHA-256 hashes."""

    def __init__(self) -> None:
        self.size_map: Dict[int, List[str]] = {}

    def add_file(self, file_path: str, size_bytes: int) -> None:
        self.size_map.setdefault(size_bytes, []).append(file_path)

    def compute_hash(self, file_path: str, chunk_size: int = 65536) -> str:
        sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                while chunk := f.read(chunk_size):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except (OSError, PermissionError) as e:
            logger.warning(f"Could not hash file {file_path}: {e}")
            return ""

    def find_duplicates(self) -> List[DuplicateGroup]:
        """Find all groups of files with identical content."""
        duplicate_groups = []

        for size_bytes, file_paths in self.size_map.items():
            if len(file_paths) < 2:
                continue

            hash_to_paths: Dict[str, List[str]] = {}
            for fp in file_paths:
                fh = self.compute_hash(fp)
                if fh:
                    hash_to_paths.setdefault(fh, []).append(fp)

            for file_hash, paths in hash_to_paths.items():
                if len(paths) > 1:
                    duplicate_groups.append(
                        DuplicateGroup(file_hash=file_hash, file_paths=paths, size_bytes=size_bytes)
                    )

        logger.info(f"Found {len(duplicate_groups)} duplicate groups")
        return duplicate_groups
