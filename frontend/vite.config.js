import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['robots.txt', 'assets/images/*.svg', 'assets/images/*.jpg', 'icons/*.png'],
      manifest: {
        name: 'Dulce Vicio - Pastelería Artesanal',
        short_name: 'Dulce Vicio',
        description: 'Pastelería artesanal Dulce Vicio. Compra online en cuotas sin interés bajo Ley 24.240 y Ley 25.326.',
        lang: 'es',
        theme_color: '#ff3377',
        background_color: '#fdfbf7',
        display: 'standalone',
        start_url: '/',
        icons: [
          {
            src: '/icons/icon-192.png',
            sizes: '192x192',
            type: 'image/png',
          },
          {
            src: '/icons/icon-512.png',
            sizes: '512x512',
            type: 'image/png',
          },
        ],
      },
      workbox: {
        runtimeCaching: [
          // Nunca cachear mutaciones (POST, PUT, DELETE, PATCH)
          {
            urlPattern: ({ url }) => Boolean(url.pathname),
            method: 'POST',
            handler: 'NetworkOnly',
          },
          {
            urlPattern: ({ url }) => Boolean(url.pathname),
            method: 'PUT',
            handler: 'NetworkOnly',
          },
          {
            urlPattern: ({ url }) => Boolean(url.pathname),
            method: 'DELETE',
            handler: 'NetworkOnly',
          },
          {
            urlPattern: ({ url }) => Boolean(url.pathname),
            method: 'PATCH',
            handler: 'NetworkOnly',
          },
          // Nunca cachear rutas sensibles o transaccionales
          {
            urlPattern: ({ url }) =>
              url.pathname.startsWith('/auth/') ||
              url.pathname.startsWith('/pedidos') ||
              url.pathname.startsWith('/usuarios/me') ||
              url.pathname.startsWith('/arrepentimiento') ||
              url.pathname.startsWith('/api/arrepentimiento') ||
              url.pathname.startsWith('/revocacion'),
            method: 'GET',
            handler: 'NetworkOnly',
          },
          // Imágenes /demo/* y /static/* -> CacheFirst (30 días)
          {
            urlPattern: ({ url }) =>
              url.pathname.startsWith('/demo/') || url.pathname.startsWith('/static/'),
            method: 'GET',
            handler: 'CacheFirst',
            options: {
              cacheName: 'dulce-vicio-imagenes',
              expiration: {
                maxEntries: 100,
                maxAgeSeconds: 60 * 60 * 24 * 30,
              },
              cacheableResponse: {
                statuses: [0, 200],
              },
            },
          },
          // GET /productos -> NetworkFirst (timeout 4 segundos)
          {
            urlPattern: ({ url }) =>
              url.pathname === '/productos' || url.pathname.startsWith('/productos/'),
            method: 'GET',
            handler: 'NetworkFirst',
            options: {
              cacheName: 'dulce-vicio-productos',
              networkTimeoutSeconds: 4,
              expiration: {
                maxEntries: 50,
                maxAgeSeconds: 60 * 60 * 24,
              },
              cacheableResponse: {
                statuses: [0, 200],
              },
            },
          },
        ],
      },
    }),
  ],
  server: {
    port: 5173,
    host: true,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.js',
  },
});
