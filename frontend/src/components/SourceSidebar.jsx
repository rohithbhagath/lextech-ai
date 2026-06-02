import React from 'react';
import { X, ExternalLink, Calendar, MapPin, Award } from 'lucide-react';

export default function SourceSidebar({ sources, onClose }) {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="w-80 bg-slate-900 border-l border-slate-800 flex flex-col h-screen overflow-hidden select-none">
      <div className="h-16 border-b border-slate-800 flex items-center justify-between px-6">
        <h2 className="font-bold text-white text-sm">Document Citations</h2>
        <button onClick={onClose} className="p-1 text-slate-400 hover:text-white transition">
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {sources.map((src, idx) => (
          <div key={src.id} className="p-4 bg-slate-950 rounded-lg border border-slate-800/80 space-y-4">
            {/* Header */}
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="px-2 py-0.5 bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-[9px] font-bold rounded">
                  Source {idx + 1}
                </span>
                <h4 className="font-bold text-white text-xs mt-2 leading-snug">
                  {src.metadata?.title || 'Legal Document Chunk'}
                </h4>
              </div>
              <span className="text-[10px] text-slate-400 font-semibold">
                Score: {Math.round((src.relevance_score || 0.5) * 100)}%
              </span>
            </div>

            {/* Content snippet */}
            <div className="p-3 bg-slate-900 rounded border border-slate-800 text-xs text-slate-300 leading-relaxed font-mono whitespace-pre-wrap max-h-48 overflow-y-auto">
              {src.metadata?.content || 'Content not loaded'}
            </div>

            {/* Metadata attributes */}
            <div className="space-y-2 border-t border-slate-800/80 pt-3 text-[10px] text-slate-400 font-medium">
              <div className="flex items-center gap-2">
                <MapPin className="w-3.5 h-3.5 text-slate-500" />
                <span>Jurisdiction: {src.metadata?.jurisdiction || 'US Federal'}</span>
              </div>
              <div className="flex items-center gap-2">
                <Award className="w-3.5 h-3.5 text-slate-500" />
                <span>Authority Level: {src.metadata?.authority_level || 'Statute'}</span>
              </div>
              <div className="flex items-center gap-2">
                <Calendar className="w-3.5 h-3.5 text-slate-500" />
                <span>Page: {src.metadata?.page_number || 'N/A'}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
