# PowerSearch Architecture

PowerSearch is a desktop semantic file search application built with a modern, decoupled architecture. It provides the ability to index local files and search their contents using embeddings, while operating entirely offline to ensure data privacy.

## High-Level Architecture

The application is built using **Tauri**, which acts as the desktop wrapper and bridge between a high-performance Rust backend and a modern React frontend.

However, instead of rewriting the existing Python core logic (from the legacy `FileSense` project) into Rust, PowerSearch utilizes a **sidecar backend architecture**. The Tauri Rust layer spawns and manages a local **FastAPI** server that runs the Python business logic.

### Components

1. **Frontend (Vite + React + TypeScript + Tailwind CSS v4)**
   - **Role:** User Interface.
   - **Responsibilities:** Renders the dashboard, search interface, index manager, duplicates manager, and settings. Communicates with the FastAPI backend via HTTP REST calls (`fetch`). Uses Tauri APIs (`@tauri-apps/plugin-shell`, `@tauri-apps/plugin-dialog`) for native OS interactions like opening folders and files.
   - **State Management:** Local React state for UI components. Global data is fetched on-demand or polled from the backend.

2. **Tauri Core (Rust)**
   - **Role:** Desktop application shell and process manager.
   - **Responsibilities:**
     - Manages the application window and lifecycle.
     - Provides native APIs to the frontend (file dialogs, shell execution).
     - **Critically:** Spawns the FastAPI backend process on startup and ensures it is cleanly terminated when the application closes.

3. **Backend API (FastAPI - Python)**
   - **Role:** Request handling and orchestration.
   - **Responsibilities:** Exposes RESTful endpoints (`/api/search`, `/api/index/folders`, etc.) for the frontend. Handles CORS to allow requests from the Tauri webview. Executes long-running tasks (like folder indexing) in background threads to avoid blocking the API.

4. **Core Business Logic (Python)**
   - **Scanner (`core/scanner`)**: Recursively iterates through selected directories, applying filters to skip system folders and unsupported files.
   - **Extractor (`core/extractor`)**: Extracts raw text from supported file types (`.txt`, `.pdf`, `.docx`). Includes safety limits on the number of characters extracted to prevent OOM errors.
   - **Embeddings (`core/embeddings`)**: Uses ONNX Runtime with a Hugging Face tokenizer (e.g., `all-MiniLM-L6-v2`) to convert text into dense vector representations. Only lightweight runtime dependencies are loaded, and imports are lazy so server startup stays fast.
   - **Vector Index (`core/embeddings/index.py`)**: A FAISS-based (IndexFlatIP + L2 normalization) vector database that stores document embeddings and metadata in memory, with persistence to disk.
   - **Analysis (`core/analysis`)**: Contains tools like the `DuplicateDetector`, which uses SHA-256 hashing to find identical files.

5. **State Management (`state.py`)**
   - **Role:** In-memory singleton manager for the backend.
   - **Responsibilities:** Holds the instantiated embedding model and vector index to prevent reloading them on every request. Tracks the progress of ongoing indexing operations.

## Data Flow

### Indexing a Folder
1. User selects a folder via Tauri's native dialog in the React frontend.
2. Frontend sends a `POST /api/index/folders` request to FastAPI.
3. FastAPI adds the task to a background thread and returns a success response.
4. The background task (`AppState.index_folder`):
   - **Scans** the folder using `FileScanner`.
   - **Extracts** text using `TextExtractor`.
   - **Embeds** the text using `EmbeddingModel`.
   - **Adds** the embeddings to the `VectorIndex` and saves to disk.
5. The frontend polls `/api/index/status` to display a progress bar to the user.

### Searching
1. User enters a query in the frontend.
2. Frontend sends a `POST /api/search` request with the query.
3. FastAPI retrieves the `AppState` singleton.
4. The query is embedded using the loaded `EmbeddingModel`.
5. The FAISS `VectorIndex` performs a cosine similarity search against stored document embeddings.
6. Results (file paths, similarity scores, metadata) are returned to the frontend and displayed.

## Build and Deployment Strategy

In development, the Tauri Rust core spawns the FastAPI server using the local Python interpreter (e.g., `python -m powersearch.server`).

For production deployment, the FastAPI application is bundled into a standalone **onedir** executable with **PyInstaller**. The onedir bundle is stored under `frontend/src-tauri/resources/powersearch-server` and configured as a Tauri **resource** (rather than a sidecar/onefile executable). This avoids extracting hundreds of megabytes to a temporary directory on every launch, starts almost instantly, and avoids antivirus scanning delays. Tauri manages the bundled process lifecycle and terminates it when the application window closes.
