import { useState, useEffect } from 'react';
import { Settings as SettingsIcon, Save, RefreshCw, AlertCircle, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import type { Settings } from '../types/api';

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    const fetchSettings = async () => {
      try {
        const data = await api.getSettings();
        setSettings(data);
      } catch (err: any) {
        setMessage({ type: 'error', text: err.message || 'Failed to load settings' });
      } finally {
        setIsLoading(false);
      }
    };
    fetchSettings();
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    if (!settings) return;
    
    const { name, value, type } = e.target;
    
    // Parse numbers
    let parsedValue: string | number = value;
    if (type === 'number') {
      parsedValue = parseInt(value, 10);
    }
    
    setSettings({
      ...settings,
      [name]: parsedValue
    });
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    
    setIsSaving(true);
    setMessage(null);
    
    try {
      const response = await api.updateSettings(settings);
      setSettings(response.settings);
      setMessage({ type: 'success', text: 'Settings saved successfully' });
      
      // Auto-hide success message
      setTimeout(() => setMessage(null), 3000);
    } catch (err: any) {
      setMessage({ type: 'error', text: err.message || 'Failed to save settings' });
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-full items-center justify-center text-[#606080]">
        <RefreshCw className="animate-spin mr-3" size={24} />
        <span className="text-lg">Loading Settings...</span>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-4xl mx-auto h-full overflow-y-auto">
      <div className="mb-10 animate-slide-in">
        <h1 className="text-3xl font-bold text-[#e8e8f0] flex items-center gap-3">
          <SettingsIcon className="text-[#6c5ce7]" /> Settings
        </h1>
        <p className="text-[#9090b0] mt-2">Configure PowerSearch indexing and search behavior.</p>
      </div>

      {message && (
        <div className={`mb-8 p-4 rounded-xl flex items-center gap-3 border animate-fade-in ${
          message.type === 'success' 
            ? 'bg-[#00d68f]/10 border-[#00d68f]/20 text-[#00d68f]' 
            : 'bg-[#ff4757]/10 border-[#ff4757]/20 text-[#ff4757]'
        }`}>
          {message.type === 'success' ? <CheckCircle2 size={20} /> : <AlertCircle size={20} />}
          {message.text}
        </div>
      )}

      {settings && (
        <form onSubmit={handleSave} className="space-y-8 animate-fade-in">
          
          {/* Indexing Settings */}
          <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card">
            <h3 className="text-xl font-bold text-[#e8e8f0] mb-6 flex items-center gap-2 border-b border-[#1e1e38] pb-4">
              Indexing Configuration
            </h3>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <label className="block text-sm font-medium text-[#9090b0]">
                  Embedding Model
                </label>
                <select
                  name="embedding_model"
                  value={settings.embedding_model}
                  onChange={handleChange}
                  className="w-full bg-[#1a1a2e] border border-[#2a2a4a] rounded-lg p-3 text-[#e8e8f0] focus:outline-none focus:ring-2 focus:ring-[#6c5ce7] focus:border-transparent transition-all"
                >
                  <option value="all-MiniLM-L6-v2">all-MiniLM-L6-v2 (Default, Fast, 384-dim)</option>
                  <option value="all-mpnet-base-v2">all-mpnet-base-v2 (Slower, Better, 768-dim)</option>
                </select>
                <p className="text-xs text-[#606080]">Model used to generate vector embeddings.</p>
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[#9090b0]">
                  Max Scan Depth
                </label>
                <input
                  type="number"
                  name="max_depth"
                  min="1"
                  max="20"
                  value={settings.max_depth}
                  onChange={handleChange}
                  className="w-full bg-[#1a1a2e] border border-[#2a2a4a] rounded-lg p-3 text-[#e8e8f0] focus:outline-none focus:ring-2 focus:ring-[#6c5ce7] focus:border-transparent transition-all"
                />
                <p className="text-xs text-[#606080]">How many folder levels deep to scan.</p>
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[#9090b0]">
                  Extraction Limit (Chars)
                </label>
                <input
                  type="number"
                  name="max_chars"
                  min="1000"
                  max="1000000"
                  step="1000"
                  value={settings.max_chars}
                  onChange={handleChange}
                  className="w-full bg-[#1a1a2e] border border-[#2a2a4a] rounded-lg p-3 text-[#e8e8f0] focus:outline-none focus:ring-2 focus:ring-[#6c5ce7] focus:border-transparent transition-all"
                />
                <p className="text-xs text-[#606080]">Max characters extracted per file to prevent memory issues.</p>
              </div>

              <div className="space-y-2">
                <label className="block text-sm font-medium text-[#9090b0]">
                  Embedding Batch Size
                </label>
                <input
                  type="number"
                  name="batch_size"
                  min="1"
                  max="256"
                  value={settings.batch_size}
                  onChange={handleChange}
                  className="w-full bg-[#1a1a2e] border border-[#2a2a4a] rounded-lg p-3 text-[#e8e8f0] focus:outline-none focus:ring-2 focus:ring-[#6c5ce7] focus:border-transparent transition-all"
                />
                <p className="text-xs text-[#606080]">Texts processed in parallel during embedding.</p>
              </div>
            </div>
          </div>

          {/* System Settings */}
          <div className="bg-[#12121a] border border-[#1e1e38] rounded-2xl p-6 shadow-card">
            <h3 className="text-xl font-bold text-[#e8e8f0] mb-6 flex items-center gap-2 border-b border-[#1e1e38] pb-4">
              System Settings
            </h3>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2 md:col-span-2">
                <label className="block text-sm font-medium text-[#9090b0]">
                  Storage Location
                </label>
                <input
                  type="text"
                  name="storage_location"
                  value={settings.storage_location}
                  readOnly
                  className="w-full bg-[#1a1a2e] border border-[#2a2a4a] rounded-lg p-3 text-[#606080] cursor-not-allowed"
                />
                <p className="text-xs text-[#606080]">Directory where the vector index and config are stored.</p>
              </div>
            </div>
          </div>

          <div className="flex justify-end pt-4 pb-12">
            <button
              type="submit"
              disabled={isSaving}
              className="flex items-center gap-2 px-6 py-3 bg-[#6c5ce7] hover:bg-[#7e6ff0] text-white rounded-xl font-medium transition-colors shadow-[0_0_15px_rgba(108,92,231,0.3)] disabled:opacity-50"
            >
              {isSaving ? (
                <>
                  <RefreshCw size={20} className="animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Save size={20} />
                  Save Settings
                </>
              )}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
