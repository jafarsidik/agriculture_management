import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { useSessionStore } from '@/stores/session'

vi.mock('@/components/webgis/WebGisMap.vue', () => ({
  default: {
    name: 'WebGisMap',
    props: ['layers', 'basemap', 'fitBbox', 'selected', 'measure', 'mode', 'preview', 'overlays'],
    emits: [
      'ready',
      'move',
      'feature-click',
      'cursor',
      'measure-click',
      'error',
      'feature-hover',
      'anchor',
      'map-click',
    ],
    template: '<div data-map />',
  },
}))

vi.mock('@/api/gis', async (orig) => ({
  ...(await orig<typeof import('@/api/gis')>()),
  getFeatures: vi.fn(() => ({
    submit: async () => ({ type: 'FeatureCollection', features: [] }),
    abort: vi.fn(),
  })),
  getFeatureDetail: vi.fn(async () => ({
    name: 'BLK-1',
    doctype: 'Blok',
    pemilik: 'Kelompok Tani A',
    luas_ha: 42,
  })),
}))

vi.mock('@/api/sk', async (orig) => ({
  ...(await orig<typeof import('@/api/sk')>()),
  searchSkList: vi.fn(() => ({
    update: vi.fn(),
    reload: vi.fn(async () => [{ name: 'SK-1', nomor_sk: 'SK-1', nama_das: 'DAS Barito' }]),
  })),
  skExtent: vi.fn(async () => [99, -3, 101, -2] as [number, number, number, number]),
  skRegionRows: vi.fn(async () => []),
  skNamesMatching: vi.fn(async () => ['SK-1']),
  jenisTanamanOptions: vi.fn(async () => []),
  blokPelaksanaOptions: vi.fn(async () => []),
}))

vi.mock('@/components/webgis/ReviewDialog.vue', () => ({
  default: {
    name: 'ReviewDialog',
    props: ['modelValue', 'target', 'defaultDecision'],
    emits: ['update:modelValue', 'done'],
    template: '<div data-review-dialog />',
  },
}))

vi.mock('@/components/webgis/WaypointDialog.vue', () => ({
  default: {
    name: 'WaypointDialog',
    props: ['modelValue', 'mode', 'posisi', 'name', 'oldPosisi'],
    emits: ['update:modelValue', 'done'],
    template: '<div data-waypoint-dialog />',
  },
}))

import WebgisPage from './WebgisPage.vue'
import SearchBox from '@/components/webgis/controls/SearchBox.vue'

/** Promise yang penyelesaiannya dikendalikan test (untuk uji balapan). */
function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((r) => {
    resolve = r
  })
  return { promise, resolve }
}

describe('pages/webgis', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('merender peta + panel layer', () => {
    const w = mount(WebgisPage)
    expect(w.find('[data-map]').exists()).toBe(true)
    expect(w.text()).toContain('Layer')
    expect(w.text()).toContain('Blok')
  })

  it('klik fitur memuat detail ke panel Data', async () => {
    const w = mount(WebgisPage)
    w.findComponent({ name: 'WebGisMap' }).vm.$emit('feature-click', {
      layer: 'blok',
      name: 'BLK-1',
      doctype: 'Blok',
    })
    await flushPromises()
    expect(w.text()).toContain('Kelompok Tani A')
  })

  it('memuat data peta saat peta siap', async () => {
    const gis = await import('@/api/gis')
    const w = mount(WebgisPage)
    w.findComponent({ name: 'WebGisMap' }).vm.$emit('ready')
    await flushPromises()
    expect(gis.getFeatures).toHaveBeenCalled()
  })

  it('SK tanpa blok tetap memuat ulang layer yang sudah terfilter', async () => {
    const gis = await import('@/api/gis')
    const sk = await import('@/api/sk')
    vi.mocked(sk.skExtent).mockResolvedValueOnce(null)
    const load = vi.mocked(gis.getFeatures)

    const w = mount(WebgisPage)
    w.findComponent({ name: 'WebGisMap' }).vm.$emit('ready')
    await flushPromises()
    const before = load.mock.calls.length

    w.findComponent(SearchBox).vm.$emit('select', { name: 'SK-KOSONG', nomor_sk: 'SK-KOSONG' })
    await flushPromises()

    expect(load.mock.calls.length).toBeGreaterThan(before)
    const filters = load.mock.calls.map((call) => (call[0] as { filters: unknown[] }).filters)
    expect(filters).toContainEqual(expect.arrayContaining([['sk_rehab_das', '=', 'SK-KOSONG']]))
  })

  it('kegagalan skExtent tidak membatalkan pemilihan SK', async () => {
    const gis = await import('@/api/gis')
    const sk = await import('@/api/sk')
    vi.mocked(sk.skExtent).mockRejectedValueOnce(new Error('jaringan putus'))
    const load = vi.mocked(gis.getFeatures)

    const w = mount(WebgisPage)
    w.findComponent({ name: 'WebGisMap' }).vm.$emit('ready')
    await flushPromises()
    const before = load.mock.calls.length

    w.findComponent(SearchBox).vm.$emit('select', { name: 'SK-1', nomor_sk: 'SK-1' })
    await flushPromises()

    expect(load.mock.calls.length).toBeGreaterThan(before)
  })

  it('respons detail lama tidak menimpa pilihan terbaru', async () => {
    const gis = await import('@/api/gis')
    const first = deferred<{ name: string; doctype: string; pemilik: string }>()
    const second = deferred<{ name: string; doctype: string; pemilik: string }>()
    const detail = vi.mocked(gis.getFeatureDetail)
    detail.mockImplementationOnce(() => first.promise)
    detail.mockImplementationOnce(() => second.promise)

    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('feature-click', { layer: 'blok', name: 'BLK-1', doctype: 'Blok' })
    map.vm.$emit('feature-click', { layer: 'blok', name: 'BLK-2', doctype: 'Blok' })

    second.resolve({ name: 'BLK-2', doctype: 'Blok', pemilik: 'Pemilik Baru' })
    await flushPromises()
    first.resolve({ name: 'BLK-1', doctype: 'Blok', pemilik: 'Pemilik Lama' })
    await flushPromises()

    expect(w.text()).toContain('Pemilik Baru')
    expect(w.text()).not.toContain('Pemilik Lama')
  })

  it('panel Data tetap menawarkan review untuk Tanaman tanpa doctype pada detail', async () => {
    useSessionStore().apply({ user: 'Admin', full_name: 'Admin', roles: ['Admin'] })
    const gis = await import('@/api/gis')
    vi.mocked(gis.getFeatureDetail).mockResolvedValueOnce({
      name: 'T-1',
      status_validasi: 'Perlu Review',
    })

    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    map.vm.$emit('feature-click', {
      layer: 'tanaman',
      name: 'T-1',
      doctype: 'Tanaman',
      lngLat: [100, -2],
    })
    await flushPromises()

    const panel = w.findComponent({ name: 'FeaturePanel' })
    expect(panel.findAll('button').some((b) => b.text() === 'Setujui')).toBe(true)
  })

  it('mengganti SK membatalkan permintaan detail yang masih berjalan', async () => {
    const gis = await import('@/api/gis')
    const sk = await import('@/api/sk')
    // Jalur tanpa extent agar mock peta tidak perlu menyediakan `fitBbox`.
    vi.mocked(sk.skExtent).mockResolvedValueOnce(null)
    const pending = deferred<{ name: string; doctype: string; pemilik: string }>()
    vi.mocked(gis.getFeatureDetail).mockImplementationOnce(() => pending.promise)

    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('feature-click', { layer: 'blok', name: 'BLK-1', doctype: 'Blok' })
    w.findComponent(SearchBox).vm.$emit('select', { name: 'SK-1', nomor_sk: 'SK-1' })
    await flushPromises()

    pending.resolve({ name: 'BLK-1', doctype: 'Blok', pemilik: 'Pemilik Basi' })
    await flushPromises()

    expect(w.text()).toContain('Belum ada fitur dipilih')
    expect(w.text()).not.toContain('Pemilik Basi')
  })

  it('tombol reset tampilan mengembalikan kamera ke tampilan awal', async () => {
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    await flushPromises()
    map.vm.$emit('move', { bbox: [100, -3, 101, -2], zoom: 10 })
    await flushPromises()

    const reset = w.findAll('button').find((b) => b.text() === 'Reset tampilan')
    expect(reset).toBeTruthy()
    await reset!.trigger('click')
    await flushPromises()

    expect(map.props('fitBbox')).toEqual([95, -12, 141, 7])
  })

  it('klik fitur membuka popup dan menutupnya mengosongkan panel', async () => {
    useSessionStore().apply({ user: 'Admin', full_name: 'Admin', roles: ['Admin'] })
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    map.vm.$emit('anchor', { x: 12, y: 34 })
    map.vm.$emit('feature-click', {
      layer: 'tanaman',
      name: 'T-1',
      doctype: 'Tanaman',
      lngLat: [100, -2],
    })
    await flushPromises()
    expect(w.find('[role="dialog"]').exists()).toBe(true)
    expect(w.text()).toContain('Kelompok Tani A')

    await w.get('[aria-label="Tutup detail"]').trigger('click')
    await nextTick()
    expect(w.find('[role="dialog"]').exists()).toBe(false)
    expect(w.text()).toContain('Belum ada fitur dipilih')
  })

  it('klik legenda memfilter kondisi dan klik ulang menghapusnya', async () => {
    const gis = await import('@/api/gis')
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    await flushPromises()

    const mati = w.findAll('button').find((b) => b.text() === 'Mati')!
    await mati.trigger('click')
    await flushPromises()
    const withFilter = vi.mocked(gis.getFeatures).mock.calls.at(-1)![0] as { filters: unknown[] }
    expect(withFilter.filters).toContainEqual(['kondisi', '=', 'Mati'])
    expect(w.text()).toContain('Filter legenda: Mati')

    await mati.trigger('click')
    await flushPromises()
    const cleared = vi.mocked(gis.getFeatures).mock.calls.at(-1)![0] as { filters: unknown[] }
    expect(cleared.filters).not.toContainEqual(['kondisi', '=', 'Mati'])
  })

  it('review hanya untuk canReview dan memuat ulang setelah selesai', async () => {
    useSessionStore().apply({ user: 'Admin', full_name: 'Admin', roles: ['Admin'] })
    const gis = await import('@/api/gis')
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    map.vm.$emit('anchor', { x: 10, y: 10 })
    map.vm.$emit('feature-click', {
      layer: 'tanaman',
      name: 'T-1',
      doctype: 'Tanaman',
      lngLat: [100, -2],
    })
    await flushPromises()

    await w.findAll('button').find((b) => b.text() === 'Setujui')!.trigger('click')
    const dialog = w.findComponent({ name: 'ReviewDialog' })
    expect(dialog.props('defaultDecision')).toBe('setujui')

    const before = vi.mocked(gis.getFeatures).mock.calls.length
    dialog.vm.$emit('done', { doctype: 'Tanaman', name: 'T-1', status_validasi: 'Disetujui' })
    await flushPromises()
    expect(vi.mocked(gis.getFeatures).mock.calls.length).toBeGreaterThan(before)
    expect(w.text()).toContain('Status validasi diperbarui')
    expect(w.find('[role="dialog"]').exists()).toBe(true)
  })

  it('Konsultan tidak melihat aksi review', async () => {
    useSessionStore().apply({ user: 'Konsultan', full_name: 'Konsultan', roles: ['Konsultan'] })
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    map.vm.$emit('anchor', { x: 10, y: 10 })
    map.vm.$emit('feature-click', {
      layer: 'tanaman',
      name: 'T-1',
      doctype: 'Tanaman',
      lngLat: [100, -2],
    })
    await flushPromises()
    expect(w.findAll('button').some((b) => b.text() === 'Setujui')).toBe(false)
  })

  it('Escape menutup popup dan seleksi', async () => {
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    map.vm.$emit('anchor', { x: 10, y: 10 })
    map.vm.$emit('feature-click', {
      layer: 'blok',
      name: 'BLK-1',
      doctype: 'Blok',
      lngLat: [100, -2],
    })
    await flushPromises()
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    expect(w.find('[role="dialog"]').exists()).toBe(false)
  })

  it('tambah waypoint: mode peta, klik menempatkan, sukses memilih marker', async () => {
    useSessionStore().apply({ user: 'Surveyor', full_name: 'Surveyor', roles: ['Surveyor'] })
    const gis = await import('@/api/gis')
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    await flushPromises()

    await w.findAll('button').find((b) => b.text() === 'Tambah waypoint')!.trigger('click')
    expect(map.props('mode')).toBe('add-waypoint')
    expect(w.text()).toContain('Klik peta untuk menempatkan waypoint')

    map.vm.$emit('map-click', [100, -2])
    await nextTick()
    const dialog = w.findComponent({ name: 'WaypointDialog' })
    expect(dialog.exists()).toBe(true)
    expect(dialog.props('mode')).toBe('create')
    expect(dialog.props('posisi')).toEqual([100, -2])

    const before = vi.mocked(gis.getFeatures).mock.calls.length
    dialog.vm.$emit('done', { name: 'WP-UJI', posisi: [100, -2] })
    await flushPromises()

    expect(map.props('mode')).toBe('browse')
    expect(vi.mocked(gis.getFeatures).mock.calls.length).toBeGreaterThan(before)
    expect(map.props('selected')).toMatchObject({ layer: 'waypoint', name: 'WP-UJI' })
    const waypointLayer = (map.props('layers') as Array<{ id: string; visible: boolean }>).find(
      (item) => item.id === 'waypoint',
    )
    expect(waypointLayer?.visible).toBe(true)
  })

  it('pindah waypoint: aksi popup masuk mode geser lalu konfirmasi', async () => {
    useSessionStore().apply({ user: 'Surveyor', full_name: 'Surveyor', roles: ['Surveyor'] })
    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })
    map.vm.$emit('ready')
    map.vm.$emit('anchor', { x: 10, y: 10 })
    map.vm.$emit('feature-click', {
      layer: 'waypoint',
      name: 'WP-001',
      doctype: 'Waypoint',
      lngLat: [100, -2],
    })
    await flushPromises()

    await w.findAll('button').find((b) => b.text() === 'Pindahkan')!.trigger('click')
    expect(map.props('mode')).toBe('move-waypoint')
    map.vm.$emit('map-click', [100.5, -2.5])
    await nextTick()

    const dialog = w.findComponent({ name: 'WaypointDialog' })
    expect(dialog.props('mode')).toBe('move')
    expect(dialog.props('name')).toBe('WP-001')
    expect(dialog.props('posisi')).toEqual([100.5, -2.5])
    expect(dialog.props('oldPosisi')).toEqual([100, -2])

    dialog.vm.$emit('done', { name: 'WP-001', posisi: [100.5, -2.5] })
    await flushPromises()
    expect(map.props('mode')).toBe('browse')
    expect(map.props('selected')).toMatchObject({ name: 'WP-001', lngLat: [100.5, -2.5] })
  })

  it('Konsultan tidak melihat tombol tambah waypoint', async () => {
    useSessionStore().apply({ user: 'Konsultan', full_name: 'Konsultan', roles: ['Konsultan'] })
    const w = mount(WebgisPage)
    expect(w.findAll('button').some((b) => b.text() === 'Tambah waypoint')).toBe(false)
  })

  it('panel dapat disembunyikan dan ditampilkan kembali', async () => {
    const w = mount(WebgisPage)
    await w.findAll('button').find((b) => b.text() === 'Sembunyikan')!.trigger('click')
    expect(w.find('aside').attributes('style') ?? '').toContain('display: none')

    await w.findAll('button').find((b) => b.text() === 'Panel')!.trigger('click')
    expect(w.find('aside').attributes('style') ?? '').not.toContain('display: none')
  })

  it('geolokasi tak didukung menampilkan pesan jujur (tanpa posisi palsu)', async () => {
    const w = mount(WebgisPage)
    await w.get('[aria-label="Lokasi GPS saya"]').trigger('click')
    expect(w.text()).toContain('Perangkat tidak mendukung geolokasi')
  })

  it('mode kueri spasial menampilkan arahan dan bisa diselesaikan', async () => {
    const w = mount(WebgisPage)
    await w.findAll('button').find((b) => b.text() === 'Identifikasi titik')!.trigger('click')
    expect(w.text()).toContain('Klik peta untuk menjalankan kueri spasial')

    await w.get('[aria-label="Tutup kueri spasial"]').trigger('click')
    expect(w.text()).not.toContain('Klik peta untuk menjalankan kueri spasial')
  })

  it('pengukuran menurunkan overlay titik → garis → poligon ke peta', async () => {
    type Overlay = { id: string; data: { features: Array<{ geometry: { type: string } }> } }
    const measureOverlay = (overlays: Overlay[] | undefined) =>
      overlays?.find((item) => item.id === 'measure')

    const w = mount(WebgisPage)
    const map = w.findComponent({ name: 'WebGisMap' })

    await w.findAll('button').find((b) => b.text() === 'Ukur')!.trigger('click')
    expect(map.props('measure')).toBe(true)

    map.vm.$emit('measure-click', [100, -2])
    await nextTick()
    let overlay = measureOverlay(map.props('overlays') as Overlay[])
    expect(overlay?.data.features.filter((f) => f.geometry.type === 'Point')).toHaveLength(1)
    expect(overlay?.data.features.some((f) => f.geometry.type === 'LineString')).toBe(false)

    map.vm.$emit('measure-click', [101, -2])
    await nextTick()
    overlay = measureOverlay(map.props('overlays') as Overlay[])
    expect(overlay?.data.features.some((f) => f.geometry.type === 'LineString')).toBe(true)

    map.vm.$emit('measure-click', [101, -1])
    await nextTick()
    overlay = measureOverlay(map.props('overlays') as Overlay[])
    expect(overlay?.data.features.some((f) => f.geometry.type === 'Polygon')).toBe(true)
  })
})
