import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'SUPABASE_')
  return {
    plugins: [react()],
    resolve: { alias: [{ find: /^react-native$/, replacement: 'react-native-web' }] },
    define: {
      'import.meta.env.SUPABASE_ENDPOINT': JSON.stringify(env.SUPABASE_ENDPOINT || ''),
      'import.meta.env.SUPABASE_PUBLIC_KEY': JSON.stringify(env.SUPABASE_PUBLIC_KEY || ''),
    },
  }
})
