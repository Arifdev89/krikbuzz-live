import { Bell, BellOff, WifiOff } from 'lucide-react'
import { lazy, Suspense, useCallback, useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import Scoreboard from '../components/Scoreboard'
import { useAuth } from '../lib/auth'
import { useMatchFeed } from '../lib/useMatchFeed'
import AskTab from '../tabs/AskTab'
import ChatTab from '../tabs/ChatTab'
import { CommentaryTab, LiveTab } from '../tabs/LiveTabs'
import { LeaderboardTab, PredictionsTab } from '../tabs/PredictionTabs'

const ScorecardTab = lazy(() => import('../tabs/ScorecardTab')) // pulls in Recharts

const TABS = ['Live', 'Scorecard', 'Commentary', 'Predictions', 'Leaderboard', 'Fan Chat', 'Ask the Match']
const slug = (name) => name.toLowerCase().replaceAll(' ', '-')

export default function Match() {
  const { matchId } = useParams()
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const [toast, setToast] = useState('')
  const [permission, setPermission] = useState(() => (window.Notification ? Notification.permission : 'unsupported'))
  const active = TABS.find((t) => slug(t) === params.get('tab')) || 'Live'

  const onWicket = useCallback(async (ball) => {
    const body = `${ball.dismissed} is out ${ball.wicket_type} (bowler ${ball.bowler})`
    setToast(body)
    setTimeout(() => setToast(''), 6000)
    if (window.Notification?.permission !== 'granted') return
    const registration = await navigator.serviceWorker?.getRegistration()
    const options = { body, icon: '/icon.svg', tag: `wicket-${ball.seq}` }
    if (registration) registration.showNotification('Wicket!', options)
    else try { new Notification('Wicket!', options) } catch { /* some mobile browsers need the worker */ }
  }, [])

  const feed = useMatchFeed(matchId, user, onWicket)
  const { board, status, stale, savedAt } = feed

  if (!board) {
    return <p className="py-20 text-center text-muted">{status === 'offline' ? 'Cannot reach the match server. Retrying…' : 'Loading match…'}</p>
  }

  const views = {
    Live: <LiveTab {...feed} />,
    Scorecard: <Suspense fallback={<p className="text-muted">Loading scorecard…</p>}><ScorecardTab {...feed} matchId={matchId} /></Suspense>,
    Commentary: <CommentaryTab {...feed} />,
    Predictions: <PredictionsTab {...feed} matchId={matchId} />,
    Leaderboard: <LeaderboardTab {...feed} matchId={matchId} />,
    'Fan Chat': <ChatTab {...feed} matchId={matchId} />,
    'Ask the Match': <AskTab matchId={matchId} />,
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-2 text-sm font-semibold ${status === 'live' && !stale ? 'text-volt' : 'text-amber-300'}`}>
          <span className={`h-2 w-2 rounded-full ${status === 'live' && !stale ? 'animate-pulse bg-volt' : 'bg-amber-300'}`} />
          {status === 'live' ? (stale ? 'Connected, waiting for play' : 'LIVE') : 'Reconnecting…'}
        </span>
        {permission !== 'unsupported' && (
          <button className="btn-ghost !px-3 !py-1.5 text-sm" disabled={permission !== 'default'}
            onClick={async () => setPermission(await Notification.requestPermission())}>
            {permission === 'denied' ? <BellOff size={15} /> : <Bell size={15} />}
            {{ granted: 'Wicket alerts on', denied: 'Alerts blocked', default: 'Enable wicket alerts' }[permission]}
          </button>
        )}
      </div>
      {stale && status !== 'live' && (
        <p role="status" className="flex items-center gap-2 rounded-xl border border-amber-400/50 bg-amber-400/10 p-3 text-sm text-amber-200">
          <WifiOff size={16} /> Stale data: last updated {savedAt ? new Date(savedAt).toLocaleTimeString() : 'earlier'}. It will catch up when you reconnect.
        </p>
      )}
      <Scoreboard board={board} />
      <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-line">
        {TABS.map((tab) => (
          <button key={tab} role="tab" aria-selected={active === tab}
            onClick={() => setParams({ tab: slug(tab) }, { replace: true })}
            className={`whitespace-nowrap border-b-2 px-3 py-2 text-sm font-medium ${active === tab ? 'border-volt text-volt' : 'border-transparent text-muted'}`}>
            {tab}
          </button>
        ))}
      </div>
      <div role="tabpanel">{views[active]}</div>
      {toast && (
        <div role="alert" className="fixed inset-x-4 bottom-4 z-30 mx-auto max-w-sm rounded-xl bg-rose-600 p-4 font-semibold shadow-xl">
          Wicket! {toast}
        </div>
      )}
    </div>
  )
}
