export interface FileMetadata {
  name: string;
  extension: string;
  size: number;
  last_accessed: string;
}

export interface SearchResultItem {
  file_path: string;
  similarity: number;
  similarity_percent: number;
  metadata: FileMetadata;
}

export interface SearchResponse {
  query: string;
  results: SearchResultItem[];
  total_results: number;
}

export interface FolderInfo {
  path: string;
  exists: boolean;
}

export interface IndexingStatus {
  is_indexing: boolean;
  current_folder: string;
  total_files: number;
  processed_files: number;
  phase: string; // "idle" | "scanning" | "extracting" | "embedding" | "complete" | "error"
  error_message: string;
  started_at: string | null;
  completed_at: string | null;
  progress: number;
}

export interface RecentSearch {
  query: string;
  results_count: number;
  timestamp: string;
}

export interface DashboardStats {
  indexed_files: number;
  indexed_folders: number;
  database_size_bytes: number;
  database_size: string;
  recent_searches: RecentSearch[];
  last_index_time: string | null;
}

export interface Settings {
  embedding_model: string;
  theme: string;
  max_depth: number;
  batch_size: number;
  max_chars: number;
  storage_location: string;
  indexed_folders: string[];
}

export interface DuplicateGroup {
  file_hash: string;
  file_paths: string[];
  size_bytes: number;
  count: number;
}

export interface DuplicateScanResponse {
  folder_path: string;
  duplicate_groups: DuplicateGroup[];
  total_groups: number;
  total_duplicate_files: number;
  total_wasted_bytes: number;
}
