import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      // New versions activate automatically, so the demo never shows stale code.
      registerType: 'autoUpdate',
      // favicon + icons are already precached by globPatterns below, so they are not
      // added again here (that made duplicate precache entries).
      includeManifestIcons: false,
      manifest: {
        name: 'Document Summarizer',
        short_name: 'DocSummarizer',
        description: 'Upload a document, get an AI summary, and ask questions about it.',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        orientation: 'any',
        background_color: '#f6eccd',
        theme_color: '#1f6b2a',
        icons: [
          { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // Cache the app shell so it opens offline. Saved documents come from
        // Firestore's own offline cache (see src/firebase.js).
        globPatterns: ['**/*.{js,css,html,svg,png,ico}'], // the manifest is added by the plugin itself
        navigateFallback: '/index.html',
        // Firebase's sign-in helper pages must never be served from cache.
        navigateFallbackDenylist: [/^\/__\//],
        maximumFileSizeToCacheInBytes: 5 * 1024 * 1024,
      },
      devOptions: { enabled: false },
    }),
  ],
  build: {
    rollupOptions: {
      output: {
        // Split big libraries into their own files so they cache separately
        // from our app code (a redeploy doesn't re-download Firebase).
        manualChunks: {
          react: ['react', 'react-dom'],
          firebase: ['firebase/app', 'firebase/auth', 'firebase/firestore'],
        },
      },
    },
    // The Firebase SDK alone is ~600 kB minified; that's expected.
    chunkSizeWarningLimit: 700,
  },
});
