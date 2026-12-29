import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
export default defineConfig({ base: './', server: { proxy: { '/bridge': { target: 'http://127.0.0.1:58925', changeOrigin: true, rewrite: (p: string) => p.replace(/^\/bridge/, '') } } }, preview: { proxy: { '/bridge': { target: 'http://127.0.0.1:58925', changeOrigin: true, rewrite: (p: string) => p.replace(/^\/bridge/, '') } } }, plugins: [react()], build: { chunkSizeWarningLimit: 3000 } })
