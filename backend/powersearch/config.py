"""Application configuration for PowerSearch."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
import json
import logging
import os

logger = logging.getLogger(__name__)


@dataclass
class AppConfig:
    """Application settings persisted to JSON."""

    DEFAULT_PORT = 44557
    SAVED = ("embedding_model", "theme", "batch_size", "max_chars", "storage_location", "indexed_folders")

    embedding_model: str = "all-MiniLM-L6-v2"
    theme: str = "dark"
    batch_size: int = 32
    max_chars: int = 4000
    storage_location: str = ""
    indexed_folders: List[str] = field(default_factory=list)
    config_dir: Optional[Path] = None

    def __post_init__(self) -> None:
        self.config_dir = self.config_dir or Path(os.environ.get("LOCALAPPDATA", os.environ.get("TEMP", "."))) / "PowerSearch"
        self.data_dir = self.config_dir / "data"
        self.index_dir = self.data_dir / "index"
        self.config_file = self.config_dir / "settings.json"
        for path in (self.config_dir, self.data_dir, self.index_dir):
            path.mkdir(parents=True, exist_ok=True)
        self.storage_location = self.storage_location or str(self.data_dir)
        self.load()

    def load(self) -> None:
        try:
            saved = json.loads(self.config_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Failed to load settings: {e}")
            return
        for name in self.SAVED:
            setattr(self, name, saved.get(name, getattr(self, name)))

    def save(self) -> None:
        try:
            self.config_file.write_text(json.dumps(self.get_all(), indent=2), encoding="utf-8")
        except OSError as e:
            logger.error(f"Failed to save settings: {e}")

    def get_all(self) -> dict:
        return {name: getattr(self, name) for name in self.SAVED}
