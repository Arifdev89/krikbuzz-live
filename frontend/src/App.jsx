import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Layout from './components/Layout'
import { useAuth } from './lib/auth'
import Admin from './pages/Admin'
import { ForgotPassword, Login, ResetPassword, Signup } from './pages/AuthPages'
import Landing from './pages/Landing'
import Match from './pages/Match'

function AdminOnly({ children }) {
  const { user } = useAuth()
  const location = useLocation()
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />
  // The server enforces this too; hiding the page is only for convenience.
  return user.role === 'admin' ? children : <Navigate to="/" replace />
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Landing />} />
        <Route path="/match/:matchId" element={<Match />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/admin" element={<AdminOnly><Admin /></AdminOnly>} />
        <Route path="*" element={<p className="py-20 text-center">Page not found.</p>} />
      </Route>
    </Routes>
  )
}
