import { Link, useLocation } from 'react-router-dom'

export default function SignInPrompt({ action }) {
  const { pathname, search } = useLocation()
  return (
    <div className="card text-center">
      <p className="mb-3 text-muted">Log in to {action}.</p>
      <Link to="/login" state={{ from: pathname + search }} className="btn">Log in</Link>
    </div>
  )
}
