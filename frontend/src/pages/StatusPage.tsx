import { useState, useEffect } from 'react';
import { Cpu, HardDrive, RefreshCw, Camera, Clock, Layers } from 'lucide-react';
import { getSystemInfo, getScreenshot } from '../services/api';

function StatBar({ label, value }: { label: string; value: number }) {
  const getBarColor = (val: number) => {
    if (val > 85) return 'bg-rose-500';
    if (val > 65) return 'bg-amber-400';
    return 'bg-indigo-500';
  };

  return (
    <div className="space-y-1.5">
      <div className="flex justify-between items-center text-xs">
        <span className="text-zinc-400 font-medium">{label}</span>
        <span className="font-mono text-zinc-200 font-semibold">{value.toFixed(1)}%</span>
      </div>
      <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden">
        <div
          className={`h-full ${getBarColor(value)} rounded-full transition-all duration-500`}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
    </div>
  );
}

export default function StatusPage() {
  const [info, setInfo] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [screenshot, setScreenshot] = useState<string | null>(null);
  const [screenshotLoading, setScreenshotLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const fetchInfo = async () => {
    try {
      setLoading(true);
      const data = await getSystemInfo();
      setInfo(data);
      setLastUpdated(new Date());
      setError('');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const takeScreenshot = async () => {
    setScreenshotLoading(true);
    try {
      const data = await getScreenshot();
      if (data.image_base64) {
        setScreenshot(data.image_base64);
      } else {
        alert('Screenshot failed: ' + (data.error || 'Unknown error'));
      }
    } catch (e: any) {
      alert('Screenshot error: ' + e.message);
    } finally {
      setScreenshotLoading(false);
    }
  };

  useEffect(() => {
    fetchInfo();
    const interval = setInterval(fetchInfo, 10000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="p-4 sm:p-6 max-w-4xl mx-auto space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-zinc-850 pb-4">
        <div>
          <h2 className="text-lg sm:text-xl font-semibold text-white tracking-tight">System Status</h2>
          <p className="text-xs text-zinc-500 mt-0.5">Real-time hardware metrics and display monitor</p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={takeScreenshot}
            disabled={screenshotLoading}
            className="btn-ghost flex items-center gap-1.5 text-xs py-1.5 px-3"
            type="button"
          >
            <Camera className="w-3.5 h-3.5" />
            <span>{screenshotLoading ? 'Capturing...' : 'Capture Display'}</span>
          </button>
          <button
            onClick={fetchInfo}
            disabled={loading}
            className="btn-ghost flex items-center gap-1.5 text-xs py-1.5 px-3"
            type="button"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-rose-950/20 border border-rose-900/50 text-rose-300 px-4 py-3 rounded-xl text-xs flex items-center gap-2">
          <span>Failed to load system metrics: {error}</span>
        </div>
      )}

      {lastUpdated && (
        <div className="flex items-center gap-1.5 text-[11px] text-zinc-500 font-sans">
          <Clock className="w-3 h-3" />
          <span>Last polled at {lastUpdated.toLocaleTimeString()}</span>
        </div>
      )}

      {/* Screenshot Preview Card */}
      {screenshot && (
        <div className="bg-zinc-900/80 border border-zinc-800 rounded-2xl p-4 shadow-xl">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-zinc-300 uppercase tracking-wider">Active Display Stream</h3>
            <button
              onClick={() => setScreenshot(null)}
              className="text-xs text-zinc-500 hover:text-zinc-300"
              type="button"
            >
              Close
            </button>
          </div>
          <img
            src={`data:image/png;base64,${screenshot}`}
            alt="Current Desktop"
            className="w-full rounded-xl border border-zinc-800/80 max-h-96 object-contain bg-black cursor-pointer shadow-inner"
            onClick={() => setScreenshot(null)}
          />
        </div>
      )}

      {info && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* CPU Metric Card */}
          <div className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
                  <Cpu className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-zinc-100">Processor</h3>
                  <p className="text-[11px] text-zinc-500">Host CPU Utilization</p>
                </div>
              </div>
              <span className="font-mono text-sm font-semibold text-indigo-400">
                {(info.cpu?.percent || 0).toFixed(1)}%
              </span>
            </div>

            <StatBar label="Core Load" value={info.cpu?.percent || 0} />

            <div className="grid grid-cols-2 gap-3 pt-2 border-t border-zinc-850">
              <div className="bg-zinc-950/60 p-2.5 rounded-xl border border-zinc-850">
                <span className="text-[10px] uppercase tracking-wider text-zinc-500 block">Physical Cores</span>
                <span className="text-sm font-medium text-zinc-200">{info.cpu?.cores || 'N/A'}</span>
              </div>
              <div className="bg-zinc-950/60 p-2.5 rounded-xl border border-zinc-850">
                <span className="text-[10px] uppercase tracking-wider text-zinc-500 block">Logical Cores</span>
                <span className="text-sm font-medium text-zinc-200">{info.cpu?.logical_cores || 'N/A'}</span>
              </div>
            </div>
          </div>

          {/* Memory Metric Card */}
          <div className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
                  <Layers className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-zinc-100">Memory</h3>
                  <p className="text-[11px] text-zinc-500">System RAM Allocation</p>
                </div>
              </div>
              <span className="font-mono text-sm font-semibold text-blue-400">
                {(info.memory?.percent || 0).toFixed(1)}%
              </span>
            </div>

            <StatBar label="RAM Usage" value={info.memory?.percent || 0} />

            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-zinc-850">
              <div className="bg-zinc-950/60 p-2 rounded-xl border border-zinc-850 text-center">
                <span className="text-[9px] uppercase tracking-wider text-zinc-500 block">Total</span>
                <span className="text-xs font-medium text-zinc-200">{info.memory?.total || 'N/A'}</span>
              </div>
              <div className="bg-zinc-950/60 p-2 rounded-xl border border-zinc-850 text-center">
                <span className="text-[9px] uppercase tracking-wider text-zinc-500 block">Used</span>
                <span className="text-xs font-medium text-zinc-200">{info.memory?.used || 'N/A'}</span>
              </div>
              <div className="bg-zinc-950/60 p-2 rounded-xl border border-zinc-850 text-center">
                <span className="text-[9px] uppercase tracking-wider text-zinc-500 block">Available</span>
                <span className="text-xs font-medium text-zinc-200">{info.memory?.available || 'N/A'}</span>
              </div>
            </div>
          </div>

          {/* Storage Metric Card */}
          <div className="bg-zinc-900/70 border border-zinc-800/80 rounded-2xl p-5 shadow-sm space-y-4 md:col-span-2">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                <HardDrive className="w-4 h-4" />
              </div>
              <div>
                <h3 className="text-sm font-semibold text-zinc-100">Storage Volumes</h3>
                <p className="text-[11px] text-zinc-500">Available physical disk partitions</p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
              {(info.disks || []).slice(0, 4).map((disk: any, i: number) => (
                <div key={i} className="bg-zinc-950/70 p-3.5 rounded-xl border border-zinc-850 space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-xs font-medium text-zinc-200 font-mono">
                      {disk.device} <span className="text-zinc-500 font-sans text-[10px]">({disk.fstype})</span>
                    </span>
                    <span className="text-xs font-mono font-semibold text-emerald-400">{disk.percent}%</span>
                  </div>

                  <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 rounded-full transition-all"
                      style={{ width: `${Math.min(disk.percent, 100)}%` }}
                    />
                  </div>

                  <div className="flex justify-between text-[10px] text-zinc-400 font-sans">
                    <span>{disk.used} used</span>
                    <span>{disk.free} free of {disk.total}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {loading && !info && (
        <div className="flex items-center justify-center py-20">
          <div className="w-6 h-6 border-2 border-indigo-500/20 border-t-indigo-500 rounded-full animate-spin" />
        </div>
      )}
    </div>
  );
}
