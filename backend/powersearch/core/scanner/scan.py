"""Filesystem scanning with system folder filtering and permission handling."""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
from datetime import datetime
import logging
import os

from .filters import should_skip_directory

logger = logging.getLogger(__name__)


@dataclass
class FileInfo:
    """Container for file metadata."""

    full_path: str
    name: str
    extension: str
    size_bytes: int
    last_accessed: datetime

    def __repr__(self) -> str:
        size_kb = self.size_bytes / 1024
        return (
            f"FileInfo(name='{self.name}', "
            f"size={size_kb:.2f}KB, "
            f"ext='{self.extension}')"
        )


class FileScanner:
    """Recursive filesystem scanner with safety filters."""

    def __init__(self) -> None:
        self.files_scanned: int = 0
        self.errors_encountered: int = 0
        self.directories_skipped: int = 0

    def scan_directory(self, root_path: str) -> List[FileInfo]:
        """Scan directory and return metadata for all accessible files."""
        root = Path(root_path).resolve()

        if not root.exists():
            raise ValueError(f"Path does not exist: {root_path}")
        if not root.is_dir():
            raise ValueError(f"Path is not a directory: {root_path}")

        self.files_scanned = 0
        self.errors_encountered = 0
        self.directories_skipped = 0

        logger.info(f"Starting scan of: {root}")

        files: List[FileInfo] = []
        self._scan_recursive(root, files)

        logger.info(
            f"Scan complete. Files: {self.files_scanned}, "
            f"Errors: {self.errors_encountered}, "
            f"Skipped dirs: {self.directories_skipped}"
        )

        return files

    def _scan_recursive(
        self,
        directory: Path,
        results: List[FileInfo],
    ) -> None:
        if should_skip_directory(directory):
            self.directories_skipped += 1
            logger.debug(f"Skipping system directory: {directory}")
            return

        try:
            with os.scandir(str(directory)) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            self._scan_recursive(Path(entry.path), results)
                        elif entry.is_file(follow_symlinks=False):
                            if entry.name.startswith((".", "$")):
                                continue
                            file_info = self._extract_file_info(entry)
                            if file_info:
                                results.append(file_info)
                                self.files_scanned += 1

                    except PermissionError:
                        self.errors_encountered += 1
                        logger.warning(f"Permission denied: {entry.path}")

                    except OSError as e:
                        self.errors_encountered += 1
                        logger.warning(f"OS error accessing {entry.path}: {e}")

        except PermissionError:
            self.errors_encountered += 1
            logger.warning(f"Permission denied for directory: {directory}")

        except OSError as e:
            self.errors_encountered += 1
            logger.warning(f"OS error scanning directory {directory}: {e}")

    def _extract_file_info(self, entry: os.DirEntry) -> Optional[FileInfo]:
        try:
            stats = entry.stat(follow_symlinks=False)
            return FileInfo(
                full_path=entry.path,
                name=entry.name,
                extension=Path(entry.name).suffix.lower(),
                size_bytes=stats.st_size,
                last_accessed=datetime.fromtimestamp(stats.st_atime),
            )
        except (OSError, ValueError) as e:
            logger.warning(f"Failed to extract info from {entry.path}: {e}")
            return None
