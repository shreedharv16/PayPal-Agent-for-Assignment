import axios from 'axios';

const API_BASE_URL = 'http://localhost:8001/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Chat API
export const sendChatMessage = async (message, userId = 'demo_user') => {
  const response = await api.post('/chat', {
    message,
    user_id: userId,
  });
  return response.data;
};

// Tools API
export const getAllTools = async () => {
  const response = await api.get('/tools');
  return response.data;
};

export const getToolCategories = async () => {
  const response = await api.get('/tools/categories');
  return response.data;
};

// Workflow API
export const getWorkflowGraph = async () => {
  const response = await api.get('/workflow/graph');
  return response.data;
};

// Analytics API
export const getAnalytics = async () => {
  const response = await api.get('/analytics');
  return response.data;
};

// System Status API
export const getSystemStatus = async () => {
  const response = await api.get('/system/status');
  return response.data;
};

export default api;

