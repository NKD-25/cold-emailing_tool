import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { Avatar, Score, StatusPill } from '../components/bits'

export default function Person() {
  const { id } = useParams()
  const [person, setPerson] = useState(null)
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    setPerson(null)
    api.person(id).then(setPerson)
  }, [id])

  if (!person) return <div className="page"><p className="muted">Loading…</p></div>

  const draft = async () => {
    setBusy(true)
    try {
      const item = await api.startOutreach(person.id)
      navigate(`/outreach/${item.id}`)
    } catch (e) {
      alert(e.message)
      setBusy(false)
    }
  }

  const existing = person.outreach?.[0]
  const linkedinSearch = 'https://www.linkedin.com/search/results/people/?keywords=' + encodeURIComponent(`${person.name} ${person.startup_name}`)

  return (
    <div className="page narrow">
      <Link to="/people" className="back">← All people</Link>

      <section className="card profile-head">
        <Avatar name={person.name} size={64} />
        <div className="grow">
          <h1>{person.name}</h1>
          <div className="muted">{person.role} at <strong>{person.startup_name}</strong>{person.location ? ` · ${person.location}` : ''}</div>
          <div className="row gap small top-gap">
            <a href={linkedinSearch} target="_blank" rel="noreferrer">Find on LinkedIn ↗</a>
            {person.website && <a href={person.website} target="_blank" rel="noreferrer">{person.domain} ↗</a>}
          </div>
        </div>
        <div className="profile-score">
          <Score value={person.score} />
          <span className="muted small">match</span>
        </div>
      </section>

      <div className="two-col">
        <div className="stack">
          <section className="card">
            <h2>Why they're on your list</h2>
            {person.reasons.length ? (
              <ul className="why-list">
                {person.reasons.map((r) => (
                  <li key={r.kind}>
                    <span>{r.text}</span>
                    <span className="weight">+{r.weight}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">Nothing in common that we can see. A cold email here would be a long shot.</p>
            )}
          </section>

          <section className="card">
            <h2>Background</h2>
            <p>{person.bio}</p>
            <dl className="facts">
              <dt>Education</dt>
              <dd>{person.schools.length ? person.schools.join(', ') : <span className="muted">Not on record</span>}</dd>
              <dt>Before {person.startup_name}</dt>
              <dd>{person.past_companies.length ? person.past_companies.join(', ') : <span className="muted">Not on record</span>}</dd>
              <dt>Email</dt>
              <dd>
                {person.email || <span className="muted">Not found yet</span>}{' '}
                <span className={'pill email-' + person.email_status}>{person.email_status}</span>
              </dd>
            </dl>
          </section>
        </div>

        <div className="stack">
          <section className="card">
            <h2>{person.startup_name}</h2>
            <p>{person.about}</p>
            <dl className="facts">
              <dt>Sector</dt><dd>{person.sector}</dd>
              <dt>Stage</dt><dd>{person.stage}</dd>
              <dt>Founded</dt><dd>{person.founded}</dd>
              <dt>HQ</dt><dd>{person.city}</dd>
            </dl>
            <div className="tags">{person.tags.map((t) => <span key={t} className="chip small">{t}</span>)}</div>
            {person.why && <p className="note"><strong>Why it's in the database:</strong> {person.why}</p>}
            {person.teammates.length > 0 && (
              <div className="top-gap">
                <div className="field-label">Also at {person.startup_name}</div>
                {person.teammates.map((t) => (
                  <div key={t.id}><Link to={`/people/${t.id}`}>{t.name}</Link> <span className="muted small">{t.role}</span></div>
                ))}
              </div>
            )}
          </section>

          <section className="card cta">
            {existing ? (
              <>
                <div className="row between"><span>Outreach</span><StatusPill status={existing.status} /></div>
                <Link className="btn primary block" to={`/outreach/${existing.id}`}>Open email</Link>
              </>
            ) : (
              <button className="btn primary block" disabled={busy} onClick={draft}>
                {busy ? 'Drafting…' : `Draft an email to ${person.name.split(' ')[0]}`}
              </button>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}
