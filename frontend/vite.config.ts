import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { VitePWA } from 'vite-plugin-pwa';

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      strategies: 'generateSW',
      manifest: {
        name: 'SANKALPA',
        short_name: 'SANKALPA',
        description: 'Personal Discipline & Performance Intelligence Platform',
        theme_color: '#0b0d10',
        background_color: '#0b0d10',
        display: 'standalone',
        start_url: '/',
        scope: '/',
        icons: [
          {
            src: '/pwa-192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: '/pwa-512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any maskable',
          },
          {
            src: '/favicon.svg',
            sizes: 'any',
            type: 'image/svg+xml',
            purpose: 'any',
          },
        ],
      },
      workbox: {
        cleanupOutdatedCaches: true,
        clientsClaim: true,
        skipWaiting: true,
        globPatterns: ['**/*.{js,css,html,svg,png,woff2,woff}'],
        navigateFallback: 'index.html',
        navigateFallbackDenylist: [/^\/api\//],
        runtimeCaching: [
          {
            // Strictly exclude auth, setup, backups, export, account, vault, health,
            // private tracker queries, and individual /trackers/:id* responses from caching.
            urlPattern: ({ url, request }) => {
              if (request.method !== 'GET') return false;
              const p = url.pathname;
              if (!p.startsWith('/api/')) return false;
              if (
                p.startsWith('/api/v1/auth/') ||
                p.startsWith('/api/v1/setup/') ||
                p.startsWith('/api/v1/export') ||
                p.startsWith('/api/v1/backups') ||
                p.startsWith('/api/v1/vault') ||
                p.startsWith('/api/v1/account') ||
                p === '/api/v1/health' ||
                p.startsWith('/api/v1/trackers/')
              ) {
                return true;
              }
              const qs = url.searchParams;
              if (qs.get('include_private') === 'true' || qs.get('visibility') === 'private') {
                return true;
              }
              return false;
            },
            handler: 'NetworkOnly',
          },
          {
            // Allowlist ONLY non-private read-only GET endpoints for offline viewing.
            urlPattern: ({ url, request }) => {
              if (request.method !== 'GET') return false;
              const qs = url.searchParams;
              if (qs.get('include_private') === 'true' || qs.get('visibility') === 'private') {
                return false;
              }
              const p = url.pathname;
              if (
                p === '/api/v1/dashboard/today' ||
                p === '/api/v1/workspaces' ||
                p === '/api/v1/trackers' ||
                p === '/api/v1/calendar/month' ||
                p === '/api/v1/calendar/heatmap' ||
                p === '/api/v1/calendar/week' ||
                p === '/api/v1/scoring/range' ||
                p === '/api/v1/scoring/formulas' ||
                p === '/api/v1/gamification/profile' ||
                p === '/api/v1/gamification/achievements' ||
                p === '/api/v1/settings'
              ) {
                return true;
              }
              if (/^\/api\/v1\/calendar\/day\/\d{4}-\d{2}-\d{2}\/summaries$/.test(p)) {
                return true;
              }
              if (/^\/api\/v1\/scoring\/daily\/\d{4}-\d{2}-\d{2}$/.test(p)) {
                return true;
              }
              if (
                /^\/api\/v1\/analytics\/(?:overview|trends|breakdown|compare|correlations)$/.test(p)
              ) {
                return true;
              }
              return false;
            },
            handler: 'NetworkFirst',
            options: {
              cacheName: 'sankalpa-readonly-api-v1',
              networkTimeoutSeconds: 3,
              cacheableResponse: {
                statuses: [200],
              },
              expiration: {
                maxEntries: 200,
                maxAgeSeconds: 604800,
              },
            },
          },
        ],
      },
    }),
  ],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: false,
      },
    },
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    strictPort: true,
  },
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: 'react-vendor',
              test: /[\\/]node_modules[\\/](?:react|react-dom|react-router|scheduler)[\\/]/,
            },
          ],
        },
      },
    },
  },
});
