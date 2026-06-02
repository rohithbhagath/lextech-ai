import React, { useState, useRef, useEffect } from 'react';
import { Send, FileText, Activity, AlertCircle, RefreshCw, Star } from 'lucide-react';
import { api } from '../services/api';

export default function ChatInterface({
  onSelectSources,
  onSelectSessionId,
  setViewTraceSessionId
}) {
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [feedbackRates, setFeedbackRates] = useState({}); // session_id -> rating
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // Simulate response streaming in character loops to match agent expectations
  const streamResponse = (rawAnswer, messageId) => {
    let currentIdx = 0;
    const interval = setInterval(() => {
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === messageId
            ? { ...msg, answer_text: rawAnswer.slice(0, currentIdx + 2) }
            : msg
        )
      );
      currentIdx += 2;
      if (currentIdx >= rawAnswer.length) {
        clearInterval(interval);
      }
    }, 15);
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!query.trim() || isLoading) return;

    const userQuery = query.trim();
    setQuery('');
    
    // Append User Message
    const userMsg = { id: `user_${Date.now()}`, sender: 'user', content: userQuery };
    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);

    try {
      const response = await api.submitQuery(userQuery);
      
      // Setup Assistant Placeholder
      const assistantMsgId = `assistant_${Date.now()}`;
      const assistantMsg = {
        id: assistantMsgId,
        sender: 'assistant',
        answer_text: '',
        query_id: response.query_id,
        sources: response.sources || [],
        confidence: 0.90, // default placeholder or compute from sources avg
        created_at: response.created_at || new Date().toISOString()
      };
      
      // Calculate average confidence
      if (response.sources && response.sources.length > 0) {
        const avg = response.sources.reduce((acc, s) => acc + (s.relevance_score || 0.5), 0) / response.sources.length;
        assistantMsg.confidence = avg;
      }

      setMessages((prev) => [...prev, assistantMsg]);
      streamResponse(response.answer_text, assistantMsgId);

    } catch (err) {
      logger.error('Query submit failed', err);
      setMessages((prev) => [
        ...prev,
        {
          id: `error_${Date.now()}`,
          sender: 'assistant',
          answer_text: 'Failed to process query. Please verify backend connectivity and JWT tokens.',
          isError: true
        }
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const submitFeedback = async (queryId, rating) => {
    try {
      await api.submitFeedback(queryId, rating, 'Rating submitted via chat UI');
      setFeedbackRates((prev) => ({ ...prev, [queryId]: rating }));
    } catch (err) {
      console.error('Feedback submission failed', err);
    }
  };

  const handleExportPDF = () => {
    // Basic Print view implementation for absolute client-side PDF export ease
    window.print();
  };

  return (
    <div className="flex-1 flex flex-col bg-slate-950 h-screen overflow-hidden">
      {/* Header */}
      <div className="h-16 border-b border-slate-800 flex items-center justify-between px-8 bg-slate-900/60 select-none">
        <div>
          <h2 className="font-bold text-white text-sm">Agentic Legal Sandbox</h2>
          <p className="text-[10px] text-slate-400">RAG analysis with self-contradiction checking</p>
        </div>
        <button
          onClick={handleExportPDF}
          className="flex items-center gap-2 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs rounded-md transition border border-slate-700"
        >
          <FileText className="w-4 h-4" />
          Export PDF Report
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-8 space-y-6">
        {messages.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto select-none">
            <div className="w-16 h-16 rounded-full bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-400 mb-6">
              <AlertCircle className="w-8 h-8" />
            </div>
            <h3 className="text-white font-bold mb-2">Legal RAG Assistant Active</h3>
            <p className="text-slate-400 text-sm leading-relaxed">
              Ask legal queries across uploaded documents. Claude Sonnet will synthesize responses backed by source citations.
            </p>
          </div>
        )}

        {messages.map((msg) => {
          const isUser = msg.sender === 'user';
          return (
            <div key={msg.id} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-3xl rounded-xl p-6 ${
                  isUser
                    ? 'bg-indigo-600 text-white shadow-lg'
                    : msg.isError
                    ? 'bg-rose-950/40 border border-rose-800/50 text-rose-300'
                    : 'glass-panel text-slate-200'
                }`}
              >
                {/* Header elements for Assistant */}
                {!isUser && !msg.isError && (
                  <div className="flex items-center gap-4 mb-4 text-xs select-none">
                    {/* Confidence score badge */}
                    <div className="flex items-center gap-1.5">
                      <span className="text-slate-400">Confidence:</span>
                      <span
                        className={`font-semibold px-2 py-0.5 rounded text-[10px] ${
                          msg.confidence >= 0.8
                            ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                            : msg.confidence >= 0.5
                            ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                            : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                        }`}
                      >
                        {Math.round(msg.confidence * 100)}%
                      </span>
                    </div>

                    {/* View Traces Link */}
                    {msg.query_id && (
                      <button
                        onClick={() => setViewTraceSessionId(msg.query_id)}
                        className="flex items-center gap-1 text-slate-400 hover:text-indigo-400 transition"
                      >
                        <Activity className="w-3.5 h-3.5" />
                        View Node Trace
                      </button>
                    )}
                  </div>
                )}

                {/* Content */}
                <div className="text-sm leading-relaxed whitespace-pre-line">
                  {isUser ? msg.content : msg.answer_text}
                </div>

                {/* Citations list for Assistant */}
                {!isUser && msg.sources && msg.sources.length > 0 && (
                  <div className="mt-6 pt-4 border-t border-slate-800/80">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider mb-2 select-none">Citations</p>
                    <div className="flex flex-wrap gap-2">
                      {msg.sources.map((src, idx) => (
                        <button
                          key={src.id}
                          onClick={() => onSelectSources(msg.sources)}
                          className="px-2.5 py-1 bg-slate-850 hover:bg-indigo-900/30 hover:border-indigo-800 text-[11px] text-slate-300 rounded border border-slate-850 transition"
                        >
                          [{idx + 1}] {src.metadata?.title || 'Segment'} (Score: {Math.round((src.relevance_score || 0.5) * 100)}%)
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Feedback rating block */}
                {!isUser && msg.query_id && (
                  <div className="mt-4 pt-3 border-t border-slate-800/50 flex items-center justify-between text-xs select-none">
                    <span className="text-slate-400">Helpful response?</span>
                    <div className="flex gap-1.5">
                      {[1, 2, 3, 4, 5].map((star) => {
                        const rated = feedbackRates[msg.query_id] || 0;
                        return (
                          <button
                            key={star}
                            onClick={() => submitFeedback(msg.query_id, star)}
                            className={`transition ${
                              star <= rated ? 'text-amber-400' : 'text-slate-500 hover:text-slate-300'
                            }`}
                          >
                            <Star className="w-4 h-4 fill-current" />
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {isLoading && (
          <div className="flex justify-start select-none">
            <div className="glass-panel text-slate-400 rounded-xl px-6 py-4 flex items-center gap-3">
              <RefreshCw className="w-4 h-4 animate-spin text-indigo-500" />
              <span className="text-xs">Claude is reasoning over data documents...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <form onSubmit={handleSend} className="p-6 border-t border-slate-800 bg-slate-900/40 select-none">
        <div className="relative max-w-4xl mx-auto">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search regulations or case law details..."
            className="w-full pl-6 pr-12 py-3.5 bg-slate-900 border border-slate-800 text-slate-200 rounded-xl text-sm focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all placeholder-slate-500"
          />
          <button
            type="submit"
            disabled={!query.trim() || isLoading}
            className="absolute right-3 top-3 p-1.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-600 text-white rounded-lg transition"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
