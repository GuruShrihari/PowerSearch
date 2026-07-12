# PowerSearch

A privacy-first desktop application for local semantic file search, powered by AI embeddings and FAISS vector search.

## Overview

PowerSearch is a native desktop application that lets you index and search your local files using semantic search — find documents by **meaning**, not just keywords. Everything runs locally on your machine with no cloud processing.

### Features

- **Semantic Search** — Find files by meaning using sentence-transformers + FAISS
- **Document Indexing** — Recursive directory scanning with smart filtering
- **Text Extraction** — Supports `.txt`, `.pdf`, and `.docx` files
- **Duplicate Detection** — SHA-256 content hashing to find identical files
- **Dashboard** — At-a-glance view of indexed files, folders, and search history
- **Index Manager** — Add, remove, and re-index folders
- **Settings** — Configure embedding model, storage, and theme
- **Fully Offline** — No internet required after initial model download
- **Privacy-First** — All data stays on your machine

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Desktop Shell | Tauri v2 (Rust) |
| Frontend | React + TypeScript |
| Styling | Tailwind CSS |
| Backend | FastAPI (Python) |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`) |
| Vector Search | FAISS |
| Text Extraction | PyPDF2, python-docx |

## Architecture

```
Tauri Shell (Rust)
  └─ Spawns FastAPI backend as child process
  └─ Opens native window with React frontend

React Frontend (TypeScript)
  └─ Dashboard, Search, Index Manager, Duplicates, Settings
  └─ Communicates with FastAPI via HTTP (localhost)

FastAPI Backend (Python)
  └─ REST API wrapping core modules
  └─ FAISS index + metadata storage on disk
```

## Requirements

- **OS**: Windows 10/11
- **Python**: 3.11+
- **Node.js**: 18+
- **Rust**: Latest stable (for Tauri)

## Installation

### Backend Setup

```bash
cd PowerSearch/backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend Setup

```bash
cd PowerSearch/frontend
npm install
```

### Tauri Prerequisites

Follow the [Tauri v2 prerequisites guide](https://v2.tauri.app/start/prerequisites/) for Windows.

## Running the Application

### Development Mode

Start the backend and frontend separately:

```bash
# Terminal 1: Backend
cd PowerSearch/backend
venv\Scripts\activate
python -m powersearch.server

# Terminal 2: Frontend + Tauri
cd PowerSearch
cargo tauri dev
```

### Production Build

```bash
cd PowerSearch
cargo tauri build
```

## Project Structure

```
PowerSearch/
├── frontend/                 # React + TypeScript + Tailwind
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # Dashboard, Search, IndexManager, etc.
│   │   ├── services/         # API client
│   │   ├── types/            # TypeScript interfaces
│   │   └── hooks/            # Custom React hooks
│   └── ...
├── backend/
│   └── powersearch/
│       ├── server.py         # FastAPI application
│       ├── config.py         # Application configuration
│       ├── state.py          # State management
│       ├── routers/          # API route handlers
│       └── core/             # Core business logic
│           ├── scanner/      # File scanning + filters
│           ├── extractor/    # Text extraction
│           ├── embeddings/   # Sentence-transformers + FAISS
│           └── analysis/     # Duplicate detection
├── src-tauri/                # Tauri Rust shell
├── docs/                     # Project documentation
├── scripts/                  # Development scripts
└── assets/                   # App icons, images
```

## Author

Shrihari Gururajan