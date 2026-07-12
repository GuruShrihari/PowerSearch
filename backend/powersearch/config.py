"""Application configuration for PowerSearch."""

from pathlib import Path
from typing import Optional
import json
import logging
import os

logger = logging.getLogger(__name__)


class AppConfig:
    """Manages application configuration with persistence to disk."""

    DEFAULT_MODEL = "all-MiniLM-L6-v2"
    DEFAULT_PORT = 44557
    DEFAULT_THEME = "dark"
    DEFAULT_MAX_DEPTH = 5
    DEFAULT_BATCH_SIZE = 32
    DEFAULT_MAX_CHARS = 100000

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        if config_dir is None:
            base = Path(os.environ.get("LOCALAPPDATA", os.environ.get("TEMP", ".")))
            config_dir = base / "PowerSearch"
        
        self.config_dir = config_dir
        self.data_dir = config_dir / "data"
        self.index_dir = self.data_dir / "index"
        self.config_file = config_dir / "settings.json"

        # Ensure directories exist
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        # Load or initialize settings
        self._settings = self._load_settings()

    def _load_settings(self) -> dict:
        """Load settings from disk, or return defaults."""
        defaults = {
            "embedding_model": self.DEFAULT_MODEL,
            "theme": self.DEFAULT_THEME,
            "max_depth": self.DEFAULT_MAX_DEPTH,
            "batch_size": self.DEFAULT_BATCH_SIZE,
            "max_chars": self.DEFAULT_MAX_CHARS,
            "indexed_folders": [],
            "storage_location": str(self.data_dir),
        }

        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Merge saved settings over defaults
                defaults.update(saved)
                logger.info(f"Loaded settings from {self.config_file}")
            except (json.JSONDecodeError, OSError) as e:
                logger.warning(f"Failed to load settings: {e}")

        return defaults

    def save(self) -> None:
        """Persist current settings to disk."""
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=2)
            logger.info(f"Settings saved to {self.config_file}")
        except OSError as e:
            logger.error(f"Failed to save settings: {e}")

    @property
    def embedding_model(self) -> str:
        return self._settings.get("embedding_model", self.DEFAULT_MODEL)

    @embedding_model.setter
    def embedding_model(self, value: str) -> None:
        self._settings["embedding_model"] = value

    @property
    def theme(self) -> str:
        return self._settings.get("theme", self.DEFAULT_THEME)

    @theme.setter
    def theme(self, value: str) -> None:
        self._settings["theme"] = value

    @property
    def max_depth(self) -> int:
        return self._settings.get("max_depth", self.DEFAULT_MAX_DEPTH)

    @max_depth.setter
    def max_depth(self, value: int) -> None:
        self._settings["max_depth"] = value

    @property
    def batch_size(self) -> int:
        return self._settings.get("batch_size", self.DEFAULT_BATCH_SIZE)

    @batch_size.setter
    def batch_size(self, value: int) -> None:
        self._settings["batch_size"] = value

    @property
    def max_chars(self) -> int:
        return self._settings.get("max_chars", self.DEFAULT_MAX_CHARS)

    @max_chars.setter
    def max_chars(self, value: int) -> None:
        self._settings["max_chars"] = value

    @property
    def indexed_folders(self) -> list:
        return self._settings.get("indexed_folders", [])

    @indexed_folders.setter
    def indexed_folders(self, value: list) -> None:
        self._settings["indexed_folders"] = value

    @property
    def storage_location(self) -> str:
        return self._settings.get("storage_location", str(self.data_dir))

    @storage_location.setter
    def storage_location(self, value: str) -> None:
        self._settings["storage_location"] = value

    def get_all(self) -> dict:
        """Return all settings as a dictionary."""
        return dict(self._settings)
