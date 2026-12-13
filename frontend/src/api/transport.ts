import { frappeRequest, setConfig } from 'frappe-ui'

export const API_MODULE_PREFIX: string =
  import.meta.env.VITE_API_MODULE_PREFIX || 'geotag_das.api'
/** Seluruh aplikasi memakai mock (dev/demo murni). */
export const USE_MOCK: boolean = import.meta.env.VITE_USE_MOCK === '1'
/**
 * Pakai backend nyata lebih dulu, lalu jatuh ke mock bila gagal (method kustom
 * atau doctype belum ada di server). Dipakai untuk build demo agar halaman
 * tetap terlihat walau sebagian backend belum tersedia.
 */
export const USE_MOCK_FALLBACK: boolean = import.meta.env.VITE_MOCK_FALLBACK === '1'
/** Mock ikut aktif bila salah satu mode di atas menyala. */
export const MOCK_ENABLED: boolean = USE_MOCK || USE_MOCK_FALLBACK

export type ResourceFetcher = (options: {
  url: string
  params?: Record<string, unknown>
  signal?: AbortSignal
}) => Promise<unknown>

let mockFetcher: ResourceFetcher | null = null

export function apiMethod(modul: string, fungsi: string): string {
  return `${API_MODULE_PREFIX}.${modul}.${fungsi}`
}

export function registerMockFetcher(fetcher: ResourceFetcher): void {
  mockFetcher = fetcher
}

function isAbort(err: unknown): boolean {
  return (
    typeof err === 'object' && err !== null && (err as { name?: string }).name === 'AbortError'
  )
}

/**
 * Fetcher gabungan: coba `primary` (backend nyata) dulu; bila gagal, pakai
 * `fallback` (mock). Bila keduanya gagal, lempar error asli `primary` agar
 * penyebab sebenarnya tidak tertutup. Abort diteruskan tanpa fallback.
 */
export function makeFallbackFetcher(
  primary: ResourceFetcher,
  fallback: ResourceFetcher,
): ResourceFetcher {
  return async (options) => {
    try {
      return await primary(options)
    } catch (err) {
      if (isAbort(err)) throw err
      try {
        return await fallback(options)
      } catch {
        throw err
      }
    }
  }
}

export function initApi(): void {
  if (USE_MOCK) {
    if (!mockFetcher) {
      throw new Error(
        'Mode mock aktif tetapi mock fetcher belum terdaftar. Import src/api/mock/server sebelum memanggil initApi().',
      )
    }
    setConfig('resourceFetcher', mockFetcher)
    return
  }
  if (USE_MOCK_FALLBACK && mockFetcher) {
    // Mode nyata lebih dulu; bila server belum punya method/doctype, sajikan
    // data mock. Bila mock pun tak mengenal URL-nya, lempar error asli.
    setConfig('resourceFetcher', makeFallbackFetcher(frappeRequest, mockFetcher))
    return
  }
  // Mode nyata: pakai `frappeRequest` (bukan `request` mentah default
  // frappe-ui) agar URL relatif diberi prefix `/api/method/` dan header
  // `X-Frappe-CSRF-Token` disertakan dari `window.csrf_token`.
  setConfig('resourceFetcher', frappeRequest)
}
