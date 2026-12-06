import { useState } from 'react'

export function TagInput({ value = [], onChange, placeholder, suggestions = [] }) {
  const [draft, setDraft] = useState('')

  const add = (raw) => {
    const tag = raw.trim()
    if (!tag || value.some((v) => v.toLowerCase() === tag.toLowerCase())) return
    onChange([...value, tag])
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault()
      add(draft)
      setDraft('')
    } else if (e.key === 'Backspace' && !draft && value.length) {
      onChange(value.slice(0, -1))
    }
  }

  const unused = suggestions.filter((s) => !value.includes(s))

  return (
    <div>
      <div className="tag-input">
        {value.map((tag) => (
          <span key={tag} className="chip">
            {tag}
            <button type="button" onClick={() => onChange(value.filter((v) => v !== tag))} aria-label={`Remove ${tag}`}>
              ×
            </button>
          </span>
        ))}
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          onBlur={() => { add(draft); setDraft('') }}
          placeholder={value.length ? '' : placeholder}
        />
      </div>
      {unused.length > 0 && (
        <div className="suggestions">
          {unused.map((s) => (
            <button type="button" key={s} className="chip ghost" onClick={() => add(s)}>
              + {s}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

export function Score({ value }) {
  const tone = value >= 60 ? 'high' : value >= 35 ? 'mid' : 'low'
  return (
    <div className={'score ' + tone} title="Match score out of 100">
      {value}
    </div>
  )
}

export const STATUS_LABELS = {
  draft: 'Draft',
  sent: 'Sent',
  replied: 'Replied',
  meeting: 'Meeting booked',
  not_interested: 'Not interested',
  no_reply: 'No reply',
}

export function StatusPill({ status }) {
  if (!status) return null
  return <span className={'pill status-' + status}>{STATUS_LABELS[status] || status}</span>
}

export function Avatar({ name, size = 40 }) {
  const initials = (name || '?')
    .split(' ')
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
  // stable colour per name so the list doesn't look random on every render
  let hash = 0
  for (const ch of name || '') hash = (hash * 31 + ch.charCodeAt(0)) % 360
  return (
    <div className="avatar" style={{ width: size, height: size, background: `hsl(${hash} 35% 88%)`, color: `hsl(${hash} 40% 30%)` }}>
      {initials}
    </div>
  )
}

export function Empty({ title, children }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children}
    </div>
  )
}

export function timeAgo(iso) {
  if (!iso) return ''
  const diff = (Date.now() - new Date(iso).getTime()) / 1000
  if (diff < 60) return 'just now'
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}
