// frontend/src/services/api.js
import axios from 'axios';

// BASE URL via env (meilleur pour dev / prod)
const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 10000,
});

// Optional: interceptor pour gérer erreurs et auth (exemple)
API.interceptors.response.use(
  resp => resp,
  err => {
    // tu peux centraliser les erreurs ici (toast, console, redirect login, ...)
    // ex : if (err.response?.status === 401) logout();
    return Promise.reject(err);
  }
);

// Endpoints qui retournent directement les data
export const getRefs = () => API.get('/refs').then(r => r.data);
export const getCurrentRefs = () => API.get('/refs').then(r => r.data);
export const getRefById = (id) => API.get(`/refs/${id}`).then(r => r.data);
export const getHistory = (sensor) =>
  API.get(`/refs/${encodeURIComponent(sensor)}/history`).then(r => r.data);
export const createRef = (payload) => API.post('/refs', payload).then(r => r.data);
export const updateRef = (id, payload) => API.put(`/refs/${id}`, payload).then(r => r.data);

// Optional: endpoint returning alerts/deviations
export const getDeviations = (threshold) =>
  API.get('/alerts', { params: { threshold } }).then(r => r.data);

export default API;
