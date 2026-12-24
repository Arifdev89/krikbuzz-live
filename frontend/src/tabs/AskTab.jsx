import { Mic, Send } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import SignInPrompt from '../components/SignInPrompt'
import { api, errorText } from '../lib/api'
import { useAuth } from '../lib/auth'

const EXAMPLES = ['Who is the top scorer?', 'What is the current run rate?', 'What happened in the previous over?', 'How many runs are required to win?']
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition

export default function AskTab({ matchId }) {
  const { user } = useAuth()
  const [question, setQuestion] = useState('')
  const [history, setHistory] = useState([])
  const [busy, setBusy] = useState(false)
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const recognition = useRef(null)

  useEffect(() => () => recognition.current?.abort(), [])

  if (!user) return <SignInPrompt action="ask the match" />

  const ask = async (value) => {
    const q = value.trim()
    if (q.length < 2 || busy) return
    setBusy(true)
    setError('')
    try {
      const { data } = await api.post(`/matches/${matchId}/ask`, { question: q })
      setHistory((old) => [{ id: Date.now(), q, ...data }, ...old])
      setQuestion('')
    } catch (failure) {
      setError(errorText(failure))
    }
    setBusy(false)
  }

  const listen = () => {
    const session = new Recognition()
    recognition.current = session
    session.lang = 'en-IN'
    session.onresult = (event) => {
      const heard = event.results[0][0].transcript
      setQuestion(heard)
      ask(heard)
    }
    session.onerror = () => setError('Could not hear that. Check microphone permission or type your question.')
    session.onend = () => setListening(false)
    setError('')
    setListening(true)
    session.start()
  }

  return (
    <section className="card space-y-3">
      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((e) => <button key={e} className="btn-ghost !py-1 text-sm" onClick={() => ask(e)}>{e}</button>)}
      </div>
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(question) }}>
        <input className="input" value={question} maxLength={300} aria-label="Question"
          placeholder="Ask about this match" onChange={(e) => setQuestion(e.target.value)} />
        {Recognition && (
          <button type="button" className={listening ? 'btn animate-pulse' : 'btn-ghost'} onClick={listen}
            disabled={listening || busy} aria-label="Ask by voice"><Mic size={18} /></button>
        )}
        <button className="btn" disabled={busy} aria-label="Ask"><Send size={18} /></button>
      </form>
      {!Recognition && <p className="text-xs text-muted">Voice input is not supported in this browser. Type your question instead.</p>}
      {busy && <p className="text-sm text-muted">Checking the match data…</p>}
      {error && <p role="alert" className="text-sm text-rose-400">{error}</p>}
      {history.map((item) => (
        <article key={item.id} className="rounded-xl border border-line p-3">
          <p className="text-sm text-muted">{item.q}</p>
          <p className="mt-1">{item.answer}</p>
        </article>
      ))}
    </section>
  )
}
