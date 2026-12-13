import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { getConfig, setConfig } from 'frappe-ui'

describe('api/transport', () => {
  beforeEach(() => {
    // konfigurasi frappe-ui disimpan di globalThis (process-wide), jadi bersihkan antar test
    setConfig('resourceFetcher', undefined)
    vi.resetModules()
  })

  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it('membangun nama method sesuai prefix', async () => {
    vi.stubEnv('VITE_USE_MOCK', '1')
    const { apiMethod } = await import('./transport')
    expect(apiMethod('gis', 'get_features')).toBe('geotag_das.api.gis.get_features')
  })

  it('mengganti resourceFetcher saat mode mock', async () => {
    vi.stubEnv('VITE_USE_MOCK', '1')
    const { registerMockFetcher, initApi } = await import('./transport')
    const fetcher = vi.fn().mockResolvedValue([])
    registerMockFetcher(fetcher)
    initApi()
    expect(getConfig('resourceFetcher')).toBe(fetcher)
  })

  it('melempar error jelas bila mock menyala tapi belum terdaftar', async () => {
    vi.stubEnv('VITE_USE_MOCK', '1')
    const { initApi } = await import('./transport')
    expect(() => initApi()).toThrow(/mock fetcher/i)
  })

  it('memakai frappeRequest (bukan request mentah) saat mock mati', async () => {
    vi.stubEnv('VITE_USE_MOCK', '')
    const { initApi } = await import('./transport')
    // Impor dinamis ikut registry pasca `resetModules()` agar identitas fungsi
    // cocok dengan yang dipakai transport.
    const { frappeRequest } = await import('frappe-ui')
    initApi()
    // frappeRequest menambah prefix `/api/method/` dan header CSRF; `request`
    // mentah tidak, sehingga mode nyata akan gagal (login loop) tanpa ini.
    expect(getConfig('resourceFetcher')).toBe(frappeRequest)
  })

  it('makeFallbackFetcher memakai mock saat backend nyata gagal', async () => {
    const { makeFallbackFetcher } = await import('./transport')
    const primary = vi.fn().mockRejectedValue(new Error('404'))
    const fallback = vi.fn().mockResolvedValue('dari-mock')
    const fetcher = makeFallbackFetcher(primary, fallback)
    await expect(fetcher({ url: 'geotag_das.api.gis.get_features' })).resolves.toBe('dari-mock')
    expect(fallback).toHaveBeenCalledOnce()
  })

  it('makeFallbackFetcher melempar error asli bila mock juga gagal', async () => {
    const { makeFallbackFetcher } = await import('./transport')
    const original = new Error('404 asli')
    const fetcher = makeFallbackFetcher(
      vi.fn().mockRejectedValue(original),
      vi.fn().mockRejectedValue(new Error('mock tidak kenal')),
    )
    await expect(fetcher({ url: 'entah' })).rejects.toBe(original)
  })

  it('makeFallbackFetcher meneruskan AbortError tanpa fallback', async () => {
    const { makeFallbackFetcher } = await import('./transport')
    const abort = Object.assign(new Error('dibatalkan'), { name: 'AbortError' })
    const fallback = vi.fn()
    const fetcher = makeFallbackFetcher(vi.fn().mockRejectedValue(abort), fallback)
    await expect(fetcher({ url: 'x' })).rejects.toBe(abort)
    expect(fallback).not.toHaveBeenCalled()
  })
})
