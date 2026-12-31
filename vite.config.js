import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// ./start.sh serves the built page. This dev server is only for working on the interface.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': 'http://127.0.0.1:3000' } },
});
