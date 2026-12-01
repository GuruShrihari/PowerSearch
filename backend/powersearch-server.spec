# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the PowerSearch backend (onedir, size-pruned).

Build directly with:
    pyinstaller powersearch-server.spec --distpath ../frontend/src-tauri/resources
"""

import os

backend_dir = os.path.abspath(SPECPATH)

hiddenimports = [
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

excludes = [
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

a = Analysis(
    [os.path.join(backend_dir, "powersearch", "server.py")],
    pathex=[backend_dir],
    binaries=[],
    datas=[],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="powersearch-server",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="powersearch-server",
)
