import { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
import SourceSidebar from './components/SourceSidebar';
import TracePanel from './components/TracePanel';
import DocumentManager from './components/DocumentManager';
import Settings from './components/Settings';
import EvaluationDashboard from './components/EvaluationDashboard';
import { api } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('chat');
  
  // States mapping auxiliary panels
  const [activeSources, setActiveSources] = useState(null);
  const [traceSessionId, setTraceSessionId] = useState(null);

  useEffect(() => {
    const autoGenToken = async () => {
      try {
        // Auto issue an admin role token by default so they can test ingestion & queries immediately
        const data = await api.getToken(null, 'admin');
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('user_role', data.role);
        localStorage.setItem('user_id', data.user_id);
      } catch (err) {
        console.error('Auto startup token failed', err);
      }
    };

    // Generate standard testing token on startup if none is set
    const token = localStorage.getItem('access_token');
    if (!token) {
      autoGenToken();
    }
  }, []);

  const handleSelectSources = (sources) => {
    setActiveSources(sources);
    // Close conflicting trace panel
    setTraceSessionId(null);
  };

  const handleSelectTraceSession = (sessionId) => {
    setTraceSessionId(sessionId);
    // Close conflicting source panel
    setActiveSources(null);
  };

  return (
    <div className="flex bg-slate-950 text-slate-100 min-h-screen overflow-hidden font-sans">
      {/* Sidebar navigation */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Panel Router */}
      <div className="flex-1 flex overflow-hidden">
        {activeTab === 'chat' && (
          <ChatInterface
            onSelectSources={handleSelectSources}
            setViewTraceSessionId={handleSelectTraceSession}
          />
        )}
        
        {activeTab === 'documents' && <DocumentManager />}
        
        {activeTab === 'evaluation' && <EvaluationDashboard />}
        
        {activeTab === 'settings' && <Settings />}

        {/* Right Docking Auxiliary Panels */}
        {activeSources && (
          <SourceSidebar
            sources={activeSources}
            onClose={() => setActiveSources(null)}
          />
        )}

        {traceSessionId && (
          <TracePanel
            sessionId={traceSessionId}
            onClose={() => setTraceSessionId(null)}
          />
        )}
      </div>
    </div>
  );
}
