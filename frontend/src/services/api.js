import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

const api = axios.create({
  baseURL: `${API_BASE}/api`,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('eduspark_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !window.location.pathname.startsWith('/login')) {
      localStorage.removeItem('eduspark_token');
      localStorage.removeItem('eduspark_user');
      if (
        !window.location.pathname.startsWith('/register') &&
        !window.location.pathname.startsWith('/verify')
      ) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(err);
  }
);

export const uploadFile = async (file, folder = 'materials', onProgress) => {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post(`/uploads?folder=${folder}`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress
      ? (event) => onProgress(Math.round((event.loaded * 100) / Math.max(event.total || 1, 1)))
      : undefined,
  });
  return data;
};

export const getWsUrl = (token) => {
  const explicit = import.meta.env.VITE_WS_BASE_URL;
  if (explicit) return `${explicit.replace(/\/$/, '')}/ws/notifications?token=${token}`;
  const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
  return `${proto}://${window.location.host}/ws/notifications?token=${token}`;
};

export const downloadBlob = async (url, filename) => {
  const res = await api.get(url, { responseType: 'blob' });
  const blobUrl = window.URL.createObjectURL(new Blob([res.data]));
  const link = document.createElement('a');
  link.href = blobUrl;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
};

export const extractError = (err, fallback = 'Something went wrong. Please try again.') =>
  err?.response?.data?.detail || err?.message || fallback;

export default api;
