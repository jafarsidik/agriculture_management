import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import AppShell from '@/components/layout/AppShell.vue'
import { useSessionStore } from '@/stores/session'

/** Base SPA di Frappe. Halaman publik `/share/:token` tidak memakainya. */
export const APP_BASE = '/agriculture-management/'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/pages/public/LoginPage.vue'),
    meta: { public: true },
  },
  {
    path: '/share/:token',
    name: 'share-public',
    component: () => import('@/pages/public/SharePublicPage.vue'),
    meta: { public: true },
  },
  {
    path: '/',
    component: AppShell,
    children: [
      { path: '', redirect: { name: 'webgis' } },
      {
        path: 'webgis',
        name: 'webgis',
        component: () => import('@/pages/webgis/WebgisPage.vue'),
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: { name: 'webgis' } },
]

function buildRouter() {
  const router = createRouter({
    history: createWebHistory(APP_BASE),
    routes,
  })

  router.beforeEach(async (to) => {
    if (to.meta.public) return true

    const session = useSessionStore()
    if (!session.loaded) {
      await session.load()
    }
    if (session.error || !session.user) {
      return { path: '/login', query: { 'redirect-to': to.fullPath } }
    }
    return true
  })

  return router
}

export function createAppRouter() {
  return buildRouter()
}

const router = buildRouter()

export default router