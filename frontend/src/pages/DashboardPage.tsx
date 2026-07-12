import { useState, useEffect } from 'react';
import { Home, Database, FileText, HardDrive, Clock, Search } from 'lucide-react';
import { api } from '../services/api';
import type { DashboardStats } from '../types/api';
import { Link } from 'react-router-dom';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await api.getDashboardStats();
        setStats(data);
      } catch (error) {
        console.error('Failed to fetch dashboard stats:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchStats();
    // Refresh stats periodically
    const interval = setInterval(fetchStats, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="p-8 max-w-6xl mx-auto h-full overflow-y-auto">
      <div className="mb-10 animate-slide-in">
        <h1 className="text-4xl font-bold text-[#e8e8f0] flex items-center gap-4">
          <Home className="text-[#6c5ce7]" size={36} /> Overview
        </h1>
        <p className="text-[#9090b0] mt-3 text-lg">Welcome to PowerSearch. Here's a summary of your indexed files.</p>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-3 gap-6 mb-10">
          {[1, 2, 3].map(i => (
            <div key={i} className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 h-32 animate-pulse"></div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-10 animate-fade-in">
          {/* Stats Cards */}
          <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card hover:shadow-elevated transition-shadow relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
              <FileText size={80} />
            </div>
            <div className="flex items-center gap-4 mb-4">
              <div className="w-12 h-12 rounded-xl bg-[#6c5ce7]/10 flex items-center justify-center text-[#6c5ce7]">
                <FileText size={24} />
              </div>
              <h3 className="text-lg font-semibold text-[#9090b0]">Indexed Files</h3>
            </div>
            <div className="text-4xl font-bold text-[#e8e8f0]">
              {stats?.indexed_files.toLocaleString()}
            </div>
          </div>

          <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card hover:shadow-elevated transition-shadow relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
              <Database size={80} />
            </div>
            <div className="flex items-center gap-4 mb-4">
              <div className="w-12 h-12 rounded-xl bg-[#00d68f]/10 flex items-center justify-center text-[#00d68f]">
                <Database size={24} />
              </div>
              <h3 className="text-lg font-semibold text-[#9090b0]">Indexed Folders</h3>
            </div>
            <div className="text-4xl font-bold text-[#e8e8f0]">
              {stats?.indexed_folders.toLocaleString()}
            </div>
          </div>

          <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card hover:shadow-elevated transition-shadow relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
              <HardDrive size={80} />
            </div>
            <div className="flex items-center gap-4 mb-4">
              <div className="w-12 h-12 rounded-xl bg-[#ffaa00]/10 flex items-center justify-center text-[#ffaa00]">
                <HardDrive size={24} />
              </div>
              <h3 className="text-lg font-semibold text-[#9090b0]">Database Size</h3>
            </div>
            <div className="text-4xl font-bold text-[#e8e8f0]">
              {stats?.database_size}
            </div>
          </div>
        </div>
      )}

      {/* Main Content Split */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 animate-fade-in" style={{ animationDelay: '0.1s' }}>
        
        {/* Quick Actions */}
        <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card">
          <h3 className="text-xl font-bold text-[#e8e8f0] mb-6 flex items-center gap-2">
            🚀 Quick Actions
          </h3>
          <div className="grid grid-cols-2 gap-4">
            <Link to="/search" className="flex flex-col items-center justify-center gap-3 p-6 bg-[#1a1a2e] border border-[#2a2a4a] hover:border-[#6c5ce7] rounded-xl transition-all group">
              <div className="w-14 h-14 rounded-full bg-[#6c5ce7]/20 flex items-center justify-center group-hover:scale-110 transition-transform">
                <Search size={28} className="text-[#6c5ce7]" />
              </div>
              <span className="font-medium text-[#e8e8f0]">Search Files</span>
            </Link>
            
            <Link to="/index-manager" className="flex flex-col items-center justify-center gap-3 p-6 bg-[#1a1a2e] border border-[#2a2a4a] hover:border-[#00d68f] rounded-xl transition-all group">
              <div className="w-14 h-14 rounded-full bg-[#00d68f]/20 flex items-center justify-center group-hover:scale-110 transition-transform">
                <Database size={28} className="text-[#00d68f]" />
              </div>
              <span className="font-medium text-[#e8e8f0]">Manage Index</span>
            </Link>
          </div>

          {stats?.last_index_time && (
            <div className="mt-6 flex items-center gap-2 text-sm text-[#9090b0] bg-[#1a1a2e] p-3 rounded-lg border border-[#1e1e38]">
              <Clock size={16} className="text-[#00d68f]" />
              Last indexed: {new Date(stats.last_index_time).toLocaleString()}
            </div>
          )}
        </div>

        {/* Recent Searches */}
        <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card flex flex-col">
          <h3 className="text-xl font-bold text-[#e8e8f0] mb-6 flex items-center gap-2">
            🕒 Recent Searches
          </h3>
          
          <div className="flex-1 overflow-y-auto">
            {!stats?.recent_searches || stats.recent_searches.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-[#606080]">
                <Search size={48} className="opacity-20 mb-3" />
                <p>No recent searches</p>
              </div>
            ) : (
              <div className="space-y-3">
                {stats.recent_searches.map((search, idx) => (
                  <div key={idx} className="flex items-center justify-between p-4 bg-[#1a1a2e] border border-[#2a2a4a] rounded-xl">
                    <div className="flex items-center gap-3">
                      <Search size={16} className="text-[#606080]" />
                      <span className="font-medium text-[#e8e8f0]">"{search.query}"</span>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-[#9090b0]">
                      <span className="bg-[#1e1e3a] px-2 py-1 rounded">
                        {search.results_count} results
                      </span>
                      <span>{new Date(search.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
