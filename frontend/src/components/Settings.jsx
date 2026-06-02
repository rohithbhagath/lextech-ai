import React, { useState, useEffect } from 'react';
import { ShieldCheck, RefreshCw, Key, ToggleLeft, ToggleRight } from 'lucide-react';
import { api } from '../services/api';

export default function Settings() {
  const [role, setRole] = useState(localStorage.getItem('user_role') || 'user');
  const [token, setToken] = useState(localStorage.getItem('access_token') || '');
  const [userId, setUserId] = useState(localStorage.getItem('user_id') || '');
  const [isGenerating, setIsGenerating] = useState(false);
  const [usePinecone, setUsePinecone] = useState(false);

  const handleGenerateToken = async () => {
    setIsGenerating(true);
    try {
      const data = await api.getToken(userId || null, role);
      setToken(data.access_token);
      setUserId(data.user_id);
      
      // Save configurations
      localStorage.setItem('access_token', data.access_token);
      localStorage.setItem('user_role', data.role);
      localStorage.setItem('user_id', data.user_id);
    } catch (err) {
      console.error('Failed to issue token', err);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleResetToken = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_role');
    localStorage.removeItem('user_id');
    setToken('');
    setUserId('');
    setRole('user');
  };

  return (
    <div className="flex-1 bg-slate-950 h-screen overflow-hidden select-none">
      <div className="overflow-y-auto p-8 max-w-3xl mx-auto space-y-8">
        {/* Header */}
        <div>
          <h2 className="text-xl font-bold text-white mb-2">Sandbox Settings</h2>
          <p className="text-slate-400 text-sm">Configure environment parameters, LLM tokens, and API JWT credentials.</p>
        </div>

        {/* JWT Issuer Configuration */}
        <div className="glass-panel p-6 rounded-2xl border border-slate-900 space-y-6">
          <h3 className="font-bold text-white text-sm flex items-center gap-2">
            <Key className="w-4 h-4 text-indigo-400" />
            Security & JWT Authorization
          </h3>

          <div className="space-y-4">
            {/* Role configuration */}
            <div className="flex flex-col gap-2">
              <label className="text-xs text-slate-400 font-semibold uppercase">Requested Testing Access Role</label>
              <div className="flex gap-4">
                <button
                  onClick={() => setRole('user')}
                  className={`px-4 py-2 text-xs font-semibold rounded-lg border transition ${
                    role === 'user'
                      ? 'bg-indigo-600 border-indigo-500 text-white'
                      : 'bg-slate-900 border-slate-800 text-slate-400 hover:border-slate-700'
                  }`}
                >
                  Standard User (Standard Query Access)
                </button>
                <button
                  onClick={() => setRole('admin')}
                  className={`px-4 py-2 text-xs font-semibold rounded-lg border transition ${
                    role === 'admin'
                      ? 'bg-indigo-600 border-indigo-500 text-white'
                      : 'bg-slate-900 border-slate-800 text-slate-400 hover:border-slate-700'
                  }`}
                >
                  Administrator (Access to Ingest files)
                </button>
              </div>
            </div>

            {/* User ID input */}
            <div className="flex flex-col gap-2">
              <label className="text-xs text-slate-400 font-semibold uppercase">Target Testing User ID (UUID string)</label>
              <input
                type="text"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
                placeholder="Optional custom UUID. Leave blank to generate automatically."
                className="px-4 py-2.5 bg-slate-900 border border-slate-800 text-slate-200 rounded-xl text-xs focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all placeholder-slate-600 font-mono"
              />
            </div>

            {/* Token generation buttons */}
            <div className="pt-2 flex items-center gap-3">
              <button
                onClick={handleGenerateToken}
                disabled={isGenerating}
                className="flex items-center gap-2 px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-600 text-white text-xs font-semibold rounded-lg transition"
              >
                <ShieldCheck className="w-4 h-4" />
                {isGenerating ? 'Signing JWT...' : 'Generate New Test Token'}
              </button>
              
              {token && (
                <button
                  onClick={handleResetToken}
                  className="flex items-center gap-2 px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-400 text-xs font-semibold rounded-lg transition border border-slate-800"
                >
                  <RefreshCw className="w-4 h-4" />
                  Clear Token
                </button>
              )}
            </div>

            {/* Raw signed token preview */}
            {token && (
              <div className="flex flex-col gap-2 pt-2">
                <label className="text-xs text-slate-500 font-semibold uppercase">Active Signed JWT Bearer Token</label>
                <div className="p-4 bg-slate-950 border border-slate-850 rounded-xl max-h-24 overflow-y-auto">
                  <p className="text-[10px] text-emerald-400 font-mono break-all">{token}</p>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Vector DB Configuration */}
        <div className="glass-panel p-6 rounded-2xl border border-slate-900 space-y-6">
          <h3 className="font-bold text-white text-sm flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-indigo-400" />
            Vector DB Provider Routing
          </h3>

          <div className="flex items-center justify-between">
            <div>
              <h4 className="text-xs font-bold text-white">Route to Production Pinecone</h4>
              <p className="text-[11px] text-slate-400 mt-1">If disabled, queries and embeddings route to the local ChromaDB container.</p>
            </div>
            <button
              onClick={() => setUsePinecone(!usePinecone)}
              className="text-slate-400 hover:text-white transition"
            >
              {usePinecone ? (
                <ToggleRight className="w-9 h-9 text-indigo-500" />
              ) : (
                <ToggleLeft className="w-9 h-9 text-slate-600" />
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
