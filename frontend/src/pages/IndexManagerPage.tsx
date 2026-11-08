import { useState, useEffect, useRef } from 'react';
import { Database, FolderPlus, Trash2, RefreshCw, AlertCircle, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import type { FolderInfo, IndexingStatus } from '../types/api';
import { open } from '@tauri-apps/plugin-dialog';

export default function IndexManagerPage() {
  const [folders, setFolders] = useState<FolderInfo[]>([]);
  const [status, setStatus] = useState<IndexingStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const wasIndexingRef = useRef(false);

  const fetchFolders = async () => {
    try {
      const data = await api.getIndexedFolders();
      setFolders(data);
    } catch (err: any) {
      console.error('Failed to fetch folders:', err);
    }
  };

  const fetchStatus = async () => {
    try {
      const data = await api.getIndexingStatus();
      setStatus(data);

      if (data.is_indexing) {
        wasIndexingRef.current = true;
      } else if (wasIndexingRef.current) {
        // Indexing just finished; refresh the folder list immediately.
        wasIndexingRef.current = false;
        fetchFolders();
      }
    } catch (err: any) {
      console.error('Failed to fetch status:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchFolders();
    fetchStatus();

    // Poll status every 2 seconds.
    const interval = setInterval(() => {
      fetchStatus();
    }, 2000);

    return () => clearInterval(interval);
  }, []);

  const handleAddFolder = async () => {
    try {
      // Use Tauri dialog to pick a folder
      const selectedPath = await open({
        directory: true,
        multiple: false,
        title: 'Select Folder to Index'
      });
      
      if (selectedPath && typeof selectedPath === 'string') {
        await api.addFolder(selectedPath);
        fetchFolders();
        fetchStatus();
      }
    } catch (err: any) {
      setError(err.message || 'Failed to add folder');
      setTimeout(() => setError(null), 5000);
    }
  };

  const handleRemoveFolder = async (path: string) => {
    if (!confirm(`Are you sure you want to remove ${path} from the index?`)) return;
    
    try {
      await api.removeFolder(path);
      fetchFolders();
    } catch (err: any) {
      setError(err.message || 'Failed to remove folder');
      setTimeout(() => setError(null), 5000);
    }
  };

  const handleReindexAll = async () => {
    if (!confirm('Re-index all folders? This may take a while.')) return;
    
    try {
      await api.reindex();
      fetchStatus();
    } catch (err: any) {
      setError(err.message || 'Failed to start re-indexing');
      setTimeout(() => setError(null), 5000);
    }
  };

  return (
    <div className="p-8 max-w-5xl mx-auto flex flex-col h-full bg-[#0a0a0f]">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-[#e8e8f0] flex items-center gap-3">
            <Database className="text-[#6c5ce7]" /> Index Manager
          </h1>
          <p className="text-[#9090b0] mt-2">Manage the folders that PowerSearch indexes for semantic search.</p>
        </div>
        <div className="flex gap-4">
          <button
            onClick={handleReindexAll}
            disabled={status?.is_indexing}
            className="flex items-center gap-2 px-4 py-2 bg-[#1e1e3a] hover:bg-[#2a2a4a] text-[#e8e8f0] border border-[#2a2a4a] rounded-lg font-medium transition-colors disabled:opacity-50"
          >
            <RefreshCw size={18} className={status?.is_indexing ? "animate-spin" : ""} />
            Rebuild All
          </button>
          <button
            onClick={handleAddFolder}
            disabled={status?.is_indexing}
            className="flex items-center gap-2 px-4 py-2 bg-[#6c5ce7] hover:bg-[#7e6ff0] text-white rounded-lg font-medium transition-colors shadow-[0_0_15px_rgba(108,92,231,0.3)] disabled:opacity-50"
          >
            <FolderPlus size={18} />
            Add Folder
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-[#ff4757]/10 border border-[#ff4757]/20 text-[#ff4757] rounded-lg flex items-center gap-3">
          <AlertCircle size={20} />
          {error}
        </div>
      )}

      {/* Indexing Status Card */}
      {status && (status.is_indexing || status.phase === 'error') && (
        <div className="mb-8 bg-[#16162a] border border-[#1e1e38] rounded-2xl p-6 shadow-card animate-fade-in relative overflow-hidden">
          {/* Progress bar background */}
          {status.is_indexing && (
            <div 
              className="absolute top-0 left-0 h-1 bg-gradient-to-r from-[#6c5ce7] to-[#00d68f] transition-all duration-500 ease-out"
              style={{ width: `${Math.max(5, status.progress)}%` }}
            />
          )}
          
          <div className="flex justify-between items-center">
            <div>
              <h3 className="text-lg font-semibold text-[#e8e8f0] flex items-center gap-2">
                {status.is_indexing ? (
                  <>
                    <RefreshCw size={18} className="text-[#6c5ce7] animate-spin" />
                    Indexing in progress...
                  </>
                ) : (
                  <>
                    <AlertCircle size={18} className="text-[#ff4757]" />
                    Indexing failed
                  </>
                )}
              </h3>
              <p className="text-[#9090b0] text-sm mt-1">
                {status.current_folder || 'Initializing...'}
              </p>
            </div>
            
            {status.is_indexing && (
              <div className="text-right">
                <div className="text-2xl font-bold text-[#e8e8f0]">
                  {status.progress.toFixed(1)}%
                </div>
                <div className="text-[#9090b0] text-sm capitalize">
                  {status.phase} phase
                </div>
              </div>
            )}
          </div>
          
          {status.phase === 'error' && (
            <div className="mt-4 p-3 bg-[#ff4757]/10 text-[#ff4757] rounded-lg text-sm">
              {status.error_message}
            </div>
          )}
        </div>
      )}

      {/* Folders List */}
      <div className="flex-1 bg-[#12121a] border border-[#1e1e38] rounded-2xl overflow-hidden flex flex-col shadow-card">
        <div className="p-4 border-b border-[#1e1e38] bg-[#16162a]">
          <h3 className="font-semibold text-[#e8e8f0]">Indexed Folders</h3>
        </div>
        
        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          {isLoading ? (
            <div className="flex justify-center items-center h-full text-[#606080]">
              <RefreshCw className="animate-spin mr-2" size={20} /> Loading...
            </div>
          ) : folders.length === 0 ? (
            <div className="flex flex-col justify-center items-center h-full text-[#606080]">
              <Database size={48} className="mb-4 opacity-20" />
              <p className="text-lg">No folders indexed yet.</p>
              <p className="text-sm mt-1">Add a folder to start searching your files.</p>
            </div>
          ) : (
            folders.map((folder, idx) => (
              <div 
                key={idx} 
                className="flex items-center justify-between p-4 bg-[#1a1a2e] border border-[#2a2a4a] rounded-xl hover:bg-[#1e1e3a] transition-colors group"
              >
                <div className="flex items-center gap-4 truncate">
                  <div className={`p-2 rounded-lg ${folder.exists ? 'bg-[#00d68f]/10 text-[#00d68f]' : 'bg-[#ff4757]/10 text-[#ff4757]'}`}>
                    {folder.exists ? <CheckCircle2 size={20} /> : <AlertCircle size={20} />}
                  </div>
                  <div className="truncate">
                    <div className="font-medium text-[#e8e8f0] truncate" title={folder.path}>
                      {folder.path}
                    </div>
                    {!folder.exists && (
                      <div className="text-[#ff4757] text-sm mt-0.5">Folder not found or inaccessible</div>
                    )}
                  </div>
                </div>
                
                <button
                  onClick={() => handleRemoveFolder(folder.path)}
                  disabled={status?.is_indexing}
                  className="p-2 text-[#606080] hover:text-[#ff4757] hover:bg-[#ff4757]/10 rounded-lg transition-colors opacity-0 group-hover:opacity-100 disabled:opacity-0 focus:opacity-100"
                  title="Remove from index"
                >
                  <Trash2 size={18} />
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
