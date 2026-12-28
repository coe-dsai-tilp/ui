import { sveltekit } from '@sveltejs/kit/vite';
import adapter from '@sveltejs/adapter-static';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

// The forum is its own app (docs/forum/ui.md, Place and shape), on its own port.
export default defineConfig({
  plugins: [tailwindcss(), sveltekit({ adapter: adapter({ fallback: '200.html' }) })],
  server: { port: 5174, strictPort: true },
  preview: { port: 4174 }
});
