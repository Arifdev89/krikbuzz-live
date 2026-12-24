import axios from 'axios'

export const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
export const WS_URL = import.meta.env.VITE_WS_URL
  || `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`

// Storage can throw (private mode, quota), so every access is guarded.
export const store = {
  get(key) {
    try { return JSON.parse(localStorage.getItem(key)) } catch { return null }
  },
  set(key, value) {
    try {
      if (value === null) localStorage.removeItem(key)
      else localStorage.setItem(key, JSON.stringify(value))
    } catch { /* ignore */ }
  },
}

export const api = axios.create({ baseURL: `${API_URL}/api`, timeout: 15000 })

api.interceptors.request.use((config) => {
  const session = store.get('krik-session')
  // Public endpoints skip auth so an expired token never breaks them.
  if (session?.token && !config.url.startsWith('/auth/login')) {
    config.headers.Authorization = `Bearer ${session.token}`
  }
  return config
})

let refreshing = null

api.interceptors.response.use(undefined, async (error) => {
  const { config, response } = error
  const session = store.get('krik-session')
  if (response?.status !== 401 || !session?.refresh || config.retried || config.url.startsWith('/auth/')) {
    throw error
  }
  config.retried = true
  refreshing ??= axios.post(`${API_URL}/api/auth/refresh`, { refresh: session.refresh })
    .then(({ data }) => {
      store.set('krik-session', { ...session, token: data.access, refresh: data.refresh || session.refresh })
    })
    .catch((failure) => {
      if (failure.response) {
        store.set('krik-session', null)
        window.dispatchEvent(new Event('krik-signed-out'))
      }
      throw error
    })
    .finally(() => { refreshing = null })
  await refreshing
  return api(config)
})

export function errorText(error) {
  if (!error.response) return 'Cannot reach the server. Check your connection.'
  const data = error.response.data
  if (data?.detail) return data.detail
  if (data && typeof data === 'object') return Object.values(data).flat().join(' ')
  return 'Something went wrong.'
}
