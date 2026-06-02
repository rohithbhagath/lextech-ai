import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// Setup basic request instance
const apiClient = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to inject bearer token dynamically
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});

export const api = {
  // Obtain mock JWT token
  getToken: async (userId, role = 'user') => {
    const response = await axios.post(`${API_BASE}/auth/token`, {
      user_id: userId,
      role: role,
    });
    return response.data;
  },

  // Ingest Document (restricted to Admin)
  ingestDocument: async (title, content, metadata = {}) => {
    const response = await apiClient.post('/ingest', {
      title,
      content,
      metadata,
    });
    return response.data;
  },

  // Get Ingested Documents
  getDocuments: async () => {
    const response = await apiClient.get('/documents');
    return response.data;
  },

  // Submit Query
  submitQuery: async (queryText) => {
    const response = await apiClient.post('/query', {
      query_text: queryText,
    });
    return response.data;
  },

  // Fetch Agent Traces
  getTrace: async (sessionId) => {
    const response = await apiClient.get(`/trace/${sessionId}`);
    return response.data;
  },

  // Submit User Feedback
  submitFeedback: async (queryId, rating, feedbackText = '', metadata = {}) => {
    const response = await apiClient.post('/feedback', {
      query_id: queryId,
      rating,
      feedback_text: feedbackText,
      metadata,
    });
    return response.data;
  },

  // RAGAS Evaluation Framework Endpoints
  getEvaluationResults: async () => {
    const response = await apiClient.get('/evaluation/results');
    return response.data;
  },

  runEvaluation: async (forceOffline = true) => {
    const response = await apiClient.post(`/evaluation/run?force_offline=${forceOffline}`);
    return response.data;
  },

  getEvaluationReportUrl: () => {
    const token = localStorage.getItem('access_token');
    return `${API_BASE}/evaluation/report?token=${token || ''}`;
  },
};
