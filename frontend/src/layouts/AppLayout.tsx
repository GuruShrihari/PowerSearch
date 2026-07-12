import { NavLink, Outlet } from 'react-router-dom';
import { Search, Home, Database, Settings, Copy } from 'lucide-react';

export default function AppLayout() {
  const navItems = [
    { name: 'Dashboard', path: '/', icon: Home },
    { name: 'Search', path: '/search', icon: Search },
    { name: 'Index Manager', path: '/index-manager', icon: Database },
    { name: 'Duplicates', path: '/duplicates', icon: Copy },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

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
