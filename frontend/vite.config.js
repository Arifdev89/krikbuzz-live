import { readFileSync } from 'node:fs'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Emits sw.js with the hashed build files so the app shell works offline.
const serviceWorker = () => ({
  name: 'krik-service-worker',
  generateBundle(_, bundle) {
    const files = ['/', '/icon.svg', '/manifest.webmanifest', ...Object.keys(bundle).map((f) => `/${f}`)]
      .filter((f) => f !== '/index.html')
    const version = Object.keys(bundle).sort().join('|').split('').reduce((h, c) => (h * 31 + c.charCodeAt(0)) | 0, 0)
    const source = readFileSync('src/sw-template.js', 'utf8')
      .replace('__CACHE__', JSON.stringify(`krik-${version >>> 0}`))
      .replace('__FILES__', JSON.stringify(files))
    this.emitFile({ type: 'asset', fileName: 'sw.js', source })
  },
})

export default defineConfig({
  plugins: [react(), tailwindcss(), serviceWorker()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/ws': { target: 'ws://127.0.0.1:8000', ws: true },
    },
  },
  preview: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/ws': { target: 'ws://127.0.0.1:8000', ws: true },
    },
  },
})
