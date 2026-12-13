import { docResource, methodResource } from './resource'
import type { Session } from './types'

interface UserDoc {
  full_name?: string
  roles?: Array<{ role: string }>
}

declare global {
  interface Window {
    /** Diisi controller `www/geotag-das.py` via `context.boot` (produksi). */
    user?: string
  }
}

/**
 * Muat sesi pengguna lewat session cookie Frappe.
 *
 * Di produksi, controller `www` sudah menyetel `window.user` (boot) sehingga
 * nama user tidak perlu diambil ulang; daftar role tetap diambil dari
 * `frappe.client.get(User)`. Saat boot tidak ada (mis. dev/mock), fallback ke
 * `frappe.auth.get_logged_user`. Kedua endpoint diasumsikan tersedia
 * (dicatat di `docs/ASSUMPTIONS.md`).
 */
export async function fetchSession(): Promise<Session> {
  let user: string

  const bootUser = typeof window !== 'undefined' ? window.user : undefined
  if (bootUser) {
    if (bootUser === 'Guest') {
      throw new Error('Sesi tidak ditemukan')
    }
    user = bootUser
  } else {
    const userResource = methodResource('frappe.auth.get_logged_user')
    const logged = (await userResource.reload()) as string | null
    if (!logged || logged === 'Guest') {
      throw new Error('Sesi tidak ditemukan')
    }
    user = logged
  }

  const profile = (await docResource('User', user).reload()) as UserDoc | null

  return {
    user,
    full_name: profile?.full_name ?? user,
    roles: (profile?.roles ?? []).map((row) => row.role),
  }
}
