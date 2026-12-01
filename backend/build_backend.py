"""Build the PowerSearch backend as a PyInstaller onedir bundle.

The bundle is written directly to ``frontend/src-tauri/resources/powersearch-server``
so Tauri can package it as an application resource. An onedir build starts
instantly (no per-launch extraction to %TEMP%, and no antivirus scan storm).
"""

from pathlib import Path

import PyInstaller.__main__

BACKEND_DIR = Path(__file__).resolve().parent
TAURI_RESOURCES = BACKEND_DIR.parent / "frontend" / "src-tauri" / "resources"

HIDDEN_IMPORTS = [
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.lifespan.on",
    "powersearch.routes",
    "powersearch.embeddings",
    "powersearch.scanner",
    "powersearch.extractor",
    "powersearch.duplicates",
    "powersearch.state",
    "onnxruntime",
    "tokenizers",
]

EXCLUDES = [
    "torch",
    "transformers",
    "sentence_transformers",
    "scipy",
    "sklearn",
    "matplotlib",
    "pandas",
    "polars",
    "pyarrow",
    "cv2",
    "PIL",
    "tkinter",
    "pytest",
    "unittest",
    "IPython",
    "jupyter",
    "pymupdf",
    "ultralytics",
    "streamlit",
]


def build() -> None:
    args = [
        str(BACKEND_DIR / "powersearch" / "server.py"),
        "--name=powersearch-server",
        "--onedir",
        "--noconfirm",
        "--clean",
        f"--distpath={TAURI_RESOURCES}",
        f"--workpath={BACKEND_DIR / 'build'}",
        f"--specpath={BACKEND_DIR / 'build'}",
    ]
    args.extend(f"--hidden-import={module}" for module in HIDDEN_IMPORTS)
    args.extend(f"--exclude-module={module}" for module in EXCLUDES)
    args.append("--noupx")

    PyInstaller.__main__.run(args)

    # PyInstaller replaces the output directory, removing the placeholder that
    # keeps the Tauri resource glob valid before the first build.
    placeholder = TAURI_RESOURCES / "powersearch-server" / ".gitkeep"
    if not placeholder.exists():
        placeholder.parent.mkdir(parents=True, exist_ok=True)
        placeholder.write_text(
            "This directory is populated by `python backend/build_backend.py`.\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    build()
