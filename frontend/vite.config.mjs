// vite.config.mjs ou vite.config.js si "type": "module"
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
});
