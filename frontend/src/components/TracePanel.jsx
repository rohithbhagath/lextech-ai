import { useState, useEffect } from 'react';
import { X, Play, ShieldAlert, Cpu, Terminal } from 'lucide-react';
import { api } from '../services/api';

export default function TracePanel({ sessionId, onClose }) {
  const [traces, setTraces] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchTraces = async () => {
      setIsLoading(true);
      setError('');
      try {
        const data = await api.getTrace(sessionId);
        setTraces(data || []);
      } catch (err) {
        console.error('Failed to load trace details', err);
        setError('Trace records not found for this execution session.');
      } finally {
        setIsLoading(false);
      }
    };

    if (sessionId) {
      fetchTraces();
    }
  }, [sessionId]);

  if (!sessionId) return null;

  return (
    <div className="w-96 bg-slate-900 border-l border-slate-800 flex flex-col h-screen overflow-hidden select-none">
      <div className="h-16 border-b border-slate-800 flex items-center justify-between px-6">
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-indigo-400" />
          <h2 className="font-bold text-white text-sm">Agent Trace Panel</h2>
        </div>
        <button onClick={onClose} className="p-1 text-slate-400 hover:text-white transition">
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        <div className="flex flex-col gap-1 mb-4">
          <span className="text-[10px] text-slate-500 font-semibold uppercase">Session ID</span>
          <span className="text-[11px] text-slate-300 font-mono break-all">{sessionId}</span>
        </div>

        {isLoading && (
          <div className="flex justify-center py-12">
            <div className="w-8 h-8 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin"></div>
          </div>
        )}

        {error && (
          <div className="p-4 bg-rose-950/20 border border-rose-900/50 rounded-lg flex gap-3 text-xs text-rose-300 leading-relaxed">
            <ShieldAlert className="w-5 h-5 shrink-0" />
            <div>
              <p className="font-bold">Execution Trace Unavailable</p>
              <p className="mt-1">{error}</p>
            </div>
          </div>
        )}

        {!isLoading && !error && traces.length === 0 && (
          <p className="text-xs text-slate-400 text-center py-12">No nodes trace registered.</p>
        )}

        {!isLoading && !error && traces.length > 0 && (
          <div className="relative border-l-2 border-slate-800 ml-4 space-y-8 py-2">
            {traces.map((trace, idx) => (
              <div key={trace.id} className="relative pl-6">
                {/* Flow Node Circle indicator */}
                <div className="absolute -left-[9px] top-1.5 w-4 h-4 rounded-full bg-slate-900 border-2 border-indigo-500 flex items-center justify-center">
                  <Play className="w-1.5 h-1.5 text-indigo-400 fill-current" />
                </div>

                <div className="glass-panel p-4 rounded-lg border border-slate-800/80 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-white flex items-center gap-1.5">
                      <Cpu className="w-3.5 h-3.5 text-indigo-400" />
                      {trace.step_name}
                    </span>
                    <span className="text-[9px] text-slate-400 bg-slate-950 px-1.5 py-0.5 rounded border border-slate-900">
                      Step {idx + 1}
                    </span>
                  </div>

                  {/* Input parameters */}
                  {trace.input && Object.keys(trace.input).length > 0 && (
                    <div className="space-y-1">
                      <p className="text-[9px] text-slate-500 font-semibold uppercase">Node Input</p>
                      <pre className="p-2 bg-slate-950 rounded border border-slate-850 text-[10px] text-slate-300 font-mono overflow-x-auto">
                        {JSON.stringify(trace.input, null, 2)}
                      </pre>
                    </div>
                  )}

                  {/* Output parameters */}
                  {trace.output && Object.keys(trace.output).length > 0 && (
                    <div className="space-y-1">
                      <p className="text-[9px] text-slate-500 font-semibold uppercase">Node Output</p>
                      <pre className="p-2 bg-slate-950 rounded border border-slate-850 text-[10px] text-indigo-300 font-mono overflow-x-auto">
                        {JSON.stringify(trace.output, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
