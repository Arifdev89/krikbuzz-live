import { useEffect, useState } from 'react'
import SignInPrompt from '../components/SignInPrompt'
import { api, errorText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { Table } from './LiveTabs'

const BUCKETS = ['0-5', '6-10', '11+']

export function PredictionsTab({ matchId, board, versions }) {
  const { user } = useAuth()
  const [data, setData] = useState(null)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const live = board.innings[board.innings.length - 1]
  const over = Math.ceil(live.legal_balls / 6) // changes when a new over starts

  const load = () => api.get(`/matches/${matchId}/predictions`).then((r) => setData(r.data))
    .catch((e) => setMessage(errorText(e)))
  useEffect(() => {
    if (user) load()
  }, [user, matchId, over, live.number, versions.leaderboard, board.seq <= board.cycle_start_seq + 1])

  if (!user) return <SignInPrompt action="predict the next over" />
  if (!data) return <p className="text-muted">{message || 'Loading…'}</p>

  const target = data.open[0]
  const mine = (t) => data.predictions.find((p) => p.cycle === t.cycle && p.innings === t.innings && p.over === t.over)
  const chosen = target && mine(target)

  const predict = async (bucket) => {
    setBusy(true)
    setMessage('')
    try {
      await api.post(`/matches/${matchId}/predictions`, { innings: target.innings, over: target.over, bucket })
      setMessage('Locked in!')
    } catch (error) {
      setMessage(errorText(error))
    }
    await load()
    setBusy(false)
  }

  return (
    <div className="space-y-4">
      <section className="card">
        {target ? (
          <>
            <h2 className="font-semibold">Runs in over {target.over}, innings {target.innings}?</h2>
            <p className="text-sm text-muted">Closes when the over starts. Exact 10 pts, one bucket off 3 pts.</p>
            <div className="mt-3 grid grid-cols-3 gap-2">
              {BUCKETS.map((b) => (
                <button key={b} disabled={busy || Boolean(chosen)} onClick={() => predict(b)}
                  className={chosen?.bucket === b ? 'btn !opacity-100' : 'btn-ghost text-lg'}>{b}</button>
              ))}
            </div>
          </>
        ) : <p className="text-muted">No over is open right now. The next match starts shortly.</p>}
        <p role="status" className="mt-2 text-sm text-volt">{message}</p>
      </section>
      <section className="card">
        <h2 className="mb-2 font-semibold">Your predictions</h2>
        <Table head={['Over', 'Pick', 'Actual', 'Points']}
          rows={data.predictions.map((p) => ({
            key: p.id,
            cells: [`Match ${p.cycle} · Inn ${p.innings} · Over ${p.over}`, p.bucket, p.actual_runs ?? '–', p.points ?? 'pending'],
          }))} />
      </section>
    </div>
  )
}

export function LeaderboardTab({ matchId, versions }) {
  const [rows, setRows] = useState(null)
  useEffect(() => {
    api.get(`/matches/${matchId}/leaderboard`).then((r) => setRows(r.data.leaderboard)).catch(() => {})
  }, [matchId, versions.leaderboard, versions.connection])
  if (!rows) return <p className="text-muted">Loading leaderboard…</p>
  return (
    <section className="card">
      {rows.length ? (
        <Table head={['Rank / fan', 'Points', 'Correct', 'Predictions']}
          rows={rows.map((r) => ({
            key: r.user_id,
            cells: [`${r.rank}. ${r.username}`, r.total_points, r.correct_predictions, r.prediction_count],
          }))} />
      ) : <p className="text-muted">No predictions yet. Be the first.</p>}
    </section>
  )
}
