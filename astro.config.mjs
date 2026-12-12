import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://serhatbirben-oss.github.io',
  base: '/Six-Realms',
  vite: {
    server: { allowedHosts: ['.e2b.app', 'localhost'] },
  },
});
