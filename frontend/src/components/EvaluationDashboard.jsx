import React, { useState, useEffect } from 'react';
import { Play, FileText, Download, Filter, Search, Award, RefreshCw, AlertCircle, CheckCircle } from 'lucide-react';
import { api } from '../services/api';

export default function EvaluationDashboard() {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [metricFilter, setMetricFilter] = useState('all');
  const [isTriggering, setIsTriggering] = useState(false);
  const [runStatus, setRunStatus] = useState(null);

  const fetchResults = async () => {
    try {
      setLoading(true);
      const res = await api.getEvaluationResults();
      setData(res);
      if (res.status) {
        setRunStatus(res.status);
      }
    } catch (err) {
      console.error('Error fetching evaluation results:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResults();
  }, []);

  const handleTriggerRun = async () => {
    setIsTriggering(true);
    try {
      const res = await api.runEvaluation(true); // force offline calculation for speed and reliability
      setRunStatus({ is_running: true, message: 'Evaluation run queued.' });
      
      // Poll status every 3 seconds for completion
      const interval = setInterval(async () => {
        try {
          const checkRes = await api.getEvaluationResults();
          if (checkRes.status && !checkRes.status.is_running) {
            clearInterval(interval);
            setData(checkRes);
            setRunStatus(checkRes.status);
            setIsTriggering(false);
          }
        } catch (pollErr) {
          clearInterval(interval);
          setIsTriggering(false);
        }
      }, 3000);

    } catch (err) {
      console.error('Failed to trigger evaluation run:', err);
      setIsTriggering(false);
    }
  };

  const handleDownloadJSON = () => {
    if (!data) return;
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `ragas_evaluation_${new Date().toISOString().split('T')[0]}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleOpenHtmlReport = () => {
    const url = api.getEvaluationReportUrl();
    window.open(url, '_blank');
  };

  if (loading && !data) {
    return (
      <div className="flex-1 bg-slate-950 h-screen flex items-center justify-center">
        <div className="flex items-center gap-2 text-slate-400 text-sm">
          <RefreshCw className="w-5 h-5 animate-spin text-indigo-400" />
          Loading RAGAS Evaluation Results...
        </div>
      </div>
    );
  }

  const aggregated = data?.aggregated || { faithfulness: 0, context_recall: 0, context_precision: 0, answer_relevance: 0 };
  const results = data?.results || [];

  // Filter criteria
  const categories = ['All', ...new Set(results.map(r => r.category))];
  
  const filteredResults = results.filter(item => {
    const matchesSearch = item.query.toLowerCase().includes(search.toLowerCase()) || 
                          item.answer.toLowerCase().includes(search.toLowerCase());
    
    const matchesCategory = categoryFilter === 'All' || item.category === categoryFilter;
    
    if (metricFilter === 'low_faithfulness') {
      return matchesSearch && matchesCategory && item.metrics.faithfulness < 0.75;
    }
    if (metricFilter === 'low_recall') {
      return matchesSearch && matchesCategory && item.metrics.context_recall < 0.75;
    }
    if (metricFilter === 'low_relevance') {
      return matchesSearch && matchesCategory && item.metrics.answer_relevance < 0.75;
    }
    
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="flex-1 bg-slate-950 h-screen overflow-hidden flex flex-col">
      {/* Top Header */}
      <div className="p-8 border-b border-slate-900 flex justify-between items-center bg-slate-950/80 backdrop-blur-md z-10">
        <div>
          <h2 className="text-xl font-bold text-white mb-2 flex items-center gap-2">
            <Award className="w-5 h-5 text-indigo-400" />
            RAGAS Evaluation Framework
          </h2>
          <p className="text-slate-400 text-sm">Monitor accuracy, context alignment, and response quality metrics across 100 sample legal scenarios.</p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleTriggerRun}
            disabled={isTriggering || runStatus?.is_running}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-900 disabled:text-slate-600 text-white text-xs font-semibold rounded-lg transition"
          >
            <Play className="w-4 h-4" />
            {isTriggering || runStatus?.is_running ? 'Evaluating...' : 'Run New Evaluation'}
          </button>
          
          <button
            onClick={handleOpenHtmlReport}
            className="flex items-center gap-2 px-4 py-2 bg-slate-900 hover:bg-slate-800 text-slate-300 text-xs font-semibold rounded-lg border border-slate-800 transition"
          >
            <FileText className="w-4 h-4 text-emerald-400" />
            Print Report
          </button>

          <button
            onClick={handleDownloadJSON}
            className="flex items-center gap-2 px-4 py-2 bg-slate-900 hover:bg-slate-800 text-slate-300 text-xs font-semibold rounded-lg border border-slate-800 transition"
          >
            <Download className="w-4 h-4 text-sky-400" />
            Export JSON
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-8 space-y-8">
        
        {/* Status Indicator */}
        {runStatus?.is_running && (
          <div className="flex items-center gap-3 p-4 bg-indigo-950/30 border border-indigo-900/50 rounded-xl text-indigo-200 text-xs">
            <RefreshCw className="w-4 h-4 animate-spin text-indigo-400" />
            <span>A RAGAS evaluation run is currently executing in the background. Metrics will refresh automatically.</span>
          </div>
        )}

        {/* Aggregated Score Grid */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {[
            { name: 'Faithfulness', val: aggregated.faithfulness, desc: 'Is the answer fully supported by contexts?' },
            { name: 'Context Recall', val: aggregated.context_recall, desc: 'Is the ground truth represented in contexts?' },
            { name: 'Context Precision', val: aggregated.context_precision, desc: 'Are highly relevant chunks ranked first?' },
            { name: 'Answer Relevance', val: aggregated.answer_relevance, desc: 'Does the response address the target query?' },
          ].map((metric, i) => (
            <div key={i} className="glass-panel p-6 rounded-2xl border border-slate-900/60 bg-slate-900/30 space-y-4">
              <span className="text-xs text-slate-400 font-semibold uppercase tracking-wider">{metric.name}</span>
              <div className="flex items-baseline gap-2">
                <span className="text-3xl font-extrabold text-white">{metric.val}</span>
                <span className="text-xs text-slate-500">/ 1.0</span>
              </div>
              <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden">
                <div 
                  className={`h-full rounded-full transition-all duration-500 ${
                    metric.val >= 0.8 ? 'bg-emerald-500' : metric.val >= 0.7 ? 'bg-yellow-500' : 'bg-red-500'
                  }`} 
                  style={{ width: `${metric.val * 100}%` }}
                />
              </div>
              <p className="text-[11px] text-slate-500 leading-normal">{metric.desc}</p>
            </div>
          ))}
        </div>

        {/* Filter Toolbar */}
        <div className="glass-panel p-4 rounded-xl border border-slate-900 flex flex-col md:flex-row gap-4 items-center justify-between">
          <div className="flex w-full md:w-auto items-center gap-3">
            <div className="relative flex-1 md:w-64">
              <Search className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
              <input
                type="text"
                placeholder="Search queries/answers..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full pl-9 pr-4 py-2 bg-slate-950 border border-slate-850 text-slate-300 text-xs rounded-lg focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div className="flex items-center gap-2">
              <Filter className="w-3.5 h-3.5 text-slate-500" />
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="bg-slate-950 border border-slate-850 text-slate-300 text-xs rounded-lg px-2 py-2 focus:outline-none"
              >
                {categories.map((c, i) => (
                  <option key={i} value={c}>{c}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex gap-2">
            {[
              { id: 'all', label: 'All Cases' },
              { id: 'low_faithfulness', label: 'Low Faithfulness' },
              { id: 'low_recall', label: 'Low Recall' },
              { id: 'low_relevance', label: 'Low Relevance' },
            ].map((btn) => (
              <button
                key={btn.id}
                onClick={() => setMetricFilter(btn.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                  metricFilter === btn.id
                    ? 'bg-indigo-950/40 text-indigo-400 border-indigo-900/60'
                    : 'bg-transparent text-slate-400 border-transparent hover:text-slate-300'
                }`}
              >
                {btn.label}
              </button>
            ))}
          </div>
        </div>

        {/* Detailed Logs list */}
        <div className="glass-panel border border-slate-900 rounded-2xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse">
              <thead>
                <tr className="bg-slate-900/40 text-slate-400 border-b border-slate-900">
                  <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider w-16">ID</th>
                  <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider w-36">Category</th>
                  <th className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider">Query Details</th>
                  <th className="px-6 py-4 text-center text-xs font-semibold uppercase tracking-wider w-56">Ragas Metrics</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-900/40">
                {filteredResults.length > 0 ? (
                  filteredResults.map((item, idx) => (
                    <tr key={idx} className="hover:bg-slate-900/20 transition-colors">
                      <td className="px-6 py-4 text-slate-300 font-mono text-xs">{item.id}</td>
                      <td className="px-6 py-4">
                        <span className="px-2.5 py-1 bg-slate-900 border border-slate-800 text-[10px] font-semibold text-slate-400 rounded-md">
                          {item.category}
                        </span>
                      </td>
                      <td className="px-6 py-4 space-y-1 max-w-lg">
                        <p className="text-xs text-slate-200 font-medium leading-relaxed">{item.query}</p>
                        <p className="text-[11px] text-slate-400 truncate italic">
                          <span className="text-indigo-400 font-medium not-italic">Context:</span> {item.contexts[0]}
                        </p>
                        <p className="text-[11px] text-slate-400 truncate">
                          <span className="text-emerald-400 font-medium">Answer:</span> {item.answer}
                        </p>
                      </td>
                      <td className="px-6 py-4">
                        <div className="grid grid-cols-2 gap-2 text-[10px] font-mono">
                          {[
                            { name: 'Faithful', val: item.metrics.faithfulness },
                            { name: 'Recall', val: item.metrics.context_recall },
                            { name: 'Precision', val: item.metrics.context_precision },
                            { name: 'Relevance', val: item.metrics.answer_relevance },
                          ].map((met, mIdx) => (
                            <div 
                              key={mIdx}
                              className={`px-2 py-1 rounded text-center font-bold ${
                                met.val >= 0.85 
                                  ? 'bg-emerald-950/30 text-emerald-400 border border-emerald-900/40' 
                                  : met.val >= 0.70 
                                    ? 'bg-yellow-950/20 text-yellow-500 border border-yellow-900/30' 
                                    : 'bg-red-950/30 text-red-400 border border-red-900/40'
                              }`}
                            >
                              {met.name}: {met.val}
                            </div>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="4" className="px-6 py-12 text-center text-slate-500 text-xs">
                      No evaluation samples matched the selected filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </div>
  );
}
