import { createContext, useContext, useEffect, useState } from 'react'
import { api, store } from './api'

const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => store.get('krik-session')?.user || null)

  useEffect(() => {
    const signedOut = () => setUser(null)
    window.addEventListener('krik-signed-out', signedOut)
    return () => window.removeEventListener('krik-signed-out', signedOut)
  }, [])

  const enter = async (path, body) => {
    const { data } = await api.post(path, body)
    store.set('krik-session', data)
    setUser(data.user)
    return data.user
  }

  const logout = async () => {
    const session = store.get('krik-session')
    try { await api.post('/auth/logout', { refresh: session?.refresh }) } catch { /* signing out anyway */ }
    store.set('krik-session', null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{
      user,
      login: (body) => enter('/auth/login', body),
      signup: (body) => enter('/auth/signup', body),
      logout,
    }}>
      {children}
    </AuthContext.Provider>
  )
}
