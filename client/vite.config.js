import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// U Docker-u je http://engine:5000, a van njega Engine na istom računaru.
const engineUrl = process.env.ENGINE_URL || 'http://localhost:5000'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    watch: { usePolling: true },
    proxy: {
      '/api': { target: engineUrl },
      '/socket.io': { target: engineUrl, ws: true },
    },
  },
})
