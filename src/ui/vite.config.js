import { sveltekit } from '@sveltejs/kit/vite';
import adapter from '@sveltejs/adapter-static';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => ({
  plugins: [tailwindcss(), sveltekit({ adapter: adapter({ fallback: '200.html' }) })],
  // Development only: the search service sends no CORS headers, so the dev server
  // forwards /api/v1/search to it (search repo, service/README.md). SEARCH_TARGET
  // changes where the service runs; the default is its own default address.
  server: {
    proxy: {
      '/api/v1/search': { target: loadEnv(mode, '.', 'SEARCH_').SEARCH_TARGET || 'http://localhost:8090', changeOrigin: true }
    }
  }
}));
