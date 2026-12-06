import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Avatar, Empty, Score, StatusPill } from '../components/bits'

export default function People() {
  const [data, setData] = useState(null)
  const [query, setQuery] = useState('')
  const [sector, setSector] = useState('')
  const [city, setCity] = useState('')
  const [onlyMatches, setOnlyMatches] = useState(true)
  const [busyId, setBusyId] = useState(null)
  const navigate = useNavigate()

  useEffect(() => {
    api.people().then(setData)
  }, [])

  const people = data?.people || []
  const sectors = useMemo(() => [...new Set(people.map((p) => p.sector))].sort(), [people])
  const cities = useMemo(() => [...new Set(people.map((p) => p.city))].sort(), [people])

  const shown = people.filter((p) => {
    if (onlyMatches && data?.has_profile && p.score < 20) return false
    if (sector && p.sector !== sector) return false
    if (city && p.city !== city) return false
    if (query) {
      const hay = `${p.name} ${p.startup_name} ${p.role} ${(p.tags || []).join(' ')}`.toLowerCase()
      if (!hay.includes(query.toLowerCase())) return false
    }
    return true
  })

  const draft = async (person) => {
    setBusyId(person.id)
    try {
      const item = await api.startOutreach(person.id)
      navigate(`/outreach/${item.id}`)
    } catch (e) {
      alert(e.message)
      setBusyId(null)
    }
  }

  if (!data) return <div className="page"><p className="muted">Loading…</p></div>

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>People to contact</h1>
          <p className="lede">
            Founders from {new Set(people.map((p) => p.startup_id)).size} Indian startups, ranked by what you have in common.
          </p>
        </div>
      </header>

      {!data.has_profile && (
        <div className="alert info">
          Add <Link to="/profile">your background</Link> first, otherwise everyone scores zero.
        </div>
      )}

      <div className="filters">
        <input className="search" placeholder="Search name, company, tag…" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select value={sector} onChange={(e) => setSector(e.target.value)}>
          <option value="">All sectors</option>
          {sectors.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={city} onChange={(e) => setCity(e.target.value)}>
          <option value="">All cities</option>
          {cities.map((c) => <option key={c}>{c}</option>)}
        </select>
        {data.has_profile && (
          <label className="check">
            <input type="checkbox" checked={onlyMatches} onChange={(e) => setOnlyMatches(e.target.checked)} />
            Hide weak matches
          </label>
        )}
        <span className="muted small">{shown.length} people</span>
      </div>

      {shown.length === 0 ? (
        <Empty title="Nobody here">
          <p>Try clearing a filter or unticking “Hide weak matches”.</p>
        </Empty>
      ) : (
        <ul className="people-list">
          {shown.map((p) => (
            <li key={p.id} className="person-row">
              <Score value={p.score} />
              <Avatar name={p.name} />
              <div className="person-main">
                <div className="person-title">
                  <Link to={`/people/${p.id}`} className="person-name">{p.name}</Link>
                  <StatusPill status={p.outreach_status} />
                </div>
                <div className="muted small">
                  {p.role} · <strong className="company">{p.startup_name}</strong> · {p.city} · {p.sector}
                </div>
                {p.reasons?.length > 0 && (
                  <ul className="reasons">
                    {p.reasons.slice(0, 3).map((r) => (
                      <li key={r.kind} className={'reason reason-' + r.kind}>{r.text}</li>
                    ))}
                  </ul>
                )}
              </div>
              <div className="person-actions">
                <Link className="btn ghost small" to={`/people/${p.id}`}>Profile</Link>
                <button className="btn small" disabled={busyId === p.id} onClick={() => draft(p)}>
                  {p.outreach_status ? 'Open email' : busyId === p.id ? 'Drafting…' : 'Draft email'}
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
