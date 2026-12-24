import { Bot, MessageCircle, Target, Trophy, WifiOff, Zap } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Scoreboard from '../components/Scoreboard'
import { api } from '../lib/api'

const FEATURES = [
  [Zap, 'Ball-by-ball, live', 'Scores arrive over WebSocket. Reconnect and missed balls replay in order.'],
  [Target, 'Predict the over', 'Call the next over and earn 10 points, or 3 for a near miss.'],
  [Trophy, 'Fan leaderboard', 'Ranks update as each over finishes.'],
  [MessageCircle, 'Moderated fan chat', 'Talk cricket while abuse and spam are filtered out.'],
  [Bot, 'Ask the Match', 'Answers come from the stored ball data, by voice or text.'],
  [WifiOff, 'Works through drops', 'Your last scorecard stays on screen, clearly marked as stale.'],
]

export default function Landing() {
  const [board, setBoard] = useState(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const load = () => api.get('/matches/demo/scoreboard')
      .then(({ data }) => { setBoard(data); setFailed(false) })
      .catch(() => setFailed(true))
    load()
    const timer = setInterval(load, 5000)
    return () => clearInterval(timer)
  }, [])

  const live = board?.innings[board.innings.length - 1]
  const stats = live && [
    ['Fours', live.batting.reduce((n, b) => n + b.fours, 0)],
    ['Sixes', live.batting.reduce((n, b) => n + b.sixes, 0)],
    ['Extras', live.extras.total],
    ['Wickets', live.wickets],
  ]

  return (
    <div className="space-y-10">
      <section className="grid items-center gap-8 lg:grid-cols-2">
        <div>
          <p className="mb-3 inline-flex items-center gap-2 rounded-full border border-line px-3 py-1 text-sm">
            <span className="h-2 w-2 animate-pulse rounded-full bg-volt" /> Demo match live now
          </p>
          <h1 className="text-4xl font-extrabold leading-tight sm:text-5xl">
            Every ball, <span className="text-volt">the moment it happens.</span>
          </h1>
          <p className="mt-4 max-w-lg text-muted">Follow the score, predict the next over, argue in the chat and ask the match anything it has recorded.</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/match/demo" className="btn">Open match centre</Link>
            <Link to="/signup" className="btn-ghost">Join the fans</Link>
          </div>
        </div>
        <div className="space-y-3">
          <h2 className="text-sm font-semibold uppercase text-muted">Featured live match</h2>
          {board ? <Scoreboard board={board} /> : (
            <div className="card text-muted">{failed ? 'The live score is unavailable right now. Retrying…' : 'Loading the live score…'}</div>
          )}
          {stats && (
            <div className="grid grid-cols-4 gap-2">
              {stats.map(([label, value]) => (
                <div key={label} className="card !p-3 text-center">
                  <p className="text-2xl font-bold">{value}</p>
                  <p className="text-xs text-muted">{label}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(([Icon, title, text]) => (
          <article key={title} className="card">
            <Icon className="text-volt" />
            <h3 className="mt-2 font-semibold">{title}</h3>
            <p className="text-sm text-muted">{text}</p>
          </article>
        ))}
      </section>
    </div>
  )
}
