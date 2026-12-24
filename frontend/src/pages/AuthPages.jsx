import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { api, errorText } from '../lib/api'
import { useAuth } from '../lib/auth'

const RULES = {
  name: (v) => (v.trim().length >= 2 ? '' : 'Enter your name (2+ characters).'),
  email: (v) => (/^\S+@\S+\.\S+$/.test(v) ? '' : 'Enter a valid email address.'),
  password: (v) => (v.length >= 8 ? '' : 'Use at least 8 characters.'),
}

function PasswordInput({ value, onChange, autoComplete }) {
  const [show, setShow] = useState(false)
  return (
    <div className="relative">
      <input id="password" className="input pr-10" type={show ? 'text' : 'password'} value={value}
        autoComplete={autoComplete} onChange={(e) => onChange(e.target.value)} />
      <button type="button" className="absolute right-3 top-2.5 text-muted" onClick={() => setShow(!show)}
        aria-label={show ? 'Hide password' : 'Show password'}>
        {show ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>
    </div>
  )
}

function AuthForm({ title, fields, submitLabel, onSubmit, children, newPassword }) {
  const [values, setValues] = useState(Object.fromEntries(fields.map((f) => [f, ''])))
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState(null)
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    const found = {}
    fields.forEach((f) => {
      const problem = f === 'password' && !newPassword ? (values[f] ? '' : 'Enter your password.') : RULES[f](values[f])
      if (problem) found[f] = problem
    })
    setErrors(found)
    setMessage(null)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      const notice = await onSubmit(values)
      if (notice) setMessage({ ok: true, text: notice })
    } catch (error) {
      setMessage({ ok: false, text: errorText(error) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-sm">
      <form onSubmit={submit} noValidate className="card space-y-4">
        <h1 className="text-2xl font-bold">{title}</h1>
        {fields.map((field) => (
          <div key={field}>
            <label htmlFor={field} className="mb-1 block text-sm capitalize text-muted">{field}</label>
            {field === 'password' ? (
              <PasswordInput value={values.password} autoComplete={newPassword ? 'new-password' : 'current-password'}
                onChange={(v) => setValues({ ...values, password: v })} />
            ) : (
              <input id={field} className="input" type={field === 'email' ? 'email' : 'text'} autoComplete={field}
                value={values[field]} onChange={(e) => setValues({ ...values, [field]: e.target.value })} />
            )}
            {errors[field] && <p className="mt-1 text-sm text-rose-400">{errors[field]}</p>}
          </div>
        ))}
        {message && <p role="alert" className={`text-sm ${message.ok ? 'text-volt' : 'text-rose-400'}`}>{message.text}</p>}
        <button className="btn w-full" disabled={busy}>
          {busy && <Loader2 size={16} className="animate-spin" />} {submitLabel}
        </button>
        {children}
      </form>
    </div>
  )
}

export function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const from = useLocation().state?.from || '/match/demo'
  return (
    <AuthForm title="Welcome back" fields={['email', 'password']} submitLabel="Log in"
      onSubmit={async (v) => { await login(v); navigate(from, { replace: true }) }}>
      <p className="flex justify-between text-sm text-muted">
        <Link to="/forgot-password" className="hover:text-volt">Forgot password?</Link>
        <Link to="/signup" className="hover:text-volt">Create account</Link>
      </p>
    </AuthForm>
  )
}

export function Signup() {
  const { signup } = useAuth()
  const navigate = useNavigate()
  return (
    <AuthForm title="Create your fan account" fields={['name', 'email', 'password']} submitLabel="Sign up" newPassword
      onSubmit={async (v) => { await signup(v); navigate('/match/demo') }}>
      <p className="text-sm text-muted">Already a member? <Link to="/login" className="text-volt">Log in</Link></p>
    </AuthForm>
  )
}

export function ForgotPassword() {
  return (
    <AuthForm title="Reset your password" fields={['email']} submitLabel="Send reset link"
      onSubmit={async (v) => (await api.post('/auth/forgot-password', v)).data.detail}>
      <Link to="/login" className="text-sm text-muted hover:text-volt">Back to login</Link>
    </AuthForm>
  )
}

export function ResetPassword() {
  const [params] = useSearchParams()
  return (
    <AuthForm title="Choose a new password" fields={['password']} submitLabel="Update password" newPassword
      onSubmit={async (v) => (await api.post('/auth/reset-password', {
        ...v, uid: params.get('uid'), token: params.get('token'),
      })).data.detail}>
      <Link to="/login" className="text-sm text-muted hover:text-volt">Go to login</Link>
    </AuthForm>
  )
}
