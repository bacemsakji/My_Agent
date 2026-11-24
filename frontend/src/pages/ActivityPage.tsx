import { useState, useEffect } from 'react';
import { Activity, Check, X, Clock, RefreshCw, Terminal } from 'lucide-react';
import { getActivity } from '../services/api';

interface ActivityLog {
  id: number;
  tool_name: string;
  success: boolean;
  execution_time_ms: number;
  created_at: string;
  error_message?: string;
}

export default function ActivityPage() {
  const [logs, setLogs] = useState<ActivityLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const data = await getActivity(100);
      setLogs(data);
      setError('');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 15000);
    return () => clearInterval(interval);
  }, []);

  const formatTime = (ms: number) => {
    if (ms < 1000) return `${ms.toFixed(0)} ms`;
    return `${(ms / 1000).toFixed(2)} s`;
  };

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  const successCount = logs.filter(l => l.success).length;
  const failCount = logs.filter(l => !l.success).length;

  return (
    <div className="p-4 sm:p-6 max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-zinc-850 pb-4">
        <div>
          <h2 className="text-lg sm:text-xl font-semibold text-white tracking-tight">Audit Trail</h2>
          <p className="text-xs text-zinc-500 mt-0.5">Live execution telemetry and tool history</p>
        </div>

        <button
          onClick={fetchLogs}
          disabled={loading}
          className="btn-ghost flex items-center gap-1.5 text-xs py-1.5 px-3 self-start sm:self-auto"
          type="button"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Aggregate Stats */}
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-4 text-center">
          <p className="text-2xl font-bold font-mono text-zinc-100">{logs.length}</p>
          <p className="text-[11px] font-medium text-zinc-500 uppercase tracking-wider mt-1">Total Actions</p>
        </div>
        <div className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-4 text-center">
          <p className="text-2xl font-bold font-mono text-emerald-400">{successCount}</p>
          <p className="text-[11px] font-medium text-zinc-500 uppercase tracking-wider mt-1">Succeeded</p>
        </div>
        <div className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-4 text-center">
          <p className="text-2xl font-bold font-mono text-rose-400">{failCount}</p>
          <p className="text-[11px] font-medium text-zinc-500 uppercase tracking-wider mt-1">Failed</p>
        </div>
      </div>

      {error && (
        <div className="bg-rose-950/20 border border-rose-900/50 text-rose-300 px-4 py-3 rounded-xl text-xs">
          Failed to fetch audit log: {error}
        </div>
      )}

      {/* Audit List */}
      <div className="space-y-2">
        {logs.length === 0 && !loading && (
          <div className="text-center py-16 text-zinc-500 space-y-2">
            <Activity className="w-8 h-8 mx-auto text-zinc-600" />
            <p className="text-xs">No tool executions recorded yet.</p>
          </div>
        )}

        {logs.map(log => (
          <div
            key={log.id}
            className="bg-zinc-900/70 border border-zinc-800/80 hover:border-zinc-700/80 rounded-xl p-3.5 transition-colors flex items-center justify-between gap-3 text-xs"
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <div className={`w-5 h-5 rounded-md flex items-center justify-center flex-shrink-0 ${
                log.success ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'
              }`}>
                {log.success ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />}
              </div>

              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <Terminal className="w-3 h-3 text-zinc-500 flex-shrink-0" />
                  <span className="font-mono font-medium text-zinc-200 truncate">{log.tool_name}</span>
                </div>
                {log.error_message && (
                  <p className="text-[11px] text-rose-400 truncate mt-0.5">{log.error_message}</p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-3 text-zinc-500 font-mono text-[11px] flex-shrink-0">
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3 opacity-60" />
                {formatTime(log.execution_time_ms)}
              </span>
              <span className="font-sans text-zinc-600">
                {formatDate(log.created_at)}
              </span>
            </div>
          </div>
        ))}
      </div>

      {loading && logs.length === 0 && (
        <div className="flex items-center justify-center py-20">
          <div className="w-6 h-6 border-2 border-indigo-500/20 border-t-indigo-500 rounded-full animate-spin" />
        </div>
      )}
    </div>
  );
}
