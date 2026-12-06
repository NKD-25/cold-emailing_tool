import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Startups() {
  const [startups, setStartups] = useState(null)
  const [sector, setSector] = useState('')

  useEffect(() => {
    api.startups().then(setStartups)
  }, [])

  if (!startups) return <div className="page"><p className="muted">Loading…</p></div>

  const sectors = [...new Set(startups.map((s) => s.sector))].sort()
  const shown = sector ? startups.filter((s) => s.sector === sector) : startups
  const founders = startups.reduce((n, s) => n + s.founder_count, 0)

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>Startup database</h1>
          <p className="lede">
            {startups.length} Indian startups and {founders} founders, hand-picked and sourced from public company pages.
            This is the pool the recommendations come from.
          </p>
        </div>
      </header>

      <div className="filters">
        <select value={sector} onChange={(e) => setSector(e.target.value)}>
          <option value="">All sectors</option>
          {sectors.map((s) => <option key={s}>{s}</option>)}
        </select>
        <span className="muted small">{shown.length} startups</span>
      </div>

      <div className="startup-grid">
        {shown.map((s) => (
          <article key={s.id} className="card startup">
            <div className="row between">
              <h3>{s.name}</h3>
              <span className="chip small">{s.sector}</span>
            </div>
            <div className="muted small">{s.city} · founded {s.founded} · {s.stage}</div>
            <p className="small">{s.about}</p>
            <p className="small note">{s.why}</p>
            <div className="row between small top-auto">
              <span className="muted">{s.founder_count} founder{s.founder_count === 1 ? '' : 's'}</span>
              <a href={s.website} target="_blank" rel="noreferrer">{s.domain} ↗</a>
            </div>
          </article>
        ))}
      </div>
    </div>
  )
}
