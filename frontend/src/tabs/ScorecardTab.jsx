import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../lib/api'
import { Table } from './LiveTabs'

const AXIS = { stroke: '#93a0bd', fontSize: 12 }
const TIP = { contentStyle: { background: '#121a2e', border: '1px solid #232e4a' } }
const COLORS = ['#3ee67e', '#38bdf8']

function Charts({ innings }) {
  const last = Math.max(0, ...innings.flatMap((i) => i.overs_summary.map((o) => o.over)))
  if (!last) return null
  const totals = innings.map(() => 0)
  const data = Array.from({ length: last }, (_, index) => {
    const point = { over: index + 1 }
    innings.forEach((inn, n) => {
      const over = inn.overs_summary.find((o) => o.over === index + 1)
      if (!over) return
      totals[n] += over.runs
      point[`runs${n}`] = over.runs
      point[`total${n}`] = totals[n]
    })
    return point
  })
  const series = (Chart, Series, prefix, title, extra) => (
    <section className="card">
      <h3 className="mb-2 font-semibold">{title}</h3>
      <ResponsiveContainer width="100%" height={220}>
        <Chart data={data} margin={{ left: -24, right: 8 }}>
          <CartesianGrid stroke="#232e4a" vertical={false} />
          <XAxis dataKey="over" {...AXIS} />
          <YAxis allowDecimals={false} {...AXIS} />
          <Tooltip {...TIP} />
          <Legend />
          {innings.map((inn, n) => (
            <Series key={inn.number} dataKey={`${prefix}${n}`} name={inn.batting_team}
              fill={COLORS[n]} stroke={COLORS[n]} isAnimationActive={false} {...extra} />
          ))}
        </Chart>
      </ResponsiveContainer>
    </section>
  )
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {series(BarChart, Bar, 'runs', 'Runs per over', {})}
      {series(LineChart, Line, 'total', 'Score progression', { dot: false, strokeWidth: 2 })}
    </div>
  )
}

function Summaries({ matchId, version }) {
  const [summaries, setSummaries] = useState([])
  useEffect(() => {
    api.get(`/matches/${matchId}/summaries`).then(({ data }) => setSummaries(data.summaries)).catch(() => {})
  }, [matchId, version])
  return summaries.map((s) => (
    <section key={`${s.cycle}-${s.innings}`} className="card">
      <h3 className="font-semibold">
        Innings {s.innings} summary · match {s.cycle}
        <span className="ml-2 text-xs text-muted">{s.data.source === 'ai' ? 'AI written' : 'from match data'}</span>
      </h3>
      <p className="mt-1 text-sm">{s.data.overall}</p>
      <ul className="mt-2 list-disc pl-5 text-sm text-muted">
        {s.data.highlights.map((h) => <li key={h}>{h}</li>)}
      </ul>
      {s.data.wickets.length > 0 && (
        <p className="mt-2 text-sm text-muted">
          Wickets: {s.data.wickets.map((w) => `${w.batter} ${w.runs}/${w.wicket} (${w.over})`).join(', ')}
        </p>
      )}
    </section>
  ))
}

export default function ScorecardTab({ board, versions, matchId }) {
  return (
    <div className="space-y-4">
      {[...board.innings].reverse().map((inn) => (
        <section key={inn.number} className="card space-y-4">
          <h2 className="font-semibold">{inn.batting_team} · {inn.runs}/{inn.wickets} ({inn.overs} ov)</h2>
          <Table head={['Batter', 'R', 'B', '4s', '6s', 'SR']}
            rows={inn.batting.map((b) => ({
              key: b.name,
              cells: [
                <span key="n">{b.name}<span className="block text-xs text-muted">{b.how}</span></span>,
                b.runs, b.balls, b.fours, b.sixes, b.strike_rate,
              ],
            }))} />
          <p className="text-sm text-muted">
            Extras {inn.extras.total} (wd {inn.extras.wide}, nb {inn.extras.noball}, b {inn.extras.bye}, lb {inn.extras.legbye})
          </p>
          <Table head={['Bowler', 'O', 'R', 'W', 'Econ']}
            rows={inn.bowling.map((b) => ({ key: b.name, cells: [b.name, b.overs, b.runs, b.wickets, b.economy] }))} />
          {inn.fall_of_wickets.length > 0 && (
            <p className="text-sm text-muted">
              Fall of wickets: {inn.fall_of_wickets.map((w) => `${w.runs}/${w.wicket} ${w.batter} (${w.over})`).join(', ')}
            </p>
          )}
        </section>
      ))}
      <Charts innings={board.innings} />
      <Summaries matchId={matchId} version={versions.summary} />
    </div>
  )
}
