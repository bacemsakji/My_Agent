import { useState, useEffect } from 'react';
import { Save, Check, Globe, FolderLock, Cpu, ShieldAlert } from 'lucide-react';
import { getSettings } from '../services/api';

export default function SettingsPage() {
  const [settings, setSettings] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [localSettings, setLocalSettings] = useState({
    apiUrl: localStorage.getItem('sakji_api_url') || 'http://localhost:8888',
  });

  useEffect(() => {
    getSettings()
      .then(data => { setSettings(data); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  const handleSaveLocal = () => {
    localStorage.setItem('sakji_api_url', localSettings.apiUrl);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-6 h-6 border-2 border-indigo-500/20 border-t-indigo-500 rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="p-4 sm:p-6 max-w-4xl mx-auto space-y-6">
      <div className="border-b border-zinc-850 pb-4">
        <h2 className="text-lg sm:text-xl font-semibold text-white tracking-tight">Settings</h2>
        <p className="text-xs text-zinc-500 mt-0.5">Configure endpoints, model limits, and security parameters</p>
      </div>

      {/* Network Connection */}
      <section className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 space-y-4 shadow-sm">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
            <Globe className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-zinc-100">Backend Connection</h3>
            <p className="text-[11px] text-zinc-500">API and WebSocket endpoint target</p>
          </div>
        </div>

        <div className="space-y-3">
          <div>
            <label className="text-xs text-zinc-400 block mb-1.5 font-medium">Backend Base URL</label>
            <input
              type="text"
              value={localSettings.apiUrl}
              onChange={e => setLocalSettings(s => ({ ...s, apiUrl: e.target.value }))}
              className="input-field"
              placeholder="http://localhost:8888"
            />
            <p className="text-[11px] text-zinc-500 mt-1.5">
              Default is port 8888. For mobile remote access, enter your Tailscale IP (e.g. http://100.x.x.x:8888).
            </p>
          </div>

          <button
            onClick={handleSaveLocal}
            className="btn-primary flex items-center gap-1.5 text-xs py-2 px-3.5"
            type="button"
          >
            {saved ? <Check className="w-3.5 h-3.5" /> : <Save className="w-3.5 h-3.5" />}
            <span>{saved ? 'Settings Saved' : 'Save Connection'}</span>
          </button>
        </div>
      </section>

      {/* AI Model Runtime */}
      {settings && (
        <section className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 space-y-4 shadow-sm">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <Cpu className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-zinc-100">Model Configuration</h3>
              <p className="text-[11px] text-zinc-500">Local inference runtime (configured via .env)</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="bg-zinc-950/60 p-3 rounded-xl border border-zinc-850">
              <span className="text-[10px] uppercase tracking-wider text-zinc-500 block mb-0.5">Ollama Server</span>
              <p className="font-mono text-zinc-200">{settings.ollama_url}</p>
            </div>
            <div className="bg-zinc-950/60 p-3 rounded-xl border border-zinc-850">
              <span className="text-[10px] uppercase tracking-wider text-zinc-500 block mb-0.5">Active Model</span>
              <p className="font-mono text-zinc-200">{settings.ollama_model}</p>
            </div>
            <div className="bg-zinc-950/60 p-3 rounded-xl border border-zinc-850">
              <span className="text-[10px] uppercase tracking-wider text-zinc-500 block mb-0.5">Sampling Temperature</span>
              <p className="font-mono text-zinc-200">{settings.ollama_temperature}</p>
            </div>
            <div className="bg-zinc-950/60 p-3 rounded-xl border border-zinc-850">
              <span className="text-[10px] uppercase tracking-wider text-zinc-500 block mb-0.5">Tool Calling Turns</span>
              <p className="font-mono text-zinc-200">{settings.max_tool_calls_per_turn}</p>
            </div>
          </div>
        </section>
      )}

      {/* Allowed Directories */}
      {settings?.allowed_directories && (
        <section className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 space-y-4 shadow-sm">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
              <FolderLock className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-zinc-100">Filesystem Allowlist</h3>
              <p className="text-[11px] text-zinc-500">Accessible directory roots</p>
            </div>
          </div>

          <div className="space-y-1.5">
            {settings.allowed_directories.map((dir: string, i: number) => (
              <div key={i} className="flex items-center gap-2 bg-zinc-950/60 rounded-lg px-3 py-2 border border-zinc-850 text-xs">
                <span className="font-mono text-zinc-300 truncate">{dir}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Security notice */}
      <section className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 space-y-3 shadow-sm">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
            <ShieldAlert className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-zinc-100">Security Policies</h3>
            <p className="text-[11px] text-zinc-500">Active protection boundaries</p>
          </div>
        </div>

        <ul className="text-xs text-zinc-400 space-y-1.5 list-disc pl-5 leading-relaxed font-sans">
          <li>JWT Bearer token verification enforced on all endpoints</li>
          <li>Path traversal prevention with strict boundary resolution</li>
          <li>PowerShell command allowlist with dangerous instruction filters</li>
          <li>Automated audit logging of all tool calls in SQLite</li>
          <li className="text-amber-400/90 font-medium">Remember to update ADMIN_PASSWORD in your .env file before remote access</li>
        </ul>
      </section>
    </div>
  );
}
