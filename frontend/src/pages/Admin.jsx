import { useEffect, useState } from 'react'
import { api, errorText } from '../lib/api'
import { Table } from '../tabs/LiveTabs'

const label = (key) => key.replaceAll('_', ' ')

export default function Admin() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  const load = () => api.get('/admin/overview').then((r) => { setData(r.data); setError('') })
    .catch((e) => setError(errorText(e)))
  useEffect(() => {
    load()
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
  }, [])

  const act = async (path, body) => {
    try { await api.post(`/matches/demo/${path}`, body) } catch (e) { setError(errorText(e)) }
    load()
  }

  if (!data) return <p className="text-muted">{error || 'Loading…'}</p>
  const { match, health } = data

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Admin dashboard</h1>
      {error && <p role="alert" className="text-rose-400">{error}</p>}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {Object.entries({ ...data.stats, active_connections: data.active.connections, active_fans: data.active.signed_in_fans }).map(([k, v]) => (
          <div key={k} className="card">
            <p className="text-2xl font-bold">{v}</p>
            <p className="text-xs capitalize text-muted">{label(k)}</p>
          </div>
        ))}
      </div>
      <section className="card">
        <h2 className="font-semibold">{match.title}</h2>
        <p className="text-sm text-muted">
          {match.team_a} v {match.team_b} · match {match.cycle} · seq {match.last_seq} · simulator {match.simulator_running ? 'running' : 'stopped'}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <button className="btn" onClick={() => act('simulator', { action: match.simulator_running ? 'stop' : 'start' })}>
            {match.simulator_running ? 'Stop simulator' : 'Start simulator'}
          </button>
          <button className="btn-ghost" onClick={() => act('simulate', { balls: 1 })}>Simulate 1 ball</button>
          <button className="btn-ghost" onClick={() => act('simulate', { balls: 6 })}>Simulate 6 balls</button>
        </div>
      </section>
      <section className="card">
        <h2 className="mb-2 font-semibold">System health</h2>
        <Table head={['Check', 'Value']}
          rows={[...Object.entries(health), ...Object.entries(data.ai_usage.calls_today).map(([m, n]) => [`AI calls today (${m})`, `${n} / ${data.ai_usage.daily_budget_per_model}`])]
            .map(([k, v]) => ({ key: k, cells: [label(k), String(v)] }))} />
      </section>
      <section className="card">
        <h2 className="mb-2 font-semibold">Chat moderation</h2>
        <Table head={['User', 'Message', 'Category', 'Source']}
          rows={data.moderation.map((m) => ({ key: m.id, cells: [m.username, m.text, m.category, m.source] }))} />
      </section>
      <section className="card">
        <h2 className="mb-2 font-semibold">Registered users (latest 100)</h2>
        <Table head={['Name', 'Email', 'Role']}
          rows={data.users.map((u) => ({ key: u.id, cells: [u.name, u.email, u.role] }))} />
      </section>
    </div>
  )
}
