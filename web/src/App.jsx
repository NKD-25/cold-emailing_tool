import { useEffect, useState } from 'react'
import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { api } from './api'
import Profile from './pages/Profile'
import People from './pages/People'
import Person from './pages/Person'
import Compose from './pages/Compose'
import Tracker from './pages/Tracker'
import Startups from './pages/Startups'

const NAV = [
  { to: '/profile', label: 'Your background', step: 1 },
  { to: '/people', label: 'People to contact', step: 2 },
  { to: '/outreach', label: 'Outreach', step: 3 },
  { to: '/startups', label: 'Startup database' },
]

export default function App() {
  const [health, setHealth] = useState(null)
  const [hasProfile, setHasProfile] = useState(null)

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ ok: false }))
    api.getProfile().then((p) => setHasProfile(Boolean(p?.name || p?.education?.length)))
  }, [])

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">N</span>
          <div>
            <div className="brand-name">Nudge</div>
            <div className="brand-sub">Cold emails to Indian startups</div>
          </div>
        </div>
        <nav>
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to} className="nav-link">
              {item.step ? <span className="nav-step">{item.step}</span> : <span className="nav-step ghost">#</span>}
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          {health && <StatusLine health={health} />}
        </div>
      </aside>

      <main className="content">
        {hasProfile === null ? null : (
          <Routes>
            <Route path="/" element={<Navigate to={hasProfile ? '/people' : '/profile'} replace />} />
            <Route path="/profile" element={<Profile onSaved={() => setHasProfile(true)} />} />
            <Route path="/people" element={<People />} />
            <Route path="/people/:id" element={<Person />} />
            <Route path="/outreach" element={<Tracker />} />
            <Route path="/outreach/:id" element={<Compose health={health} />} />
            <Route path="/startups" element={<Startups />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        )}
      </main>
    </div>
  )
}

function StatusLine({ health }) {
  if (!health.ok) return <div className="status-line bad">API not reachable</div>
  return (
    <div className="status-lines">
      <div className={'status-line ' + (health.safe_mode ? 'good' : 'warn')}>
        {health.safe_mode ? 'Safe mode: emails go to you' : 'Safe mode OFF'}
      </div>
      <div className={'status-line ' + (health.smtp ? 'good' : 'muted')}>
        {health.smtp ? 'SMTP connected' : 'SMTP not set (Gmail link fallback)'}
      </div>
      <div className={'status-line ' + (health.llm ? 'good' : 'muted')}>
        {health.llm ? `Local model: ${health.llm_model}` : 'No local model (rule-based)'}
      </div>
    </div>
  )
}
