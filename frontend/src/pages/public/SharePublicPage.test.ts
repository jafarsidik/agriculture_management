import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const mocks = vi.hoisted(() => ({
  getPublicView: vi.fn(),
  getPublicFeatures: vi.fn(() => ({
    submit: async () => ({ type: 'FeatureCollection', features: [] }),
    abort: vi.fn(),
  })),
}))

vi.mock('vue-router', async (original) => ({
  ...(await original<typeof import('vue-router')>()),
  useRoute: () => ({ params: { token: 'pub-1' } }),
}))

vi.mock('@/api/share', async (original) => ({
  ...(await original<typeof import('@/api/share')>()),
  getPublicView: mocks.getPublicView,
  getPublicFeatures: mocks.getPublicFeatures,
}))

vi.mock('@/components/webgis/WebGisMap.vue', () => ({
  default: {
    name: 'WebGisMap',
    props: ['layers', 'fitBbox', 'basemap'],
    emits: ['move', 'error'],
    template: '<div data-map />',
  },
}))

import SharePublicPage from './SharePublicPage.vue'

const ACTIVE_VIEW = {
  token: 'pub-1',
  judul: 'Progres DAS Barito',
  aktif: true,
  kedaluwarsa: '2099-12-31',
  layer_aktif: ['farm', 'plant_geotag'],
  bbox: [114.2, -3.3, 115, -2.5] as [number, number, number, number],
}

async function mountPage() {
  const wrapper = mount(SharePublicPage)
  await flushPromises()
  return wrapper
}

describe('pages/public/SharePublicPage', () => {
  beforeEach(() => {
    mocks.getPublicView.mockReset()
    mocks.getPublicFeatures.mockClear()
  })

  it('menampilkan judul, peta, dan layer aktif', async () => {
    mocks.getPublicView.mockResolvedValue(ACTIVE_VIEW)
    const w = await mountPage()

    expect(w.text()).toContain('Progres DAS Barito')
    expect(w.find('[data-map]').exists()).toBe(true)

    const map = w.findComponent({ name: 'WebGisMap' })
    expect(map.props('fitBbox')).toEqual([114.2, -3.3, 115, -2.5])
    const visible = (map.props('layers') as Array<{ id: string; visible: boolean }>)
      .filter((layer) => layer.visible)
      .map((layer) => layer.id)
      .sort()
    expect(visible).toEqual(['farm', 'plant_geotag'])
  })

  it('memuat fitur layer aktif pada bbox tautan', async () => {
    mocks.getPublicView.mockResolvedValue(ACTIVE_VIEW)
    await mountPage()

    expect(mocks.getPublicFeatures).toHaveBeenCalledWith(
      'pub-1',
      expect.objectContaining({ layer: 'farm', bbox: [114.2, -3.3, 115, -2.5] }),
    )
    expect(mocks.getPublicFeatures).not.toHaveBeenCalledWith(
      'pub-1',
      expect.objectContaining({ layer: 'farm_plot' }),
    )
  })

  it('menampilkan pesan saat tautan nonaktif (dicabut)', async () => {
    mocks.getPublicView.mockResolvedValue({ ...ACTIVE_VIEW, aktif: false })
    const w = await mountPage()

    expect(w.text()).toContain('sudah tidak aktif')
    expect(w.text()).toContain('dicabut')
    expect(w.find('[data-map]').exists()).toBe(false)
  })

  it('menampilkan pesan saat tautan kedaluwarsa', async () => {
    mocks.getPublicView.mockResolvedValue({ ...ACTIVE_VIEW, kedaluwarsa: '2020-01-01' })
    const w = await mountPage()

    expect(w.text()).toContain('sudah tidak aktif')
    expect(w.text()).toContain('Masa berlaku berakhir')
    expect(w.find('[data-map]').exists()).toBe(false)
  })

  it('menampilkan error ramah bila tautan tidak ditemukan', async () => {
    mocks.getPublicView.mockRejectedValue(new Error('Tautan tidak ditemukan'))
    const w = await mountPage()

    expect(w.text()).toContain('Tautan tidak ditemukan')
    expect(w.find('[data-map]').exists()).toBe(false)
  })

  it('memuat ulang data saat peta digeser', async () => {
    mocks.getPublicView.mockResolvedValue(ACTIVE_VIEW)
    const w = await mountPage()
    mocks.getPublicFeatures.mockClear()

    await w.findComponent({ name: 'WebGisMap' }).vm.$emit('move', {
      bbox: [114, -3, 115, -2],
      zoom: 11,
    })
    await flushPromises()

    expect(mocks.getPublicFeatures).toHaveBeenCalledWith(
      'pub-1',
      expect.objectContaining({ layer: 'farm', bbox: [114, -3, 115, -2], zoom: 11 }),
    )
  })
})