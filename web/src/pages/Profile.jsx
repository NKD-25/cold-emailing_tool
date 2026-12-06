import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { TagInput } from '../components/bits'

const EMPTY = {
  name: '', email: '', headline: '', location: '', looking_for: '', pitch: '',
  education: [], companies: [], skills: [], interests: [], cities: [], stages: [],
}

const SECTORS = ['fintech', 'devtools', 'saas', 'ai', 'commerce', 'consumer', 'edtech', 'healthtech', 'mobility', 'climate', 'spacetech', 'media']
const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Gurugram', 'Noida', 'Hyderabad', 'Chennai', 'Pune']
const STAGES = [
  { value: 'early', label: 'Early (seed to Series A)' },
  { value: 'growth', label: 'Growth (Series B+)' },
  { value: 'late', label: 'Late stage / public' },
]

export default function Profile({ onSaved }) {
  const [profile, setProfile] = useState(EMPTY)
  const [cvText, setCvText] = useState(null)
  const [pasting, setPasting] = useState(false)
  const [pasted, setPasted] = useState('')
  const [parsing, setParsing] = useState(false)
  const [parsedWith, setParsedWith] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const fileRef = useRef()
  const navigate = useNavigate()

  useEffect(() => {
    api.getProfile().then((p) => p && Object.keys(p).length && setProfile({ ...EMPTY, ...p }))
  }, [])

  const set = (key) => (value) => setProfile((p) => ({ ...p, [key]: value }))
  const setField = (key) => (e) => set(key)(e.target.value)

  const parse = async (file, text) => {
    setError('')
    setParsing(true)
    try {
      const facts = await api.parseCv(file, text)
      setCvText(facts.cv_text)
      setParsedWith(facts.parsed_with)
      // merge: keep anything the user already typed, fill the rest from the CV
      setProfile((p) => ({
        ...p,
        name: p.name || facts.name,
        email: p.email || facts.email,
        education: facts.education?.length ? facts.education : p.education,
        companies: facts.companies?.length ? facts.companies : p.companies,
        skills: facts.skills?.length ? facts.skills : p.skills,
        interests: p.interests.length ? p.interests : facts.interests,
        cities: p.cities.length ? p.cities : facts.cities,
        location: p.location || facts.cities?.[0] || '',
      }))
      setPasting(false)
    } catch (e) {
      setError(e.message)
    } finally {
      setParsing(false)
    }
  }

  const save = async (e) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      await api.saveProfile({ ...profile, cv_text: cvText })
      onSaved?.()
      navigate('/people')
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  return (
    <div className="page narrow">
      <header className="page-head">
        <div>
          <h1>Your background</h1>
          <p className="lede">
            Upload your CV and answer a few questions. We pull out the facts we'll use to find people you have
            something in common with. Check them, everything is editable.
          </p>
        </div>
      </header>

      <section className="card upload">
        <div
          className={'dropzone' + (parsing ? ' busy' : '')}
          onClick={() => fileRef.current?.click()}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault()
            const file = e.dataTransfer.files?.[0]
            if (file) parse(file)
          }}
        >
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx,.txt"
            hidden
            onChange={(e) => e.target.files?.[0] && parse(e.target.files[0])}
          />
          <strong>{parsing ? 'Reading your CV…' : cvText ? 'CV read. Drop another to replace it' : 'Drop your CV here'}</strong>
          <span>PDF, DOCX or TXT · or click to browse</span>
        </div>
        <div className="upload-alt">
          {pasting ? (
            <>
              <textarea rows={8} value={pasted} onChange={(e) => setPasted(e.target.value)} placeholder="Paste your CV or LinkedIn 'About' + experience here" />
              <div className="row gap">
                <button className="btn" type="button" disabled={parsing} onClick={() => parse(null, pasted)}>Extract facts</button>
                <button className="btn ghost" type="button" onClick={() => setPasting(false)}>Cancel</button>
              </div>
            </>
          ) : (
            <button className="link" type="button" onClick={() => setPasting(true)}>No CV handy? Paste text instead</button>
          )}
        </div>
        {parsedWith && <p className="hint">Extracted with {parsedWith}. Fix anything that looks off below.</p>}
      </section>

      {error && <div className="alert">{error}</div>}

      <form onSubmit={save} className="stack">
        <section className="card">
          <h2>About you</h2>
          <div className="grid-2">
            <label>Full name<input value={profile.name || ''} onChange={setField('name')} required /></label>
            <label><span className="label-text">Email <span className="hint-inline">(test sends go here)</span></span><input type="email" value={profile.email || ''} onChange={setField('email')} required /></label>
            <label className="span-2">One-line headline
              <input value={profile.headline || ''} onChange={setField('headline')} placeholder="Backend engineer at Flipkart, 2 years in payments" />
            </label>
            <label>Based in<input value={profile.location || ''} onChange={setField('location')} placeholder="Bengaluru" /></label>
          </div>
        </section>

        <section className="card">
          <h2>What we found in your CV</h2>
          <label>Education<TagInput value={profile.education} onChange={set('education')} placeholder="IIT Delhi, BITS Pilani…" /></label>
          <label>Companies (jobs and internships)<TagInput value={profile.companies} onChange={set('companies')} placeholder="Flipkart, Razorpay…" /></label>
          <label>Skills<TagInput value={profile.skills} onChange={set('skills')} placeholder="Python, React, Kafka…" /></label>
        </section>

        <section className="card">
          <h2>A few questions</h2>
          <label>What are you looking for?
            <input value={profile.looking_for || ''} onChange={setField('looking_for')} placeholder="a backend role at a fintech startup" />
          </label>
          <label>Sectors you care about
            <TagInput value={profile.interests} onChange={set('interests')} placeholder="fintech, devtools…" suggestions={SECTORS} />
          </label>
          <label>Cities you'd work in
            <TagInput value={profile.cities} onChange={set('cities')} placeholder="Bengaluru…" suggestions={CITIES} />
          </label>
          <div className="field">
            <span className="field-label">Company stage</span>
            <div className="row gap wrap">
              {STAGES.map((s) => (
                <label key={s.value} className="check">
                  <input
                    type="checkbox"
                    checked={profile.stages.includes(s.value)}
                    onChange={(e) => set('stages')(e.target.checked ? [...profile.stages, s.value] : profile.stages.filter((x) => x !== s.value))}
                  />
                  {s.label}
                </label>
              ))}
            </div>
          </div>
          <label><span className="label-text">Anything else worth knowing? <span className="hint-inline">(used for matching only)</span></span>
            <textarea rows={3} value={profile.pitch || ''} onChange={setField('pitch')} placeholder="Side projects, what you want to build next, why startups…" />
          </label>
        </section>

        <div className="row end">
          <button className="btn primary" disabled={saving}>{saving ? 'Saving…' : 'Save and find people →'}</button>
        </div>
      </form>
    </div>
  )
}
