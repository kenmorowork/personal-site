// @ts-check
import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';

// Canonical domain (moved from kenmorozumi.com, 2026-12).
// It is only used for canonical URLs
// and the sitemap.
export default defineConfig({
  site: 'https://jcoreresearch.com',
  output: 'static',
  vite: {
    plugins: [tailwindcss()],
  },
});
