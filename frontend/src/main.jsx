import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import VoiceCall from './pages/VoiceCall.jsx'
import Dashboard from './pages/Dashboard.jsx'
import CallHistory from './pages/CallHistory.jsx'
import { api, unlock } from './services/api.js'
import './style.css'

const PAGES = [
  { name: 'Call console',  icon: '◉' },
  { name: 'Dashboard',     icon: '▥' },
  { name: 'Call history',  icon: '◷' },
]

function App() {
  const [access, setAccess] = useState('')
  const [workspace, setWorkspace] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load() {
    setError('')
    try {
      const { access } = await api('/health')
      setAccess(access)
      if (access === 'shared-demo') setWorkspace(await unlock(''))
    } catch (e) { setError(e.message) }
  }

  useEffect(() => { load() }, [])

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const key = new FormData(form).get('key').trim()
    if (!key) return
    setBusy(true); setError('')
    try { setWorkspace(await unlock(key)) }
    catch (e) { setError(e.message); form.elements.key.focus() }
    finally { setBusy(false) }
  }

  if (workspace) return <Workspace workspace={workspace} />
  return (
    <main className="access-screen">
      <section className="card">
        <h1>FlowCRM workspace</h1>
        {access === 'keyed' ? (
          <form className="access-form" onSubmit={submit}>
            <label htmlFor="workspace-key">Workspace key</label>
            <input id="workspace-key" name="key" type="password" autoComplete="off" required />
            <button className="primary" disabled={busy}>{busy ? 'Checking…' : 'Unlock workspace'}</button>
          </form>
        ) : access === 'unconfigured' ? (
          <p className="hint">Set a server workspace key or explicitly enable the shared text demo, then restart the server.</p>
        ) : !error && <p role="status" className="hint">Checking workspace access…</p>}
        {error && <p role="alert" className="error">{error}</p>}
        {error && access !== 'keyed' && <button className="secondary" onClick={load}>Try again</button>}
      </section>
    </main>
  )
}

function Workspace({ workspace }) {
  const [page, setPage] = useState('Call console')

  return (
    <div className="workspace">
      <aside className="sidebar">
        <div className="brand">
          <span className="logo">∿</span>
          <div>FlowCRM<small>VOICE WORKSPACE</small></div>
        </div>
        <nav aria-label="Workspace">
          {PAGES.map(({ name, icon }) => (
            <button key={name}
              className={page === name ? 'selected' : ''}
              aria-current={page === name ? 'page' : undefined}
              onClick={() => setPage(name)}>
              <span aria-hidden="true">{icon}</span>{name}
            </button>
          ))}
        </nav>
      </aside>
      <main>
        {workspace.access === 'shared-demo' && <p className="notice">
          <strong>Shared demo:</strong> visitors can see transcripts, leads, and bookings. Use fictional details only.
        </p>}
        <div hidden={page !== 'Call console'}><VoiceCall voiceConfigured={workspace.voice_configured} /></div>
        {page === 'Dashboard'    && <Dashboard />}
        {page === 'Call history' && <CallHistory />}
      </main>
    </div>
  )
}

createRoot(document.getElementById('root')).render(<App />)
