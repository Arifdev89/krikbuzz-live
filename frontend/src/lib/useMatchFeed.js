import { useCallback, useEffect, useRef, useState } from 'react'
import { api, store, WS_URL } from './api'

const STALE_AFTER_MS = 10000
const KEEP_BALLS = 300

/**
 * Live match state. REST gives the snapshot, the socket gives each new ball,
 * and `lastSeq` is sent on reconnect so nothing is missed or repeated.
 */
export function useMatchFeed(matchId, user, onWicket) {
  const cacheKey = `krik-cache-${matchId}`
  const [cached] = useState(() => store.get(cacheKey))
  const [board, setBoard] = useState(cached?.board || null)
  const [balls, setBalls] = useState(cached?.balls || [])
  const [chat, setChat] = useState([])
  const [status, setStatus] = useState('connecting')
  const [stale, setStale] = useState(Boolean(cached))
  const [savedAt, setSavedAt] = useState(cached?.savedAt || null)
  const [versions, setVersions] = useState({ leaderboard: 0, summary: 0, connection: 0 })
  const lastSeq = useRef(null)
  const lastData = useRef(0)
  const wicketRef = useRef(onWicket)
  wicketRef.current = onWicket

  const addChat = useCallback((messages) => {
    setChat((old) => {
      const byId = new Map([...old, ...messages].map((m) => [m.id, m]))
      return [...byId.values()].sort((a, b) => a.id - b.id).slice(-200)
    })
  }, [])

  useEffect(() => {
    let socket
    let closed = false
    let retry = 0
    let retryTimer
    let boardTimer = null

    const refreshBoard = async () => {
      boardTimer = null
      try {
        const { data } = await api.get(`/matches/${matchId}/scoreboard`)
        if (closed) return null
        setBoard(data)
        return data
      } catch {
        return null
      }
    }
    const scheduleBoard = () => { boardTimer ??= setTimeout(refreshBoard, 300) }
    const bump = (key) => setVersions((v) => ({ ...v, [key]: v[key] + 1 }))

    const handle = (message) => {
      lastData.current = Date.now()
      if (message.type === 'ball') {
        if (message.seq <= lastSeq.current) return
        lastSeq.current = message.seq
        setStale(false)
        setBalls((old) => [...old, message.ball].slice(-KEEP_BALLS))
        scheduleBoard()
        // Replayed balls are old news: only alert for fresh wickets.
        if (message.ball.is_wicket && Date.now() - Date.parse(message.ball.created_at) < 15000) {
          wicketRef.current?.(message.ball)
        }
      } else if (message.type === 'commentary') {
        setBalls((old) => old.map((b) => (b.seq === message.seq ? { ...b, commentary: message.commentary, commentary_source: 'ai' } : b)))
      } else if (message.type === 'chat') {
        addChat([message.message])
      } else if (message.type === 'leaderboard' || message.type === 'summary') {
        bump(message.type)
      }
    }

    const connect = async () => {
      if (closed) return
      setStatus('connecting')
      if (lastSeq.current === null) {
        const data = await refreshBoard()
        if (closed) return
        if (!data) return reconnect()
        try {
          const res = await api.get(`/matches/${matchId}/balls?since=${data.cycle_start_seq}`)
          if (closed) return
          const history = res.data.balls
          setBalls(history.slice(-KEEP_BALLS))
          lastSeq.current = history.length ? history[history.length - 1].seq : data.seq
        } catch {
          return reconnect()
        }
      }
      const token = store.get('krik-session')?.token
      const url = `${WS_URL}?matchId=${encodeURIComponent(matchId)}&since=${lastSeq.current}`
      socket = token && user ? new WebSocket(url, ['bearer', token]) : new WebSocket(url)
      socket.onopen = () => {
        retry = 0
        setStatus('live')
        lastData.current = Date.now()
        scheduleBoard()
        bump('connection')
      }
      socket.onmessage = (event) => handle(JSON.parse(event.data))
      socket.onclose = async (event) => {
        if (closed) return
        if (event.code === 4401) {
          // Expired access token: any authenticated request refreshes it.
          try { await api.get('/auth/me') } catch { /* signed out */ }
        }
        reconnect()
      }
    }

    const reconnect = () => {
      if (closed) return
      setStatus('offline')
      setStale(true)
      clearTimeout(retryTimer)
      retryTimer = setTimeout(connect, Math.min(1000 * 2 ** retry++, 10000))
    }

    const heartbeat = setInterval(() => {
      if (socket?.readyState === WebSocket.OPEN) socket.send('{"type":"ping"}')
    }, 25000)
    const watchdog = setInterval(() => {
      if (lastData.current && Date.now() - lastData.current > STALE_AFTER_MS) setStale(true)
    }, 2000)
    const offline = () => { setStale(true); socket?.close() }
    window.addEventListener('offline', offline)

    connect()
    return () => {
      closed = true
      clearTimeout(retryTimer)
      clearTimeout(boardTimer)
      clearInterval(heartbeat)
      clearInterval(watchdog)
      window.removeEventListener('offline', offline)
      socket?.close()
      lastSeq.current = null
    }
  }, [matchId, user, addChat])

  useEffect(() => {
    if (!board || stale) return
    const now = Date.now()
    setSavedAt(now)
    store.set(cacheKey, { board, balls: balls.slice(-60), savedAt: now })
  }, [board, balls, stale, cacheKey])

  return { board, balls, chat, addChat, status, stale, savedAt, versions }
}
