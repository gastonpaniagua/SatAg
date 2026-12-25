import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

export default defineConfig(({ mode }) => {
  const { API_URL = 'http://localhost:8081' } = loadEnv(mode, '.', 'API_')
  return {
    plugins: [react()],
    server: {
      // El 5173 suele estar ocupado por otros proyectos en desarrollo.
      port: 5174,
      strictPort: true,
      // La API se ve en el mismo origen que la página: las cookies de sesión funcionan sin configurar CORS.
      proxy: { '/api': API_URL },
    },
    test: { environment: 'jsdom', restoreMocks: true, unstubGlobals: true },
  }
})
