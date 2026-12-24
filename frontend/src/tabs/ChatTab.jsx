import { Send } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import SignInPrompt from '../components/SignInPrompt'
import { api, errorText } from '../lib/api'
import { useAuth } from '../lib/auth'

export default function ChatTab({ matchId, chat, addChat, status, versions }) {
  const { user } = useAuth()
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const box = useRef(null)
  const pinned = useRef(true) // only auto-scroll if the reader is already at the bottom

  useEffect(() => {
    if (user) api.get(`/matches/${matchId}/chat`).then((r) => addChat(r.data.messages)).catch((e) => setError(errorText(e)))
  }, [user, matchId, addChat, versions.connection])

  useEffect(() => {
    if (pinned.current && box.current) box.current.scrollTop = box.current.scrollHeight
  }, [chat])

  if (!user) return <SignInPrompt action="join the fan chat" />

  const send = async (event) => {
    event.preventDefault()
    if (!text.trim() || busy) return
    setBusy(true)
    setError('')
    try {
      const { data } = await api.post(`/matches/${matchId}/chat`, { text })
      pinned.current = true
      addChat([data])
      setText((current) => (current === text ? '' : current)) // keep anything typed meanwhile
    } catch (failure) {
      setError(errorText(failure))
    }
    setBusy(false)
  }

  return (
    <section className="card">
      <p className={`text-xs ${status === 'live' ? 'text-volt' : 'text-amber-300'}`}>
        {status === 'live' ? '● Connected' : '○ Reconnecting…'}
      </p>
      <div ref={box} className="my-3 h-80 space-y-3 overflow-y-auto pr-1"
        onScroll={(e) => {
          const el = e.currentTarget
          pinned.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40
        }}>
        {chat.length === 0 && <p className="text-muted">No messages yet. Say hello.</p>}
        {chat.map((m) => (
          <div key={m.id}>
            <p className="text-xs text-muted">
              <span className={m.user_id === user.id ? 'text-volt' : 'text-sky-300'}>{m.username}</span>{' '}
              {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </p>
            <p className="break-words text-sm">{m.text}</p>
          </div>
        ))}
      </div>
      {error && <p role="alert" className="mb-2 text-sm text-rose-400">{error}</p>}
      <form onSubmit={send} className="flex gap-2">
        <input className="input" value={text} maxLength={300} placeholder="Say something about the match"
          aria-label="Chat message" onChange={(e) => setText(e.target.value)} />
        <button className="btn" disabled={busy || !text.trim()} aria-label="Send"><Send size={18} /></button>
      </form>
    </section>
  )
}
