import { useState } from 'react';
import { Copy, FolderSearch, ExternalLink, Folder, AlertCircle, FileIcon } from 'lucide-react';
import { api } from '../services/api';
import type { DuplicateScanResponse } from '../types/api';
import { open as openDialog } from '@tauri-apps/plugin-dialog';
import { open as openFile } from '@tauri-apps/plugin-shell';

export default function DuplicatesPage() {
  const [isScanning, setIsScanning] = useState(false);
  const [result, setResult] = useState<DuplicateScanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleScan = async () => {
    try {
      const selectedPath = await openDialog({
        directory: true,
        multiple: false,
        title: 'Select Folder to Scan for Duplicates',
      });

      if (selectedPath && typeof selectedPath === 'string') {
        setIsScanning(true);
        setError(null);
        setResult(null);
        const data = await api.scanDuplicates(selectedPath);
        setResult(data);
      }
    } catch (err: any) {
      setError(err.message || 'Scan failed');
    } finally {
      setIsScanning(false);
    }
  };

  const handleOpenFile = async (path: string) => {
    try {
      await openFile(path);
    } catch (err) {
      console.error('Failed to open file:', err);
    }
  };

  const handleRevealInFolder = async (path: string) => {
    try {
      const lastSlash = Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'));
      const dir = lastSlash >= 0 ? path.substring(0, lastSlash) : path;
      await openFile(dir);
    } catch (err) {
      console.error('Failed to reveal file:', err);
    }
  };

  // Helper to format bytes
  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="p-8 max-w-5xl mx-auto flex flex-col h-full bg-[#0a0a0f]">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-[#e8e8f0] flex items-center gap-3">
            <Copy className="text-[#6c5ce7]" /> Duplicate Detector
          </h1>
          <p className="text-[#9090b0] mt-2">Find and manage duplicate files in any folder based on their exact content.</p>
        </div>
        <button
          onClick={handleScan}
          disabled={isScanning}
          className="flex items-center gap-2 px-4 py-2 bg-[#6c5ce7] hover:bg-[#7e6ff0] text-white rounded-lg font-medium transition-colors shadow-[0_0_15px_rgba(108,92,231,0.3)] disabled:opacity-50"
        >
          {isScanning ? (
            <>
              <FolderSearch size={18} className="animate-spin" />
              Scanning...
            </>
          ) : (
            <>
              <FolderSearch size={18} />
              Scan Folder
            </>
          )}
        </button>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-[#ff4757]/10 border border-[#ff4757]/20 text-[#ff4757] rounded-lg flex items-center gap-3">
          <AlertCircle size={20} />
          {error}
        </div>
      )}

      {result && (
        <div className="mb-8 grid grid-cols-3 gap-4">
          <div className="bg-[#16162a] p-4 rounded-xl border border-[#1e1e38]">
            <div className="text-[#606080] text-sm mb-1">Duplicate Groups</div>
            <div className="text-2xl font-bold text-[#e8e8f0]">{result.total_groups}</div>
          </div>
          <div className="bg-[#16162a] p-4 rounded-xl border border-[#1e1e38]">
            <div className="text-[#606080] text-sm mb-1">Total Duplicate Files</div>
            <div className="text-2xl font-bold text-[#e8e8f0]">{result.total_duplicate_files}</div>
          </div>
          <div className="bg-[#16162a] p-4 rounded-xl border border-[#1e1e38]">
            <div className="text-[#606080] text-sm mb-1">Wasted Space</div>
            <div className="text-2xl font-bold text-[#ff4757]">{formatBytes(result.total_wasted_bytes)}</div>
          </div>
        </div>
      )}

      <div className="flex-1 bg-[#12121a] border border-[#1e1e38] rounded-2xl overflow-hidden flex flex-col shadow-card">
        <div className="p-4 border-b border-[#1e1e38] bg-[#16162a] flex justify-between items-center">
          <h3 className="font-semibold text-[#e8e8f0]">
            {result ? `Results for ${result.folder_path}` : 'No scan results'}
          </h3>
        </div>
        
        <div className="flex-1 overflow-y-auto p-4 space-y-6">
          {!result && !isScanning && (
            <div className="flex flex-col justify-center items-center h-full text-[#606080]">
              <Copy size={48} className="mb-4 opacity-20" />
              <p className="text-lg">Select a folder to scan for duplicates.</p>
            </div>
          )}

          {isScanning && (
            <div className="flex flex-col justify-center items-center h-full text-[#6c5ce7]">
              <FolderSearch size={48} className="mb-4 animate-pulse-soft" />
              <p className="text-lg">Scanning folder...</p>
              <p className="text-[#606080] text-sm mt-2">This might take a while depending on folder size.</p>
            </div>
          )}

          {result?.duplicate_groups.length === 0 && (
            <div className="flex flex-col justify-center items-center h-full text-[#00d68f]">
              <div className="w-16 h-16 rounded-full bg-[#00d68f]/10 flex items-center justify-center mb-4">
                <Copy size={32} />
              </div>
              <p className="text-lg font-medium">No duplicates found!</p>
              <p className="text-[#9090b0] text-sm mt-1">Your folder is clean.</p>
            </div>
          )}

          {result?.duplicate_groups.map((group, idx) => (
            <div key={idx} className="bg-[#1a1a2e] border border-[#2a2a4a] rounded-xl overflow-hidden">
              <div className="p-3 bg-[#1e1e3a] border-b border-[#2a2a4a] flex justify-between items-center">
                <div className="flex items-center gap-3">
                  <span className="bg-[#ff4757]/20 text-[#ff4757] px-2 py-0.5 rounded text-sm font-medium">
                    {group.count} files
                  </span>
                  <span className="text-[#9090b0] text-sm font-mono truncate max-w-xs" title={group.file_hash}>
                    Hash: {group.file_hash.substring(0, 12)}...
                  </span>
                </div>
                <div className="text-[#e8e8f0] font-medium text-sm">
                  Size: {formatBytes(group.size_bytes)}
                </div>
              </div>
              <div className="divide-y divide-[#2a2a4a]">
                {group.file_paths.map((path, pathIdx) => (
                  <div key={pathIdx} className="p-3 flex items-center justify-between hover:bg-[#1e1e3a] transition-colors group/item">
                    <div className="flex items-center gap-3 truncate max-w-xl">
                      <FileIcon size={16} className="text-[#606080] flex-shrink-0" />
                      <span className="text-[#e8e8f0] text-sm truncate" title={path}>
                        {path}
                      </span>
                    </div>
                    <div className="flex gap-2 opacity-0 group-hover/item:opacity-100 transition-opacity">
                      <button
                        onClick={() => handleOpenFile(path)}
                        className="p-1.5 text-[#6c5ce7] hover:bg-[#6c5ce7]/10 rounded"
                        title="Open File"
                      >
                        <ExternalLink size={16} />
                      </button>
                      <button
                        onClick={() => handleRevealInFolder(path)}
                        className="p-1.5 text-[#e8e8f0] hover:bg-[#2a2a4a] rounded border border-transparent hover:border-[#2a2a4a]"
                        title="Show in Folder"
                      >
                        <Folder size={16} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
