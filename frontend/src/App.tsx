import { Routes, Route } from 'react-router-dom';
import AppLayout from './layouts/AppLayout';

// Placeholder Pages
const DashboardPage = () => <div className="p-8"><h1 className="text-3xl font-bold">Dashboard</h1></div>;
const SearchPage = () => <div className="p-8"><h1 className="text-3xl font-bold">Search</h1></div>;
const IndexManagerPage = () => <div className="p-8"><h1 className="text-3xl font-bold">Index Manager</h1></div>;
const DuplicatesPage = () => <div className="p-8"><h1 className="text-3xl font-bold">Duplicates</h1></div>;
const SettingsPage = () => <div className="p-8"><h1 className="text-3xl font-bold">Settings</h1></div>;

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="index-manager" element={<IndexManagerPage />} />
        <Route path="duplicates" element={<DuplicatesPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
