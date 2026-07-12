# PowerSearch

PowerSearch is a blazingly fast, fully offline, privacy-first desktop semantic search application. Find files not just by their name, but by their actual meaning and content.

## Features

- **Semantic Search**: Uses local AI embeddings (`sentence-transformers`) to understand the meaning behind your search queries.
- **Privacy First**: Everything runs locally on your machine. No internet connection required, and your data never leaves your computer.
- **Fast Vector Indexing**: Powered by FAISS for lightning-fast similarity lookups.
- **Duplicate Detection**: Find and eliminate identical files using exact SHA-256 content hashing to save disk space.
- **Broad File Support**: Extracts text from `.txt`, `.pdf`, and `.docx` files out of the box.

## Architecture

PowerSearch is built using a modern decoupled architecture:
- **Frontend**: Tauri + React + Vite + Tailwind CSS v4
- **Backend**: FastAPI (Python)
- **Core Logic**: PyTorch, sentence-transformers, FAISS

See [Architecture Documentation](docs/architecture.md) for more details.

## Prerequisites

To run PowerSearch in development, you need:
- [Node.js](https://nodejs.org/) (v18+)
- [Rust](https://rustup.rs/) (v1.77+)
- [Python](https://www.python.org/) (v3.9+)

## Setup Instructions

### 1. Backend Setup

First, set up the Python backend environment:

```bash
cd backend
python -m venv .venv

# Activate the virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Frontend Setup

Next, install the frontend dependencies:

```bash
cd frontend
npm install
```

### 3. Running in Development

You can run the application using Tauri's dev command from the `frontend` directory. 

*Note: Ensure your Python virtual environment is activated, or the Rust core will attempt to find the `.venv` in the backend directory automatically.*

```bash
cd frontend
npm run tauri dev
```

This command will:
1. Start the Vite React development server.
2. Compile and start the Tauri Rust core.
3. The Tauri core will automatically spawn the FastAPI backend as a child process.

## Acknowledgements

PowerSearch was built by migrating the core business logic from the original `FileSense` project to a modern desktop architecture.