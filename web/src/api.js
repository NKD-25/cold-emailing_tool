async function request(path, options = {}) {
  const res = await fetch('/api' + path, {
    ...options,
    headers: options.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
  })
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    const err = new Error(typeof detail === 'string' ? detail : detail?.message || 'Something went wrong')
    err.detail = detail
    throw err
  }
  return data
}

const json = (method, body) => ({ method, body: JSON.stringify(body) })

export const api = {
  health: () => request('/health'),

  getProfile: () => request('/profile'),
  saveProfile: (profile) => request('/profile', json('PUT', profile)),
  parseCv: (file, text) => {
    const form = new FormData()
    if (file) form.append('file', file)
    if (text) form.append('text', text)
    return request('/profile/parse', { method: 'POST', body: form })
  },

  people: (params = {}) => request('/people?' + new URLSearchParams(params)),
  person: (id) => request(`/people/${id}`),
  startups: () => request('/startups'),

  outreach: () => request('/outreach'),
  getOutreach: (id) => request(`/outreach/${id}`),
  startOutreach: (personId) => request('/outreach', json('POST', { person_id: personId })),
  updateOutreach: (id, patch) => request(`/outreach/${id}`, json('PATCH', patch)),
  redraft: (id) => request(`/outreach/${id}/redraft`, { method: 'POST' }),
  send: (id) => request(`/outreach/${id}/send`, { method: 'POST' }),
}
