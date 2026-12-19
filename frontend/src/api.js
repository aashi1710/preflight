const API_BASE = import.meta.env.VITE_API_BASE || '';

const PROVIDERS = [
  { id: 'openai', name: 'OpenAI', needsKey: true, defaultBaseUrl: 'https://api.openai.com/v1' },
  { id: 'anthropic', name: 'Anthropic', needsKey: true, defaultBaseUrl: 'https://api.anthropic.com/v1' },
  { id: 'gemini', name: 'Google Gemini', needsKey: true, defaultBaseUrl: 'https://generativelanguage.googleapis.com/v1beta' },
  { id: 'groq', name: 'Groq', needsKey: true, defaultBaseUrl: 'https://api.groq.com/openai/v1' },
  { id: 'openrouter', name: 'OpenRouter', needsKey: true, defaultBaseUrl: 'https://openrouter.ai/api/v1' },
  { id: 'mistral', name: 'Mistral', needsKey: true, defaultBaseUrl: 'https://api.mistral.ai/v1' },
  { id: 'ollama', name: 'Ollama (Local)', needsKey: false, defaultBaseUrl: 'http://localhost:11434' },
  { id: 'custom', name: 'Custom (OpenAI-compatible)', needsKey: true, defaultBaseUrl: '' },
];

const FALLBACK_MODELS = {
  openai: ['gpt-4o-mini','gpt-4.1-mini','gpt-4.1','o4-mini'],
  groq: ['llama-3.1-8b-instant','llama-3.3-70b-versatile','gemma2-9b-it'],
  openrouter: ['meta-llama/llama-3.1-8b-instruct:free','google/gemma-2-9b-it:free'],
  mistral: ['mistral-small-latest','open-mistral-7b'],
  anthropic: ['claude-3-5-haiku-latest','claude-sonnet-4-20250514'],
  gemini: ['gemini-2.0-flash','gemini-1.5-flash','gemini-1.5-pro'],
  custom: [], ollama: [],
};

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data; try { data = text ? JSON.parse(text) : {}; } catch { data = { raw: text }; }
  if (!res.ok) {
    const msg = data?.detail || data?.error?.message || data?.error || `Request failed (${res.status})`;
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return data;
}

async function hasBackend() {
  try { const r = await fetch(`${API_BASE}/api/health`, { method: 'GET' }); return r.ok; } catch { return false; }
}
let _backend; async function backendAvailable() { if (_backend === undefined) _backend = await hasBackend(); return _backend; }

function baseUrl(config) {
  const meta = PROVIDERS.find(p=>p.id===config.provider);
  return (config.base_url || config.baseUrl || meta?.defaultBaseUrl || '').replace(/\/$/,'');
}
function key(config){ return config.api_key || config.apiKey || ''; }

async function directListModels(config) {
  const p = config.provider; const b = baseUrl(config); const k = key(config);
  try {
    if (['openai','groq','openrouter','mistral','custom'].includes(p)) {
      if (!b) return fallback(p);
      const r = await fetch(`${b}/models`, { headers: k ? { Authorization: `Bearer ${k}` } : {} });
      if (!r.ok) throw new Error('models fetch failed');
      const d = await r.json(); const items = (d.data||[]).map(m=>({id:m.id,name:m.id,provider:p,free:String(m.id).includes(':free')}));
      return items.length?items:fallback(p);
    }
    if (p==='anthropic') {
      if (!k) return fallback(p);
      const r = await fetch(`${b}/models`, { headers: { 'x-api-key': k, 'anthropic-version':'2023-06-01' } });
      if (!r.ok) throw new Error('models fetch failed');
      const d = await r.json(); const items=(d.data||[]).map(m=>({id:m.id,name:m.display_name||m.id,provider:p}));
      return items.length?items:fallback(p);
    }
    if (p==='gemini') {
      if (!k) return fallback(p);
      const r = await fetch(`${b}/models?key=${encodeURIComponent(k)}`);
      if (!r.ok) throw new Error('models fetch failed');
      const d = await r.json();
      const items=(d.models||[]).map(m=>{const id=(m.name||'').replace('models/',''); return {id,name:m.displayName||id,provider:p};}).filter(m=>m.id);
      return items.length?items:fallback(p);
    }
    if (p==='ollama') {
      const r = await fetch(`${b}/api/tags`);
      if (!r.ok) throw new Error('ollama not reachable');
      const d = await r.json(); return (d.models||[]).map(m=>({id:m.name,name:m.name,provider:'ollama',free:true}));
    }
  } catch (e) {
    // CORS or network error -> fallback
    const fb = fallback(p);
    if (fb.length) return fb;
    throw new Error(`Could not fetch models directly (browser CORS or network). ${e.message}. You can still type a model ID manually.`);
  }
  return fallback(p);
}
function fallback(p){ return (FALLBACK_MODELS[p]||[]).map(id=>({id,name:id,provider:p,free:id.includes(':free')})); }

async function directChat(payload) {
  const p = payload.provider; const b = baseUrl(payload); const k = key(payload); const model = payload.model;
  if (!model) throw new Error('Model is required');
  const messages = payload.messages || [];
  const t0 = Date.now();

  if (['openai','groq','openrouter','mistral','custom'].includes(p)) {
    if (!b) throw new Error('Base URL is required');
    const headers = { 'Content-Type':'application/json' };
    if (k) headers.Authorization = `Bearer ${k}`;
    if (p==='openrouter') { headers['HTTP-Referer']=window.location.origin; headers['X-Title']='Preflight'; }
    const r = await fetch(`${b}/chat/completions`, { method:'POST', headers, body: JSON.stringify({ model, messages, temperature: payload.temperature ?? 0.2, max_tokens: payload.max_tokens ?? 800 }) });
    const d = await r.json().catch(()=> ({}));
    if (!r.ok) throw new Error(d?.error?.message || d?.detail || `Provider error ${r.status}`);
    const msg = d?.choices?.[0]?.message || {};
    return { reply: msg.content || '', tool_calls: [], raw: d, usage: d.usage||{}, latency_ms: Date.now()-t0 };
  }

  if (p==='anthropic') {
    const system = messages.filter(m=>m.role==='system').map(m=>m.content).join('\n');
    const msgs = messages.filter(m=>m.role!=='system').map(m=>({role:m.role==='assistant'?'assistant':'user', content:m.content}));
    const r = await fetch(`${b}/messages`, { method:'POST', headers: { 'Content-Type':'application/json', 'x-api-key':k, 'anthropic-version':'2023-06-01', 'anthropic-dangerous-direct-browser-access':'true' }, body: JSON.stringify({ model, max_tokens: payload.max_tokens ?? 800, temperature: payload.temperature ?? 0.2, ...(system?{system}:{}), messages: msgs }) });
    const d = await r.json().catch(()=> ({}));
    if (!r.ok) throw new Error(d?.error?.message || `Provider error ${r.status}`);
    const reply = (d.content||[]).filter(bk=>bk.type==='text').map(bk=>bk.text).join('\n');
    return { reply, tool_calls: [], raw:d, usage:d.usage||{}, latency_ms: Date.now()-t0 };
  }

  if (p==='gemini') {
    const system = messages.filter(m=>m.role==='system').map(m=>m.content).join('\n');
    const contents = messages.filter(m=>m.role!=='system').map(m=>({ role: m.role==='assistant'?'model':'user', parts:[{text:m.content}] }));
    const r = await fetch(`${b}/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(k)}`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ contents, ...(system?{systemInstruction:{parts:[{text:system}]}}:{}), generationConfig:{temperature: payload.temperature ?? 0.2, maxOutputTokens: payload.max_tokens ?? 800} }) });
    const d = await r.json().catch(()=> ({}));
    if (!r.ok) throw new Error(d?.error?.message || `Provider error ${r.status}`);
    const reply = (d.candidates||[]).flatMap(c=>(c.content?.parts||[])).map(p=>p.text||'').join('\n');
    return { reply, tool_calls: [], raw:d, usage:d.usageMetadata||{}, latency_ms: Date.now()-t0 };
  }

  if (p==='ollama') {
    const r = await fetch(`${b}/api/chat`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ model, messages, stream:false, options:{temperature: payload.temperature ?? 0.2, num_predict: payload.max_tokens ?? 800} }) });
    const d = await r.json().catch(()=> ({}));
    if (!r.ok) throw new Error(d?.error || `Provider error ${r.status}`);
    return { reply: d?.message?.content || '', tool_calls: [], raw:d, usage:{}, latency_ms: Date.now()-t0 };
  }

  throw new Error('Unsupported provider');
}

async function directTest(config) {
  const t0 = Date.now();
  try {
    const model = config.model || (await directListModels(config))[0]?.id;
    if (!model) throw new Error('No model selected');
    const res = await directChat({ ...config, model, messages:[{role:'user', content: config.prompt || 'Reply with the word: ok'}], temperature:0, max_tokens:16 });
    return { ok:true, provider: config.provider, model, reply: res.reply, latency_ms: Date.now()-t0 };
  } catch (e) {
    return { ok:false, provider: config.provider, model: config.model, reply:'', latency_ms: Date.now()-t0, error: e.message };
  }
}

export const api = {
  getProviders: async () => {
    if (await backendAvailable()) { try { return await request('/api/providers'); } catch {} }
    return { providers: PROVIDERS };
  },
  listModels: async (config) => {
    if (await backendAvailable()) { try { return await request('/api/providers/models', { method: 'POST', body: JSON.stringify(config) }); } catch (e) { /* fallback to direct */ } }
    const models = await directListModels(config);
    return { models };
  },
  testConnection: async (config) => {
    if (await backendAvailable()) { try { return await request('/api/providers/test', { method: 'POST', body: JSON.stringify(config) }); } catch (e) { /* fallback */ } }
    return await directTest(config);
  },
  chat: async (payload) => {
    if (await backendAvailable()) { try { return await request('/api/play/chat', { method: 'POST', body: JSON.stringify(payload) }); } catch (e) { /* fallback */ } }
    return await directChat(payload);
  },
};
