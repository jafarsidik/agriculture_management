import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'
import type { Plugin } from 'vite'
import { defineConfig } from 'vitest/config'

/**
 * Salin `index.html` hasil build ke berkas `www/` tambahan. `buildConfig`
 * bawaan plugin frappe-ui hanya menyalin ke `www/geotag-das.html` (diturunkan
 * dari `frontendRoute`); halaman publik `/share/:token` butuh entry
 * `www/share.html` sendiri karena controller `share.py` tidak me-redirect guest.
 */
function copyIndexHtmlPlugin(targets: string[]): Plugin {
  let outDir = ''
  return {
    name: 'geotag-das:copy-index-html',
    apply: 'build',
    configResolved(config) {
      outDir = config.build.outDir
    },
    closeBundle() {
      const html = readFileSync(resolve(outDir, 'index.html'), 'utf-8')
      for (const target of targets) {
        mkdirSync(dirname(target), { recursive: true })
        writeFileSync(target, html)
      }
    },
  }
}

/**
 * Di dev, SPA hanya dilayani di bawah `base` `/geotag-das/`; halaman publik
 * `/share/:token` berada di luar base, jadi arahkan ke `index.html` agar
 * navigasi/reload langsung (mis. `http://localhost:5175/share/abc`) tetap
 * bekerja tanpa backend.
 */
function devShareFallback(): Plugin {
  return {
    name: 'geotag-das:dev-share-fallback',
    apply: 'serve',
    configureServer(server) {
      const index = `${server.config.base}index.html`
      server.middlewares.use((req, _res, next) => {
        if (req.url && /^\/share(\/|$|\?|#)/.test(req.url)) {
          req.url = index
        }
        next()
      })
    },
  }
}

const wwwDir = fileURLToPath(new URL('../agriculture_management/www', import.meta.url))

/**
 * MapLibre merakit URL worker-nya saat runtime, jadi Vite perlu dipaksa menyalin
 * berkas worker (dilakukan lewat impor `?url` di `WebGisMap.vue`). Vite
 * mempertahankan ekstensi `.mjs`, namun server produksi (nginx) melayani `.mjs`
 * sebagai `application/octet-stream`; browser menolak itu untuk *module worker*
 * sehingga sumber GeoJSON tidak pernah dimuat (peta tampak kosong meski basemap
 * muncul). Meng-emit worker sebagai `.js` membuat server melayaninya sebagai
 * `application/javascript` tanpa mengubah MIME server.
 */
function maplibreWorkerAsJsPlugin(): Plugin {
  return {
    name: 'geotag-das:maplibre-worker-as-js',
    apply: 'build',
    enforce: 'post',
    config() {
      return {
        build: {
          rollupOptions: {
            output: {
              assetFileNames: (assetInfo) => {
                if (assetInfo.names.some((name) => name.includes('maplibre-gl-worker'))) {
                  return 'assets/[name]-[hash].js'
                }
                return 'assets/[name]-[hash][extname]'
              },
            },
          },
        },
      }
    },
  }
}

export default defineConfig({
  plugins: [
    frappeui({
      frontendRoute: '/agriculture-management',
      // Port dev eksplisit agar tidak bentrok dengan app lain di bench ini.
      frappeProxy: { port: 5175 },
      buildConfig: {
        outDir: '../agriculture_management/public/agriculture_management',
      },
    }),
    vue(),
    maplibreWorkerAsJsPlugin(),
    copyIndexHtmlPlugin([resolve(wwwDir, 'share.html')]),
    devShareFallback(),
  ],
  // Base dev. Di produksi `buildConfig` menimpanya dengan
  // `/assets/hse_qita/geotag_das/` (diturunkan dari `outDir`).
  base: '/agriculture-management/',
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    proxy: {
      '/socket.io': {
        target: process.env.VITE_SOCKET_TARGET || 'http://127.0.0.1:9000',
        ws: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test-setup.ts'],
    server: {
      deps: {
        inline: ['frappe-ui'],
      },
    },
  },
})
