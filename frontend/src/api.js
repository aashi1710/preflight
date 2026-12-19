const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data;
  try { data = text ? JSON.parse(text) : {}; } catch { data = { raw: text }; }
  if (!res.ok) {
    const msg = data?.detail || data?.error || `Request failed (${res.status})`;
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return data;
}

export const api = {
  getProviders: () => request('/api/providers'),
  listModels: (config) => request('/api/providers/models', { method: 'POST', body: JSON.stringify(config) }),
  testConnection: (config) => request('/api/providers/test', { method: 'POST', body: JSON.stringify(config) }),
  chat: (payload) => request('/api/play/chat', { method: 'POST', body: JSON.stringify(payload) }),
};
