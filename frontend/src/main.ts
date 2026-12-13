import { createApp } from 'vue'
import { createPinia } from 'pinia'
import 'maplibre-gl/dist/maplibre-gl.css'
import './style.css'
import App from './App.vue'
import router from './router'
import { MOCK_ENABLED, initApi } from '@/api/transport'

async function bootstrap() {
  // Mock hanya dimuat saat mock aktif (murni atau fallback): dijaga sebagai
  // import dinamis agar fixture besar tidak ikut dijalankan di produksi murni.
  if (MOCK_ENABLED) {
    await import('@/api/mock/server')
  }
  initApi()

  const app = createApp(App)
  app.use(createPinia())
  app.use(router)
  app.mount('#app')
}

bootstrap().catch((error) => {
  console.error('Gagal memulai Geotag DAS:', error)
})
