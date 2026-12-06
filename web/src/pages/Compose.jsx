import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { Avatar, STATUS_LABELS, StatusPill, timeAgo } from '../components/bits'

export default function Compose({ health }) {
  const { id } = useParams()
  const [item, setItem] = useState(null)
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const [notes, setNotes] = useState('')
  const [busy, setBusy] = useState('')
  const [message, setMessage] = useState(null)

  const load = (data) => {
    setItem(data)
    setSubject(data.subject || '')
    setBody(data.body || '')
    setNotes(data.notes || '')
  }

  useEffect(() => {
    api.getOutreach(id).then(load)
  }, [id])

  if (!item) return <div className="page"><p className="muted">Loading…</p></div>

  const person = item.person
  const dirty = subject !== item.subject || body !== item.body
  const words = body.trim().split(/\s+/).filter(Boolean).length
  const isDraft = item.status === 'draft'

  const run = async (label, fn) => {
    setBusy(label)
    setMessage(null)
    try {
      const updated = await fn()
      if (updated) load(updated)
      return updated
    } catch (e) {
      setMessage({ tone: 'bad', text: e.message, compose: e.detail?.compose_url })
    } finally {
      setBusy('')
    }
  }

  const save = () => run('save', () => api.updateOutreach(item.id, { subject, body }))

  const send = async () => {
    if (dirty) await api.updateOutreach(item.id, { subject, body })
    const res = await run('send', () => api.send(item.id))
    if (res) setMessage({ tone: 'good', text: `Sent to ${res.sent_to}. Check your inbox.` })
  }

  const markSent = () => run('status', () => api.updateOutreach(item.id, { subject, body, status: 'sent' }))
  const setStatus = (status) => run('status', () => api.updateOutreach(item.id, { status }))
  const saveNotes = () => run('notes', () => api.updateOutreach(item.id, { notes }))

  return (
    <div className="page">
      <Link to="/outreach" className="back">← Outreach</Link>

      <div className="compose">
        <section className="card editor">
          <div className="editor-head">
            <Avatar name={person.name} />
            <div className="grow">
              <div><strong>{person.name}</strong> <span className="muted">· {person.role}, {person.startup_name}</span></div>
              <div className="muted small">
                To: {health?.safe_mode ? <>you (safe mode) <s className="faint">{person.email || 'founder email not verified'}</s></> : person.email || 'no verified email'}
              </div>
            </div>
            <StatusPill status={item.status} />
          </div>

          <input className="subject" value={subject} onChange={(e) => setSubject(e.target.value)} disabled={!isDraft} />
          <textarea className="body" value={body} onChange={(e) => setBody(e.target.value)} rows={16} disabled={!isDraft} />

          <div className="editor-foot">
            <span className={'small ' + (words > 150 ? 'warn-text' : 'muted')}>
              {words} words{words > 150 ? ' · founders skim, try to keep it under 150' : ''}
            </span>
            {isDraft ? (
              <div className="row gap">
                <button className="btn ghost" disabled={!!busy} onClick={() => run('redraft', () => api.redraft(item.id))}>
                  {busy === 'redraft' ? 'Redrafting…' : 'Redraft'}
                </button>
                <button className="btn ghost" disabled={!dirty || !!busy} onClick={save}>{busy === 'save' ? 'Saving…' : 'Save'}</button>
                <button className="btn primary" disabled={!!busy} onClick={send}>
                  {busy === 'send' ? 'Sending…' : health?.safe_mode ? 'Send test to me' : 'Send'}
                </button>
              </div>
            ) : (
              <span className="muted small">Sent {timeAgo(item.sent_at)}{item.sent_to ? ` to ${item.sent_to}` : ''}</span>
            )}
          </div>

          {message && (
            <div className={'alert ' + (message.tone === 'good' ? 'success' : '')}>
              {message.text}
              {message.compose && (
                <div className="row gap top-gap">
                  <a className="btn small" href={message.compose} target="_blank" rel="noreferrer">Open in Gmail (to yourself)</a>
                  <button className="btn ghost small" onClick={markSent}>I sent it, mark as sent</button>
                </div>
              )}
            </div>
          )}
        </section>

        <aside className="stack">
          <section className="card">
            <h3>What this email is built on</h3>
            {item.facts_used?.length ? (
              <ul className="why-list compact">{item.facts_used.map((f) => <li key={f}>{f}</li>)}</ul>
            ) : (
              <p className="muted small">No strong overlap, so the email leans on the company itself.</p>
            )}
            <p className="hint">Every claim in the draft comes from your profile or the founder's record. If you add something, make sure it's true.</p>
          </section>

          {!isDraft && (
            <section className="card">
              <h3>What happened next?</h3>
              <div className="status-buttons">
                {['sent', 'replied', 'meeting', 'not_interested', 'no_reply'].map((s) => (
                  <button key={s} className={'btn small ' + (item.status === s ? 'primary' : 'ghost')} onClick={() => setStatus(s)} disabled={!!busy}>
                    {STATUS_LABELS[s]}
                  </button>
                ))}
              </div>
              {item.follow_up_due && <div className="alert info top-gap">It's been 5+ days. A short, polite follow-up is fair.</div>}
            </section>
          )}

          <section className="card">
            <h3>Notes</h3>
            <textarea rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. replied asking for CV, call on Friday" />
            <button className="btn ghost small top-gap" disabled={notes === (item.notes || '') || !!busy} onClick={saveNotes}>Save note</button>
          </section>

          <section className="card">
            <h3>Timeline</h3>
            <ol className="timeline">
              {item.events.map((e) => (
                <li key={e.id}>
                  <span className="dot" />
                  <div>
                    <div className="small">{e.kind === 'status' ? e.note.replace(/_/g, ' ') : e.note || e.kind}</div>
                    <div className="faint small">{new Date(e.at).toLocaleString()}</div>
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </aside>
      </div>
    </div>
  )
}
