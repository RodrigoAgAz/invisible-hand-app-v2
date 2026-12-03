import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development, Vite passes /api requests to Flask. Flask listens on port 5000 unless
// you start it with another PORT; then start Vite with the same FLASK_PORT.
// 127.0.0.1 rather than localhost: Node may try IPv6 first, and Flask only listens on IPv4.
const flaskPort = process.env.FLASK_PORT ?? '5000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': `http://127.0.0.1:${flaskPort}`,
    },
  },
})
