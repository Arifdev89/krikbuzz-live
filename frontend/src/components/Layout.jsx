import { LogOut, Radio, Shield } from 'lucide-react'
import { Link, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-20 border-b border-line bg-night/95">
        <nav className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
          <Link to="/" className="mr-auto flex items-center gap-2 text-lg font-extrabold tracking-tight">
            <img src="/icon.svg" alt="" className="h-7 w-7" />
            Krikbuzz <span className="text-volt">Live</span>
          </Link>
          <Link to="/match/demo" className="flex items-center gap-1 text-sm hover:text-volt">
            <Radio size={16} /> <span className="hidden sm:inline">Match centre</span>
          </Link>
          {user?.role === 'admin' && (
            <Link to="/admin" className="flex items-center gap-1 text-sm hover:text-volt">
              <Shield size={16} /> Admin
            </Link>
          )}
          {user ? (
            <>
              <span className="hidden max-w-32 truncate text-sm text-muted sm:inline">{user.name}</span>
              <button className="btn-ghost !px-3 !py-1.5 text-sm" onClick={async () => { await logout(); navigate('/') }}>
                <LogOut size={15} /> Log out
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn-ghost !px-3 !py-1.5 text-sm">Log in</Link>
              <Link to="/signup" className="btn !px-3 !py-1.5 text-sm">Sign up</Link>
            </>
          )}
        </nav>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        <Outlet />
      </main>
      <footer className="border-t border-line py-6 text-center text-sm text-muted">
        Krikbuzz Live · A simulated match between fictional teams · Built for the India AI Open
      </footer>
    </div>
  )
}
