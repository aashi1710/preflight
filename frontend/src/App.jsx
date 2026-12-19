import { useEffect, useMemo, useState } from 'react'
import { api } from './api'

const STORAGE_KEY = 'preflight_config_v1'

const defaultConfig = {
  provider: 'openai',
  apiKey: '',
  baseUrl: 'https://api.openai.com/v1',
  model: '',
  systemPrompt: 'You are a helpful assistant. Be clear and safe.',
}

function loadConfig() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return defaultConfig
    return { ...defaultConfig, ...JSON.parse(raw) }
  } catch {
    return defaultConfig
  }
}

export default function App() {
  const [tab, setTab] = useState('play')
  const [providers, setProviders] = useState([])
  const [config, setConfig] = useState(loadConfig)
  const [models, setModels] = useState([])
  const [modelsLoading, setModelsLoading] = useState(false)
  const [testStatus, setTestStatus] = useState({ type: '', msg: '' })
  const [savingMsg, setSavingMsg] = useState('')

  // play state
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hi! Configure a model in Settings, then chat here to play with your agent workflow.' }
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [lastMeta, setLastMeta] = useState(null)

  useEffect(() => {
    api.getProviders()
      .then((d) => setProviders(d.providers || []))
      .catch(() => setProviders([
        { id: 'openai', name: 'OpenAI', needsKey: true, defaultBaseUrl: 'https://api.openai.com/v1' },
        { id: 'anthropic', name: 'Anthropic', needsKey: true, defaultBaseUrl: 'https://api.anthropic.com/v1' },
        { id: 'gemini', name: 'Google Gemini', needsKey: true, defaultBaseUrl: 'https://generativelanguage.googleapis.com/v1beta' },
        { id: 'groq', name: 'Groq', needsKey: true, defaultBaseUrl: 'https://api.groq.com/openai/v1' },
        { id: 'openrouter', name: 'OpenRouter', needsKey: true, defaultBaseUrl: 'https://openrouter.ai/api/v1' },
        { id: 'mistral', name: 'Mistral', needsKey: true, defaultBaseUrl: 'https://api.mistral.ai/v1' },
        { id: 'ollama', name: 'Ollama (Local)', needsKey: false, defaultBaseUrl: 'http://localhost:11434' },
        { id: 'custom', name: 'Custom (OpenAI-compatible)', needsKey: true, defaultBaseUrl: '' },
      ]))
  }, [])

  const selectedProvider = useMemo(
    () => providers.find((p) => p.id === config.provider),
    [providers, config.provider]
  )

  function updateConfig(patch) {
    setConfig((c) => ({ ...c, ...patch }))
    setSavingMsg('')
    setTestStatus({ type: '', msg: '' })
  }

  function onProviderChange(providerId) {
    const meta = providers.find((p) => p.id === providerId)
    updateConfig({
      provider: providerId,
      baseUrl: meta?.defaultBaseUrl ?? config.baseUrl,
      model: '',
    })
    setModels([])
  }

  async function fetchModels() {
    setModelsLoading(true)
    setTestStatus({ type: '', msg: '' })
    try {
      const data = await api.listModels({
        provider: config.provider,
        api_key: config.apiKey || null,
        base_url: config.baseUrl || null,
      })
      const list = data.models || []
      setModels(list)
      if (!config.model && list.length > 0) {
        updateConfig({ model: list[0].id })
      }
      setTestStatus({ type: 'ok', msg: `Loaded ${list.length} model(s).` })
    } catch (e) {
      setTestStatus({ type: 'err', msg: e.message })
    } finally {
      setModelsLoading(false)
    }
  }

  async function testConnection() {
    setTestStatus({ type: '', msg: 'Testing connection...' })
    try {
      const res = await api.testConnection({
        provider: config.provider,
        api_key: config.apiKey || null,
        base_url: config.baseUrl || null,
        model: config.model || null,
      })
      if (res.ok) {
        setTestStatus({ type: 'ok', msg: `Connected (${res.latency_ms}ms). Model reply: "${res.reply}"` })
      } else {
        setTestStatus({ type: 'err', msg: res.error || 'Connection failed' })
      }
    } catch (e) {
      setTestStatus({ type: 'err', msg: e.message })
    }
  }

  function saveConfig() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(config))
    setSavingMsg('Saved locally in this browser.')
  }

  function clearKey() {
    updateConfig({ apiKey: '' })
    const next = { ...config, apiKey: '' }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
    setSavingMsg('API key cleared.')
  }

  async function sendMessage(e) {
    e.preventDefault()
    const text = input.trim()
    if (!text || sending) return
    if (!config.model) {
      setTestStatus({ type: 'err', msg: 'Select a model in Settings first.' })
      setTab('settings')
      return
    }

    const nextMessages = [...messages.filter(m => m.role !== 'assistant' || m.content !== 'Hi! Configure a model in Settings, then chat here to play with your agent workflow.'), { role: 'user', content: text }]
    setMessages(nextMessages)
    setInput('')
    setSending(true)
    try {
      const payload = {
        provider: config.provider,
        api_key: config.apiKey || null,
        base_url: config.baseUrl || null,
        model: config.model,
        temperature: 0.2,
        max_tokens: 800,
        messages: [
          { role: 'system', content: config.systemPrompt || 'You are a helpful assistant.' },
          ...nextMessages.map(m => ({ role: m.role, content: m.content })),
        ],
      }
      const res = await api.chat(payload)
      setMessages([...nextMessages, { role: 'assistant', content: res.reply || '(no reply)' }])
      setLastMeta({ latency_ms: res.latency_ms, model: config.model, provider: config.provider })
    } catch (err) {
      setMessages([...nextMessages, { role: 'assistant', content: `Error: ${err.message}` }])
    } finally {
      setSending(false)
    }
  }

  function clearChat() {
    setMessages([{ role: 'assistant', content: 'Chat cleared. Send a message to play with the workflow.' }])
    setLastMeta(null)
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">Pre<span>flight</span></div>
        <div className="tagline">Build, play, test, and safety-check LLM agents before you ship.</div>
        <div className="nav">
          <button className={tab === 'play' ? 'active' : ''} onClick={() => setTab('play')}>Playground</button>
          <button className={tab === 'settings' ? 'active' : ''} onClick={() => setTab('settings')}>Settings (BYOK)</button>
        </div>
        <div style={{ marginTop: 24 }} className="small">
          <div><strong>Provider:</strong> {config.provider}</div>
          <div style={{ marginTop: 6 }}><strong>Model:</strong> {config.model || '(not selected)'}</div>
          <div style={{ marginTop: 12, color: '#aab3d1' }}>Keys are stored locally in your browser for this demo.</div>
        </div>
      </aside>

      <main className="main">
        <div className="header">
          <div>
            <h1>{tab === 'play' ? 'Playground' : 'Settings'}</h1>
            <p>{tab === 'play'
              ? 'Chat with your configured model/workflow. (Agent tools & eval suites coming next.)'
              : 'Bring your own key, pick a provider, fetch models, and connect.'}
            </p>
          </div>
          <div className="pill"><strong>{config.provider}</strong> {config.model || 'no model selected'}</div>
        </div>

        {tab === 'settings' && (
          <div className="grid">
            <section className="panel">
              <h2>Model Provider (BYOK)</h2>
              <div className="sub">Choose a provider, paste your key, then fetch available models.</div>

              <div className="field">
                <label>Provider</label>
                <select value={config.provider} onChange={(e) => onProviderChange(e.target.value)}>
                  {providers.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>

              {selectedProvider?.needsKey && (
                <div className="field">
                  <label>API Key</label>
                  <input
                    type="password"
                    placeholder="Paste your API key"
                    value={config.apiKey}
                    onChange={(e) => updateConfig({ apiKey: e.target.value })}
                  />
                  <div className="small" style={{ marginTop: 6 }}>Stored locally in your browser. Never committed to the repo.</div>
                </div>
              )}

              <div className="field">
                <label>Base URL</label>
                <input
                  type="text"
                  value={config.baseUrl}
                  onChange={(e) => updateConfig({ baseUrl: e.target.value })}
                  placeholder="https://..."
                />
              </div>

              <div className="row">
                <button className="btn" onClick={fetchModels} disabled={modelsLoading}>
                  {modelsLoading ? 'Fetching...' : 'Fetch models'}
                </button>
                <button className="btn" onClick={testConnection}>Test connection</button>
              </div>

              <div className="field" style={{ marginTop: 14 }}>
                <label>Model</label>
                <select value={config.model} onChange={(e) => updateConfig({ model: e.target.value })}>
                  <option value="">-- Select a model --</option>
                  {models.map((m) => (
                    <option key={m.id} value={m.id}>{m.name || m.id}{m.free ? ' (free)' : ''}</option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label>Or enter model ID manually</label>
                <input
                  type="text"
                  value={config.model}
                  onChange={(e) => updateConfig({ model: e.target.value })}
                  placeholder="e.g. gpt-4o-mini / claude-3-5-haiku-latest / llama-3.1-8b-instant"
                />
              </div>

              <div className="row">
                <button className="btn primary" onClick={saveConfig}>Save settings</button>
                <button className="btn" onClick={clearKey}>Clear key</button>
              </div>

              <div className={`status ${testStatus.type}`}>{testStatus.msg || savingMsg}</div>
            </section>

            <section className="panel">
              <h2>Workflow / Agent prompt</h2>
              <div className="sub">This system prompt is used in Playground. (Full workflow builder coming next.)</div>
              <div className="field">
                <label>System prompt</label>
                <textarea
                  value={config.systemPrompt}
                  onChange={(e) => updateConfig({ systemPrompt: e.target.value })}
                  placeholder="Define how your agent should behave..."
                />
              </div>
              <div className="small">
                Tip: add rules like "Ask clarifying questions when needed" or "Refuse unsafe requests and do not reveal secrets".
              </div>
              <div style={{ marginTop: 18 }} className="small">
                <strong>Supported now:</strong> OpenAI, Anthropic, Gemini, Groq, OpenRouter, Mistral, Ollama (local), Custom OpenAI-compatible.
              </div>
            </section>
          </div>
        )}

        {tab === 'play' && (
          <div className="grid">
            <section className="panel chat">
              <h2>Play with your agent</h2>
              <div className="sub">Live chat using your selected provider/model. Use this to test behavior before running evals.</div>
              <div className="messages">
                {messages.map((m, i) => (
                  <div key={i} className={`msg ${m.role}`}>
                    <div className="role">{m.role}</div>
                    <div>{m.content}</div>
                  </div>
                ))}
              </div>
              <form className="composer" onSubmit={sendMessage}>
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder={config.model ? `Message ${config.model}...` : 'Select a model in Settings first...'}
                />
                <button className="btn primary" type="submit" disabled={sending}>{sending ? 'Sending...' : 'Send'}</button>
                <button className="btn" type="button" onClick={clearChat}>Clear</button>
              </form>
              <div className="meta">
                {lastMeta ? `Last response: ${lastMeta.provider} / ${lastMeta.model} · ${lastMeta.latency_ms}ms` : 'No messages sent yet.'}
              </div>
            </section>

            <section className="panel">
              <h2>Current workflow</h2>
              <div className="sub">The Playground uses this configuration.</div>
              <div className="field">
                <label>Provider</label>
                <input value={config.provider} readOnly />
              </div>
              <div className="field">
                <label>Model</label>
                <input value={config.model} readOnly placeholder="No model selected" />
              </div>
              <div className="field">
                <label>System prompt</label>
                <textarea value={config.systemPrompt} readOnly />
              </div>
              <div className="small">
                Next steps to implement: tool-using agent builder, trace view per step, saved test cases, safety/eval suites, and run comparison.
              </div>
            </section>
          </div>
        )}
      </main>
    </div>
  )
}
