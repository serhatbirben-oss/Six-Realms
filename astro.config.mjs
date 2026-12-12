import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
  site: 'https://serhatbirben-oss.github.io',
  base: '/Six-Realms',
  integrations: [starlight({
    title: { en: 'Six Realms Rulebook', tr: 'Six Realms Kural Kitabı' },
    description: 'The official Six Realms tabletop role-playing game rulebook.',
    sidebar: [
      { label: 'Rulebook', translations: { tr: 'Kural Kitabı' }, items: [{ autogenerate: { directory: '' } }] },
    ],
    social: [],
    customCss: ['./src/styles/custom.css'],
    head: [{ tag: 'script', attrs: { src: '/Six-Realms/language-preference.js' } }],
  })],
  i18n: {
    defaultLocale: 'en',
    locales: ['en', 'tr'],
    routing: { prefixDefaultLocale: true },
  },
  vite: {
    server: { allowedHosts: ['.e2b.app', 'localhost'] },
  },
});
