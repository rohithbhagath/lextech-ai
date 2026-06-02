import { MessageSquare, Folder, Settings, Shield, Award } from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab }) {
  const tabs = [
    { id: 'chat', label: 'Chat Assistant', icon: MessageSquare },
    { id: 'documents', label: 'Documents Ingest', icon: Folder },
    { id: 'evaluation', label: 'RAGAS Evaluation', icon: Award },
    { id: 'settings', label: 'Configuration', icon: Settings },
  ];

  return (
    <div className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col h-screen select-none">
      <div className="p-6 border-b border-slate-800 flex items-center gap-3">
        <div className="p-2 bg-indigo-600 rounded-lg text-white">
          <Shield className="w-6 h-6" />
        </div>
        <div>
          <h1 className="font-bold text-lg text-white tracking-wide">LexTech</h1>
          <p className="text-xs text-slate-400 font-medium">Agentic RAG Reranker</p>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-1">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-indigo-600/10 text-indigo-400 border-l-4 border-indigo-500'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
              }`}
            >
              <Icon className="w-5 h-5" />
              {tab.label}
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-800 flex flex-col gap-1">
        <p className="text-[10px] text-slate-500 font-semibold tracking-wider uppercase">Active Env</p>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>
          <span className="text-xs text-slate-300 font-medium">Development Mode</span>
        </div>
      </div>
    </div>
  );
}
