import { describe, it, expect, vi, beforeEach } from 'vitest'

const mocks = vi.hoisted(() => ({
  insertResource: vi.fn(),
  setValueResource: vi.fn(),
  methodResource: vi.fn(),
}))

vi.mock('./resource', () => ({
  insertResource: mocks.insertResource,
  setValueResource: mocks.setValueResource,
  methodResource: mocks.methodResource,
}))

import {
  DEFAULT_SHARE_BBOX,
  SHARE_LAYERS,
  SHARE_LIST,
  canManageShare,
  createShare,
  getPublicFeatures,
  getPublicView,
  isShareActive,
  isShareExpired,
  makeShareToken,
  normalizeShareView,
  revokeShare,
  shareUrl,
} from './share'

describe('api/share', () => {
  beforeEach(() => {
    mocks.insertResource.mockReset()
    mocks.setValueResource.mockReset()
    mocks.methodResource.mockReset()
  })

  it('konfigurasi daftar Share WebGIS', () => {
    expect(SHARE_LIST.doctype).toBe('Share WebGIS')
    expect(SHARE_LIST.orderBy).toBe('creation desc')
    expect(SHARE_LIST.columns.map((column) => column.key)).toEqual([
      'token',
      'judul',
      'layer_aktif',
      'aktif',
      'kedaluwarsa',
    ])
  })

  it('layer share hanya layer peta yang dikenal', () => {
    expect(SHARE_LAYERS.map((layer) => layer.value)).toEqual([
      'farm',
      'farm_plot',
      'plant_geotag',
      'waypoint',
      'device',
    ])
  })

  it('makeShareToken menghasilkan slug dari judul', () => {
    const token = makeShareToken('Progres Rehab DAS Barito')
    expect(token).toMatch(/^pub-progres-rehab-das-barito-[a-z0-9]{4,}$/)
    expect(makeShareToken('   ')).toMatch(/^pub-peta-[a-z0-9]{4,}$/)
  })

  it('createShare mengirim layer & bbox sebagai JSON string', () => {
    const submit = vi.fn()
    mocks.insertResource.mockReturnValue({ submit })
    createShare({
      judul: 'Peta Barito',
      kedaluwarsa: '2026-12-31',
      layers: ['farm', 'plant_geotag'],
      bbox: [114, -3, 115, -2],
    })
    expect(mocks.insertResource).toHaveBeenCalledWith('Share WebGIS')
    expect(submit).toHaveBeenCalledWith(
      expect.objectContaining({
        judul: 'Peta Barito',
        aktif: 1,
        kedaluwarsa: '2026-12-31',
        layer_aktif: JSON.stringify(['farm', 'plant_geotag']),
        bbox: JSON.stringify([114, -3, 115, -2]),
      }),
    )
    expect(String(submit.mock.calls[0][0].token)).toMatch(/^pub-peta-barito-/)
  })

  it('createShare memakai bbox default bila tidak diisi', () => {
    const submit = vi.fn()
    mocks.insertResource.mockReturnValue({ submit })
    createShare({ judul: 'X', layers: ['farm'] })
    expect(submit.mock.calls[0][0].bbox).toBe(JSON.stringify(DEFAULT_SHARE_BBOX))
  })

  it('revokeShare menonaktifkan tautan lewat set_value', () => {
    const submit = vi.fn()
    mocks.setValueResource.mockReturnValue({ submit })
    revokeShare('SHR-0001')
    expect(mocks.setValueResource).toHaveBeenCalledWith('Share WebGIS')
    expect(submit).toHaveBeenCalledWith({ name: 'SHR-0001', aktif: 0 })
  })

  it('getPublicView memanggil endpoint guest dan menormalkan JSON string', async () => {
    mocks.methodResource.mockReturnValue({
      submit: vi.fn(async () => ({
        token: 'pub-1',
        judul: 'Peta Barito',
        aktif: 1,
        kedaluwarsa: '2026-12-31',
        layer_aktif: JSON.stringify(['farm', 'plant_geotag', 'tidak-ada']),
        bbox: JSON.stringify([114, -3, 115, -2]),
      })),
    })
    const view = await getPublicView('pub-1')
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.share.get_public_view',
      expect.any(Function),
    )
    const makeParams = mocks.methodResource.mock.calls[0][1] as () => unknown
    expect(makeParams()).toEqual({ token: 'pub-1' })
    expect(view.layer_aktif).toEqual(['farm', 'plant_geotag'])
    expect(view.bbox).toEqual([114, -3, 115, -2])
  })

  it('getPublicFeatures mengirim token dan query ke endpoint publik', () => {
    mocks.methodResource.mockReturnValue({ submit: vi.fn(), abort: vi.fn() })
    const query = { layer: 'farm' as const, bbox: [114, -3, 115, -2] as const, zoom: 11 }
    getPublicFeatures('pub-1', { ...query, bbox: [114, -3, 115, -2] })
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.share.get_public_features',
      expect.any(Function),
    )
    const makeParams = mocks.methodResource.mock.calls[0][1] as () => unknown
    expect(makeParams()).toEqual({ token: 'pub-1', ...query })
  })

  it('normalizeShareView menerima array langsung dan membuang bbox rusak', () => {
    const view = normalizeShareView({
      token: 'pub-2',
      judul: 'Musi',
      aktif: true,
      layer_aktif: ['farm_plot'],
      bbox: [1, 2, 3],
    })
    expect(view.aktif).toBe(true)
    expect(view.layer_aktif).toEqual(['farm_plot'])
    expect(view.bbox).toBeNull()
  })

  it('status aktif memperhitungkan kedaluwarsa', () => {
    const today = '2026-11-24'
    expect(isShareExpired({ kedaluwarsa: '2026-11-23' }, today)).toBe(true)
    expect(isShareExpired({ kedaluwarsa: '2026-11-24' }, today)).toBe(false)
    expect(isShareExpired({ kedaluwarsa: null }, today)).toBe(false)
    expect(isShareActive({ aktif: true, kedaluwarsa: '2026-12-31' }, today)).toBe(true)
    expect(isShareActive({ aktif: false, kedaluwarsa: null }, today)).toBe(false)
    expect(isShareActive({ aktif: true, kedaluwarsa: '2026-01-01' }, today)).toBe(false)
  })

  it('canManageShare hanya untuk role pengelola', () => {
    expect(canManageShare(['Master Admin'])).toBe(true)
    expect(canManageShare(['Admin'])).toBe(true)
    expect(canManageShare(['System Manager'])).toBe(true)
    expect(canManageShare(['Surveyor'])).toBe(false)
    expect(canManageShare(['Konsultan'])).toBe(false)
  })

  it('shareUrl menunjuk halaman publik', () => {
    expect(shareUrl('pub-1')).toBe(`${window.location.origin}/share/pub-1`)
  })
})