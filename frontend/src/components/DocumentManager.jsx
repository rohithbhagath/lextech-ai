import { useState, useEffect, useCallback } from 'react';
import { Upload, FileText, CheckCircle, Database, ShieldAlert, Loader } from 'lucide-react';
import { api } from '../services/api';

export default function DocumentManager() {
  const [documents, setDocuments] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });

  const fetchDocuments = useCallback(async () => {
    try {
      const data = await api.getDocuments();
      setDocuments(data || []);
    } catch (err) {
      console.error('Failed to load documents list', err);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchDocuments();
  }, [fetchDocuments]);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      await uploadFile(file);
    }
  };

  const handleFileChange = async (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      await uploadFile(file);
    }
  };

  const uploadFile = async (file) => {
    setIsUploading(true);
    setMessage({ text: '', type: '' });
    
    const reader = new FileReader();
    reader.onload = async (e) => {
      const content = e.target.result;
      const title = file.name;
      
      try {
        const res = await api.ingestDocument(title, content, {
          file_size: file.size,
          last_modified: file.lastModified,
          file_type: file.type
        });
        
        setMessage({
          text: `Successfully ingested "${title}" into ${res.chunks_count} chunks.`,
          type: 'success'
        });
        setIsLoading(true);
        fetchDocuments();
      } catch (err) {
        console.error('Document ingestion failed', err);
        setMessage({
          text: 'Document ingestion failed. Ensure you have Admin token access configured in Settings.',
          type: 'error'
        });
      } finally {
        setIsUploading(false);
      }
    };
    reader.readAsText(file);
  };

  return (
    <div className="flex-1 flex bg-slate-950 h-screen overflow-hidden select-none">
      <div className="flex-1 overflow-y-auto p-8 max-w-5xl mx-auto space-y-8">
        {/* Header */}
        <div>
          <h2 className="text-xl font-bold text-white mb-2">Legal Knowledge Ingestion</h2>
          <p className="text-slate-400 text-sm">Upload documents to segment, parse, index and search.</p>
        </div>

        {/* Status Messages */}
        {message.text && (
          <div
            className={`p-4 rounded-xl border flex gap-3 text-xs leading-relaxed ${
              message.type === 'success'
                ? 'bg-emerald-950/20 border-emerald-800/50 text-emerald-300'
                : 'bg-rose-950/20 border-rose-800/50 text-rose-300'
            }`}
          >
            {message.type === 'success' ? (
              <CheckCircle className="w-5 h-5 shrink-0" />
            ) : (
              <ShieldAlert className="w-5 h-5 shrink-0" />
            )}
            <div>
              <p className="font-bold">{message.type === 'success' ? 'Ingestion Completed' : 'Authorization Required'}</p>
              <p className="mt-1">{message.text}</p>
            </div>
          </div>
        )}

        {/* Ingestion Drag & Drop */}
        <div
          onDragEnter={handleDrag}
          onDragOver={handleDrag}
          onDragLeave={handleDrag}
          onDrop={handleDrop}
          className={`h-64 border-2 border-dashed rounded-2xl flex flex-col items-center justify-center p-8 transition-all ${
            dragActive
              ? 'border-indigo-500 bg-indigo-500/5'
              : 'border-slate-800 bg-slate-900/20 hover:border-slate-700'
          }`}
        >
          {isUploading ? (
            <div className="flex flex-col items-center text-center space-y-4">
              <Loader className="w-10 h-10 animate-spin text-indigo-500" />
              <h3 className="font-bold text-white text-sm">Segmenting and indexing file...</h3>
              <p className="text-xs text-slate-400">Extracting legal metadata, parsing boundaries, and creating embeddings.</p>
            </div>
          ) : (
            <div className="flex flex-col items-center text-center space-y-4">
              <div className="w-12 h-12 rounded-full bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-400">
                <Upload className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-bold text-white text-sm">Drag and drop file to ingest</h3>
                <p className="text-xs text-slate-400 mt-1">Supports PDF, DOCX, Markdown, HTML, JSON, or CSV (Max 15MB)</p>
              </div>
              <label className="cursor-pointer px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-lg transition">
                Select Local File
                <input type="file" onChange={handleFileChange} className="hidden" />
              </label>
            </div>
          )}
        </div>

        {/* Ingested Documents List */}
        <div className="space-y-4">
          <h3 className="font-bold text-white text-sm flex items-center gap-2">
            <Database className="w-4 h-4 text-indigo-400" />
            Ingested Repositories ({documents.length})
          </h3>

          {isLoading ? (
            <div className="flex justify-center py-8">
              <div className="w-6 h-6 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin"></div>
            </div>
          ) : documents.length === 0 ? (
            <div className="text-center py-12 bg-slate-900/20 border border-slate-900 rounded-xl">
              <p className="text-xs text-slate-500">No documents indexed in PostgreSQL database.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="glass-panel p-5 rounded-xl flex items-start gap-4 border border-slate-900"
                >
                  <div className="p-3 bg-slate-900 rounded-lg text-slate-400 shrink-0 border border-slate-850">
                    <FileText className="w-5 h-5 text-indigo-400" />
                  </div>
                  <div className="space-y-1 min-w-0">
                    <h4 className="font-bold text-white text-xs truncate leading-snug">{doc.title}</h4>
                    <p className="text-[10px] text-slate-400">ID: {doc.id}</p>
                    <div className="flex items-center gap-3 pt-2 text-[9px] text-slate-500 font-semibold tracking-wider uppercase">
                      <span>Jurisdiction: {doc.metadata?.jurisdiction || 'Federal'}</span>
                      <span>•</span>
                      <span>Authority: {doc.metadata?.authority_level || 'Statute'}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
