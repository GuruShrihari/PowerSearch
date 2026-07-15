import type {
  SearchResponse,
  FolderInfo,
  IndexingStatus,
  DashboardStats,
  Settings,
  DuplicateScanResponse,
} from '../types/api';

const API_BASE = 'http://localhost:44557/api';

class ApiClient {
  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => null);
      throw new Error(errorData?.detail || `API Error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  // Polls the backend until it's ready. Useful for waiting on the sidecar to extract and start.
  async waitForBackend(): Promise<boolean> {
    try {
      const response = await fetch(`${API_BASE}/health`, { method: 'GET' });
      return response.ok;
    } catch {
      return false;
    }
  }

  // Health
  async checkHealth(): Promise<{ status: string }> {
    return this.request<{ status: string }>('/health');
  }

  // Search
  async search(query: string, topK: number = 20, minSimilarity: number = 0.3): Promise<SearchResponse> {
    return this.request<SearchResponse>('/search', {
      method: 'POST',
      body: JSON.stringify({
        query,
        top_k: topK,
        min_similarity: minSimilarity,
      }),
    });
  }

  // Indexing
  async getIndexingStatus(): Promise<IndexingStatus> {
    return this.request<IndexingStatus>('/index/status');
  }

  async getIndexedFolders(): Promise<FolderInfo[]> {
    return this.request<FolderInfo[]>('/index/folders');
  }

  async addFolder(folderPath: string): Promise<{ message: string; folder_path: string }> {
    return this.request('/index/folders', {
      method: 'POST',
      body: JSON.stringify({ folder_path: folderPath }),
    });
  }

  async removeFolder(folderPath: string): Promise<{ message: string }> {
    return this.request('/index/folders', {
      method: 'DELETE',
      body: JSON.stringify({ folder_path: folderPath }),
    });
  }

  async reindex(folderPath: string = ''): Promise<{ message: string }> {
    return this.request('/index/reindex', {
      method: 'POST',
      body: JSON.stringify({ folder_path: folderPath }),
    });
  }

  // Dashboard
  async getDashboardStats(): Promise<DashboardStats> {
    return this.request<DashboardStats>('/dashboard/stats');
  }

  // Settings
  async getSettings(): Promise<Settings> {
    return this.request<Settings>('/settings');
  }

  async updateSettings(settings: Partial<Settings>): Promise<{ message: string; settings: Settings }> {
    return this.request('/settings', {
      method: 'PUT',
      body: JSON.stringify(settings),
    });
  }

  // Duplicates
  async scanDuplicates(folderPath: string): Promise<DuplicateScanResponse> {
    return this.request<DuplicateScanResponse>('/duplicates/scan', {
      method: 'POST',
      body: JSON.stringify({ folder_path: folderPath }),
    });
  }
}

export const api = new ApiClient();
