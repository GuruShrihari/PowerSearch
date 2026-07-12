import { useState, useEffect } from 'react';
import { Search as SearchIcon, FileText, Folder, ExternalLink, File, FileIcon } from 'lucide-react';
import { api } from '../services/api';
import { SearchResultItem } from '../types/api';
import { open } from '@tauri-apps/plugin-shell';

export default function SearchPage() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [selectedResult, setSelectedResult] = useState<SearchResultItem | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!query.trim()) {
      setResults([]);
      setSelectedResult(null);
      return;
    }

    setIsSearching(true);
    setError(null);
    try {
      const response = await api.search(query);
      setResults(response.results);
      if (response.results.length > 0 && !selectedResult) {
        setSelectedResult(response.results[0]);
      } else if (response.results.length === 0) {
        setSelectedResult(null);
      }
    } catch (err: any) {
      setError(err.message || 'Search failed');
    } finally {
      setIsSearching(false);
    }
  };

  const openFile = async (path: string) => {
    try {
      await open(path);
    } catch (err) {
      console.error('Failed to open file:', err);
    }
  };

  const revealInFolder = async (path: string) => {
    try {
      // Open the parent directory
      const lastSlash = Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\'));
      const dir = lastSlash >= 0 ? path.substring(0, lastSlash) : path;
      await open(dir);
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

  // Helper for icons based on extension
  const getFileIcon = (extension: string) => {
    if (extension === '.pdf') return <FileText className="text-red-400" size={24} />;
    if (extension === '.docx') return <FileText className="text-blue-400" size={24} />;
    return <FileText className="text-gray-400" size={24} />;
  };

  return (
    <div className="flex flex-col h-full bg-[#0a0a0f]">
      {/* Search Header */}
      <div className="flex-shrink-0 p-6 border-b border-[#1e1e38] bg-[#12121a] shadow-sm z-10">
        <form onSubmit={handleSearch} className="relative max-w-3xl mx-auto">
          <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
            <SearchIcon className="text-[#9090b0]" size={20} />
          </div>
          <input
            type="text"
            className="w-full bg-[#1e1e3a] border border-[#2a2a4a] rounded-xl py-3 pl-12 pr-4 text-[#e8e8f0] placeholder-[#606080] focus:outline-none focus:ring-2 focus:ring-[#6c5ce7] focus:border-transparent transition-all shadow-inner"
            placeholder="Search for concepts, facts, or topics..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button
            type="submit"
            disabled={isSearching}
            className="absolute inset-y-2 right-2 px-4 bg-[#6c5ce7] hover:bg-[#7e6ff0] text-white rounded-lg font-medium transition-colors disabled:opacity-50"
          >
            {isSearching ? 'Searching...' : 'Search'}
          </button>
        </form>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex overflow-hidden">
        
        {/* Results List */}
        <div className="w-1/3 flex-shrink-0 border-r border-[#1e1e38] overflow-y-auto bg-[#0a0a0f]">
          {error && (
            <div className="p-4 m-4 bg-[#ff4757]/10 border border-[#ff4757]/20 text-[#ff4757] rounded-lg">
              {error}
            </div>
          )}

          {!isSearching && results.length === 0 && query && !error && (
            <div className="p-8 text-center text-[#9090b0]">
              <SearchIcon className="mx-auto mb-4 opacity-50" size={48} />
              <p>No results found for "{query}"</p>
            </div>
          )}

          {!isSearching && results.length === 0 && !query && (
            <div className="p-8 text-center text-[#606080]">
              <p>Enter a query to start searching</p>
            </div>
          )}

          <div className="p-2 space-y-1">
            {results.map((result, idx) => (
              <button
                key={idx}
                onClick={() => setSelectedResult(result)}
                className={`w-full text-left p-4 rounded-xl transition-all duration-200 flex items-start gap-3 group ${
                  selectedResult?.file_path === result.file_path
                    ? 'bg-[#1e1e3a] shadow-md border-l-4 border-[#6c5ce7]'
                    : 'hover:bg-[#12121a] border-l-4 border-transparent'
                }`}
              >
                <div className="mt-1 flex-shrink-0">
                  {getFileIcon(result.metadata.extension)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-[#e8e8f0] truncate" title={result.metadata.name}>
                    {result.metadata.name}
                  </div>
                  <div className="text-sm text-[#9090b0] truncate mt-1" title={result.file_path}>
                    {result.file_path}
                  </div>
                  <div className="flex items-center gap-3 mt-2 text-xs font-medium">
                    <span className={`px-2 py-1 rounded bg-[#6c5ce7]/10 text-[#6c5ce7]`}>
                      {result.similarity_percent}% Match
                    </span>
                    <span className="text-[#606080]">{formatBytes(result.metadata.size)}</span>
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Preview Panel */}
        <div className="flex-1 bg-[#12121a] overflow-y-auto">
          {selectedResult ? (
            <div className="p-8 animate-fade-in">
              <div className="max-w-3xl mx-auto">
                
                {/* Header */}
                <div className="flex items-start justify-between mb-8 pb-8 border-b border-[#1e1e38]">
                  <div className="flex items-start gap-4">
                    <div className="p-3 bg-[#1e1e3a] rounded-xl shadow-sm">
                      {getFileIcon(selectedResult.metadata.extension)}
                    </div>
                    <div>
                      <h2 className="text-2xl font-bold text-[#e8e8f0] mb-2 break-all">
                        {selectedResult.metadata.name}
                      </h2>
                      <p className="text-[#9090b0] break-all">
                        {selectedResult.file_path}
                      </p>
                    </div>
                  </div>
                  
                  <div className="flex flex-col gap-2 flex-shrink-0 ml-4">
                    <button 
                      onClick={() => openFile(selectedResult.file_path)}
                      className="flex items-center justify-center gap-2 px-4 py-2 bg-[#6c5ce7] hover:bg-[#7e6ff0] text-white rounded-lg font-medium transition-colors shadow-[0_0_15px_rgba(108,92,231,0.3)]"
                    >
                      <ExternalLink size={16} /> Open File
                    </button>
                    <button 
                      onClick={() => revealInFolder(selectedResult.file_path)}
                      className="flex items-center justify-center gap-2 px-4 py-2 bg-[#1e1e3a] hover:bg-[#2a2a4a] text-[#e8e8f0] border border-[#2a2a4a] rounded-lg font-medium transition-colors"
                    >
                      <Folder size={16} /> Show in Folder
                    </button>
                  </div>
                </div>

                {/* Metadata Grid */}
                <div className="grid grid-cols-2 gap-4 mb-8">
                  <div className="bg-[#16162a] p-4 rounded-xl border border-[#1e1e38]">
                    <div className="text-[#606080] text-sm mb-1">Match Score</div>
                    <div className="text-xl font-bold text-[#e8e8f0]">
                      {selectedResult.similarity_percent}%
                    </div>
                  </div>
                  <div className="bg-[#16162a] p-4 rounded-xl border border-[#1e1e38]">
                    <div className="text-[#606080] text-sm mb-1">File Size</div>
                    <div className="text-xl font-bold text-[#e8e8f0]">
                      {formatBytes(selectedResult.metadata.size)}
                    </div>
                  </div>
                  <div className="bg-[#16162a] p-4 rounded-xl border border-[#1e1e38] col-span-2">
                    <div className="text-[#606080] text-sm mb-1">Last Accessed</div>
                    <div className="text-[#e8e8f0]">
                      {new Date(selectedResult.metadata.last_accessed).toLocaleString()}
                    </div>
                  </div>
                </div>

              </div>
            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-[#606080]">
              <FileIcon size={64} className="opacity-20 mb-4" />
              <p className="text-lg">Select a file to view details</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
