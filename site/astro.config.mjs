import { defineConfig } from 'astro/config';

const site = process.env.SITE_URL || 'https://example.github.io';
const base = process.env.SITE_BASE || '/';

export default defineConfig({
  site,
  base,
  markdown: {
    shikiConfig: {
      theme: 'github-light',
      wrap: false,
    },
  },
});
