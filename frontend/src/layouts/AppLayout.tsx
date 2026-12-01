import { useState, useEffect } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { Search, Home, Database, Settings, Copy, Loader2, AlertCircle } from 'lucide-react';
import { api } from '../services/api';

// 150 attempts × 200 ms = 30 seconds. Polling quickly means the UI unlocks
// as soon as FastAPI binds port 44557 instead of waiting up to a full second.
const MAX_BACKEND_ATTEMPTS = 150;
const BACKEND_CONNECTION_ERROR =
  'Could not connect to PowerSearch backend. Make sure the local server is running on port 44557.';

export default function AppLayout() {
  const [isBackendReady, setIsBackendReady] = useState(false);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    let mounted = true;
    let attempts = 0;

    const checkBackend = async () => {
      while (mounted) {
        const ready = await api.waitForBackend();
        if (!mounted) return;

        if (ready) {
          setConnectionError(null);
          setIsBackendReady(true);
          return;
        }

        attempts += 1;
        if (attempts >= MAX_BACKEND_ATTEMPTS) {
          setConnectionError(BACKEND_CONNECTION_ERROR);
          return;
        }

        // Poll every 200 ms for near-instant startup detection.
        await new Promise((resolve) => setTimeout(resolve, 200));
      }
    };

    checkBackend();
    return () => { mounted = false; };
  }, [retryKey]);

  const navItems = [
    { name: 'Dashboard', path: '/', icon: Home },
    { name: 'Search', path: '/search', icon: Search },
    { name: 'Index Manager', path: '/index-manager', icon: Database },
    { name: 'Duplicates', path: '/duplicates', icon: Copy },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  if (!isBackendReady) {
    return (
      <div className="flex flex-col items-center justify-center h-screen w-full bg-[#0a0a0f] text-[#e8e8f0]">
        <div className="flex flex-col items-center gap-6 p-8 bg-[#12121a] rounded-2xl border border-[#1e1e38] shadow-[0_0_30px_rgba(0,0,0,0.5)]">
          <div className="relative">
            <div className={`absolute inset-0 blur-xl opacity-20 rounded-full animate-pulse ${connectionError ? 'bg-[#ff4757]' : 'bg-[#6c5ce7]'}`} />
            <div className={`w-16 h-16 rounded-2xl flex items-center justify-center shadow-lg relative z-10 ${
              connectionError
                ? 'bg-gradient-to-br from-[#ff4757] to-[#ff6b7a]'
                : 'bg-gradient-to-br from-[#6c5ce7] to-[#8c7cf0]'
            }`}>
              {connectionError
                ? <AlertCircle size={32} className="text-white" />
                : <Search size={32} className="text-white" />}
            </div>
          </div>
          {connectionError ? (
            <div className="text-center">
              <h2 className="text-2xl font-bold text-white mb-2">Connection Failed</h2>
              <p className="text-[#9090b0] max-w-sm mb-6">{connectionError}</p>
              <button
                type="button"
                onClick={() => {
                  setConnectionError(null);
                  setRetryKey((key) => key + 1);
                }}
                className="px-6 py-2.5 bg-[#6c5ce7] hover:bg-[#7e6ff0] text-white rounded-lg font-medium transition-colors shadow-[0_0_15px_rgba(108,92,231,0.3)]"
              >
                Retry Connection
              </button>
            </div>
          ) : (
            <div className="text-center">
              <h2 className="text-2xl font-bold text-white mb-2">Starting PowerSearch</h2>
              <p className="text-[#9090b0] max-w-sm mb-4">
                Initializing the local AI engine and preparing the models...
              </p>
              <div className="flex items-center justify-center gap-2 text-[#6c5ce7]">
                <Loader2 size={16} className="animate-spin" />
                <span className="text-sm font-medium">This may take up to 30 seconds</span>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen w-full bg-[#0a0a0f] text-[#e8e8f0]">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0 bg-[#12121a] border-r border-[#1e1e38] flex flex-col">
        <div className="h-16 flex items-center px-6 border-b border-[#1e1e38]">
          <div className="flex items-center gap-3 text-xl font-bold">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#6c5ce7] to-[#8c7cf0] flex items-center justify-center shadow-[0_0_15px_rgba(108,92,231,0.4)]">
              <Search size={18} className="text-white" />
            </div>
            <span>PowerSearch</span>
          </div>
        </div>

        <nav className="flex-1 py-6 px-4 space-y-2 overflow-y-auto">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 ${
                  isActive
                    ? 'bg-[#6c5ce7] text-white shadow-[0_4px_12px_rgba(108,92,231,0.3)]'
                    : 'text-[#9090b0] hover:bg-[#1e1e3a] hover:text-[#e8e8f0]'
                }`
              }
            >
              <item.icon size={20} />
              <span className="font-medium">{item.name}</span>
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto relative">
        <Outlet />
      </main>
    </div>
  );
}
