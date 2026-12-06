import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { Avatar, Empty, STATUS_LABELS, StatusPill, timeAgo } from '../components/bits'

const TABS = ['all', 'follow_up_due', 'draft', 'sent', 'replied', 'meeting', 'not_interested', 'no_reply']

export default function Tracker() {
  const [data, setData] = useState(null)
  const [tab, setTab] = useState('all')

  useEffect(() => {
    api.outreach().then(setData)
  }, [])

  if (!data) return <div className="page"><p className="muted">Loading…</p></div>

  const { counts, items } = data
  const total = items.length
  const sent = items.filter((i) => i.status !== 'draft').length
  const replies = (counts.replied || 0) + (counts.meeting || 0)

  const shown = items.filter((i) => {
    if (tab === 'all') return true
    if (tab === 'follow_up_due') return i.follow_up_due
    return i.status === tab
  })

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>Outreach</h1>
          <p className="lede">Who you've written to and what happened next.</p>
        </div>
      </header>

      <div className="stats">
        <Stat label="Emails drafted" value={total} />
        <Stat label="Sent" value={sent} />
        <Stat label="Replies" value={replies} sub={sent ? `${Math.round((replies / sent) * 100)}% reply rate` : ''} />
        <Stat label="Meetings" value={counts.meeting || 0} />
        <Stat label="Follow-up due" value={counts.follow_up_due || 0} highlight={counts.follow_up_due > 0} />
      </div>

      <div className="tabs">
        {TABS.map((t) => {
          const n = t === 'all' ? total : counts[t] || 0
          return (
            <button key={t} className={'tab' + (tab === t ? ' active' : '')} onClick={() => setTab(t)}>
              {t === 'all' ? 'All' : t === 'follow_up_due' ? 'Follow up' : STATUS_LABELS[t]} <span className="count">{n}</span>
            </button>
          )
        })}
      </div>

      {shown.length === 0 ? (
        <Empty title={total ? 'Nothing in this bucket' : 'No outreach yet'}>
          {!total && <p>Pick someone from <Link to="/people">People to contact</Link> and draft your first email.</p>}
        </Empty>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th>Person</th>
              <th>Subject</th>
              <th>Status</th>
              <th>Last update</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((i) => (
              <tr key={i.id}>
                <td>
                  <Link to={`/outreach/${i.id}`} className="row gap center">
                    <Avatar name={i.person.name} size={32} />
                    <div>
                      <div className="strong">{i.person.name}</div>
                      <div className="muted small">{i.person.startup_name}</div>
                    </div>
                  </Link>
                </td>
                <td className="subject-cell">
                  <Link to={`/outreach/${i.id}`}>{i.subject}</Link>
                  {i.notes && <div className="muted small clamp">{i.notes}</div>}
                </td>
                <td>
                  <StatusPill status={i.status} />
                  {i.follow_up_due && <span className="pill status-follow">Follow up</span>}
                </td>
                <td className="muted small">{timeAgo(i.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

function Stat({ label, value, sub, highlight }) {
  return (
    <div className={'stat' + (highlight ? ' highlight' : '')}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
      {sub && <div className="faint small">{sub}</div>}
    </div>
  )
}
