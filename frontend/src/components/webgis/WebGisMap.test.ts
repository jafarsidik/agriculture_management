import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { mount } from '@vue/test-utils'

interface MapMock {
  on: ReturnType<typeof vi.fn>
  off: ReturnType<typeof vi.fn>
  addControl: ReturnType<typeof vi.fn>
  remove: ReturnType<typeof vi.fn>
  addSource: ReturnType<typeof vi.fn>
  getSource: ReturnType<typeof vi.fn>
  addLayer: ReturnType<typeof vi.fn>
  removeLayer: ReturnType<typeof vi.fn>
  setPaintProperty: ReturnType<typeof vi.fn>
  setLayoutProperty: ReturnType<typeof vi.fn>
  setStyle: ReturnType<typeof vi.fn>
  easeTo: ReturnType<typeof vi.fn>
  flyTo: ReturnType<typeof vi.fn>
  fitBounds: ReturnType<typeof vi.fn>
  getZoom: ReturnType<typeof vi.fn>
  getBounds: ReturnType<typeof vi.fn>
  getCanvas: ReturnType<typeof vi.fn>
  project: ReturnType<typeof vi.fn>
  unproject: ReturnType<typeof vi.fn>
  queryRenderedFeatures: ReturnType<typeof vi.fn>
  setFeatureState: ReturnType<typeof vi.fn>
  removeFeatureState: ReturnType<typeof vi.fn>
}

const mocks = vi.hoisted(() => {
  const handlers: Record<string, Array<(event?: unknown) => void>> = {}
  const sourceMock = { setData: vi.fn() }
  const canvasMock = { style: {} as Record<string, string> }
  const mapOptions: Array<Record<string, unknown>> = []
  const mapMock = {
    on: vi.fn((event: string, fn: (payload?: unknown) => void) => {
      ;(handlers[event] ??= []).push(fn)
    }),
    off: vi.fn(),
    addControl: vi.fn(),
    remove: vi.fn(),
    addSource: vi.fn(),
    getSource: vi.fn(() => sourceMock),
    addLayer: vi.fn(),
    removeLayer: vi.fn(),
    setPaintProperty: vi.fn(),
    setLayoutProperty: vi.fn(),
    setStyle: vi.fn(),
    easeTo: vi.fn(),
    flyTo: vi.fn(),
    fitBounds: vi.fn(),
    getZoom: vi.fn(() => 11),
    getBounds: vi.fn(() => ({
      getWest: () => 99,
      getSouth: () => -3,
      getEast: () => 101,
      getNorth: () => -2,
    })),
    getCanvas: vi.fn(() => canvasMock),
    project: vi.fn(() => ({ x: 0, y: 0 })),
    unproject: vi.fn(() => ({ lng: 100, lat: -2 })),
    queryRenderedFeatures: vi.fn(() => []),
    setFeatureState: vi.fn(),
    removeFeatureState: vi.fn(),
  }
  return { handlers, mapMock, sourceMock, canvasMock, mapOptions }
})

vi.mock('maplibre-gl', () => ({
  Map: vi.fn(function mapMockFactory(options: Record<string, unknown>) {
    mocks.mapOptions.push(options)
    return mocks.mapMock
  }),
  NavigationControl: vi.fn(function navigationControlFactory() {
    return {}
  }),
  ScaleControl: vi.fn(function scaleControlFactory() {
    return {}
  }),
  setWorkerUrl: vi.fn(),
}))

import WebGisMap from './WebGisMap.vue'
import type { MapLayerState, MapOverlayState } from './types'

const handlers = mocks.handlers
const mapMock = mocks.mapMock as unknown as MapMock

const layer = (over: Partial<MapLayerState> = {}): MapLayerState => ({
  id: 'farm',
  label: 'Farm',
  visible: true,
  opacity: 1,
  data: { type: 'FeatureCollection', features: [] },
  ...over,
})

describe('webgis/WebGisMap', () => {
  beforeEach(() => {
    for (const key of Object.keys(handlers)) delete handlers[key]
    vi.clearAllMocks()
    mocks.mapOptions.length = 0
    mocks.canvasMock.style.cursor = ''
    vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => {
      cb(0)
      return 0
    })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('memancarkan move ter-debounce saat peta bergerak', async () => {
    vi.useFakeTimers()
    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    handlers['moveend'].forEach((fn) => fn())
    expect(w.emitted('move')).toBeUndefined()
    vi.advanceTimersByTime(300)
    expect(w.emitted('move')?.at(-1)?.[0]).toMatchObject({ zoom: 11 })
    vi.useRealTimers()
  })

  it('klik fitur nyata memancarkan feature-click, klaster hanya zoom', () => {
    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    const click = handlers['click'][0] as (event: unknown) => void
    const at = { point: { x: 10, y: 10 }, lngLat: { lng: 100, lat: -2 } }

    mapMock.queryRenderedFeatures.mockReturnValueOnce([
      {
        layer: { id: 'plant_geotag-circle' },
        properties: { cluster: true, point_count: 12 },
        geometry: { type: 'Point', coordinates: [100, -2] },
      },
    ])
    click(at)
    expect(mapMock.easeTo).toHaveBeenCalled()
    expect(w.emitted('feature-click')).toBeUndefined()

    mapMock.queryRenderedFeatures.mockReturnValueOnce([
      {
        layer: { id: 'farm-fill' },
        properties: { name: 'FARM-1', sk_rehab_das: 'SK-1' },
        geometry: { type: 'Polygon', coordinates: [] },
      },
    ])
    click(at)
    expect(w.emitted('feature-click')?.at(-1)?.[0]).toMatchObject({ layer: 'farm', name: 'FARM-1' })
  })

  it('mode ukur mencatat lngLat bahkan di kanvas kosong', () => {
    const w = mount(WebGisMap, { props: { layers: [layer()], measure: true } })
    handlers['click'][0]({
      point: { x: 5, y: 5 },
      lngLat: { lng: 100.5, lat: -2.5 },
    })
    expect(w.emitted('measure-click')?.at(-1)?.[0]).toEqual([100.5, -2.5])
    expect(w.emitted('feature-click')).toBeUndefined()
  })

  it('opasitas mengubah paint tanpa menambah source atau mengunggah data ulang', async () => {
    const data = layer().data
    const w = mount(WebGisMap, { props: { layers: [layer({ data })] } })
    const before = mapMock.addSource.mock.calls.length
    mocks.sourceMock.setData.mockClear()
    await w.setProps({ layers: [layer({ data, opacity: 0.4 })] })
    expect(mapMock.setPaintProperty).toHaveBeenCalled()
    expect(mapMock.addSource.mock.calls.length).toBe(before)
    expect(mocks.sourceMock.setData).not.toHaveBeenCalled()
  })

  it('data baru diunggah sekali ke source yang sudah ada', async () => {
    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    const next = {
      type: 'FeatureCollection' as const,
      features: [
        {
          type: 'Feature' as const,
          geometry: { type: 'Point' as const, coordinates: [100, -2] as [number, number] },
          properties: { name: 'T-1' },
        },
      ],
    }
    mocks.sourceMock.setData.mockClear()
    await w.setProps({ layers: [layer({ data: next })] })
    expect(mocks.sourceMock.setData).toHaveBeenCalledTimes(1)
    expect(mocks.sourceMock.setData).toHaveBeenCalledWith(next)
  })

  it('petak digambar sebagai garis batas, bukan fill yang menutup blok', () => {
    mount(WebGisMap, {
      props: { layers: [layer({ id: 'farm_plot', label: 'Farm Plot' })] },
    })
    const ids = mapMock.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toContain('farm_plot-outline')
    expect(ids).not.toContain('farm_plot-fill')
    const outline = mapMock.addLayer.mock.calls.find((call) => call[0].id === 'farm_plot-outline')
    // Warna fallback tetap warna layer; ekspresi menambahkan sorotan state.
    expect(JSON.stringify(outline?.[0].paint['line-color'])).toContain('#0ea5e9')
  })

  it('semua basemap mendeklarasikan glyph publik', () => {
    mount(WebGisMap, { props: { layers: [layer()] } })
    const style = mocks.mapOptions[0].style as { glyphs?: string }
    expect(style.glyphs).toBe('https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf')
  })

  it('basemap terrain dan topografi memakai sumber raster masing-masing', () => {
    for (const kind of ['terrain', 'topografi'] as const) {
      mocks.mapOptions.length = 0
      mount(WebGisMap, { props: { layers: [layer()], basemap: kind } })
      const style = mocks.mapOptions[0].style as {
        sources?: Record<string, { tiles?: string[]; attribution?: string }>
        layers?: Array<{ id: string; type: string }>
      }
      expect(style.sources?.[kind]?.tiles).toHaveLength(1)
      expect(style.sources?.[kind]?.attribution).toBeTruthy()
      expect(style.layers?.[0]).toMatchObject({ id: kind, type: 'raster' })
    }
  })

  it('hover hanya terbit sekali per identitas dan memakai feature-state', () => {
    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    mocks.mapMock.queryRenderedFeatures.mockReturnValue([
      {
        layer: { id: 'plant_geotag-circle' },
        id: 'T-1',
        properties: { name: 'T-1' },
        geometry: { type: 'Point', coordinates: [100, -2] },
      },
    ] as never)
    const move = handlers['mousemove'][0]
    move({ point: { x: 12, y: 9 }, lngLat: { lng: 100, lat: -2 } })
    move({ point: { x: 13, y: 9 }, lngLat: { lng: 100, lat: -2 } })

    expect(w.emitted('feature-hover')).toHaveLength(1)
    expect(w.emitted('feature-hover')?.[0]?.[0]).toMatchObject({
      selection: { layer: 'plant_geotag', name: 'T-1' },
      point: { x: 12, y: 9 },
    })
    expect(mocks.mapMock.setFeatureState).toHaveBeenCalledWith(
      { source: 'plant_geotag-src', id: 'T-1' },
      { hover: true },
    )
    expect(mocks.canvasMock.style.cursor).toBe('pointer')

    mocks.mapMock.queryRenderedFeatures.mockReturnValue([])
    move({ point: { x: 20, y: 20 }, lngLat: { lng: 101, lat: -2 } })
    expect(w.emitted('feature-hover')?.at(-1)?.[0]).toBeNull()
    expect(mocks.canvasMock.style.cursor).toBe('')
  })

  it('mouseout membatalkan frame hover yang masih tertunda', () => {
    const frames: FrameRequestCallback[] = []
    vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => {
      frames.push(cb)
      return 42
    })
    const cancel = vi.fn()
    vi.stubGlobal('cancelAnimationFrame', cancel)

    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    mocks.mapMock.queryRenderedFeatures.mockReturnValue([
      {
        layer: { id: 'plant_geotag-circle' },
        id: 'T-1',
        properties: { name: 'T-1' },
        geometry: { type: 'Point', coordinates: [100, -2] },
      },
    ] as never)

    handlers['mousemove'][0]({ point: { x: 12, y: 9 }, lngLat: { lng: 100, lat: -2 } })
    expect(w.emitted('feature-hover')).toBeUndefined()

    handlers['mouseout'][0]()
    expect(cancel).toHaveBeenCalledWith(42)

    // Jalankan frame yang seharusnya sudah dibatalkan; tidak boleh memancarkan hover.
    frames[0](0)
    expect(w.emitted('feature-hover')).toBeUndefined()
    expect(mocks.mapMock.setFeatureState).not.toHaveBeenCalled()
  })

  it('anchor mengikuti pergerakan peta dan kosong saat seleksi dibersihkan', async () => {
    mocks.mapMock.project.mockReturnValue({ x: 5, y: 6 })
    const w = mount(WebGisMap, {
      props: {
        layers: [layer()],
        selected: { layer: 'plant_geotag', name: 'T-1', doctype: 'Plant Geotag', lngLat: [100, -2] },
      },
    })
    handlers['move'][0]()
    expect(w.emitted('anchor')?.at(-1)?.[0]).toEqual({ x: 5, y: 6 })

    await w.setProps({ selected: null })
    expect(w.emitted('anchor')?.at(-1)?.[0]).toBeNull()
  })

  it('klik kanvas kosong memancarkan map-click, mode tambah selalu menempatkan titik', () => {
    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    mocks.mapMock.queryRenderedFeatures.mockReturnValue([])
    handlers['click'][0]({ point: { x: 1, y: 1 }, lngLat: { lng: 100, lat: -2 } })
    expect(w.emitted('map-click')?.at(-1)?.[0]).toEqual([100, -2])

    const add = mount(WebGisMap, { props: { layers: [layer()], mode: 'add-waypoint' } })
    mocks.mapMock.queryRenderedFeatures.mockReturnValue([
      {
        layer: { id: 'plant_geotag-circle' },
        id: 'T-1',
        properties: { name: 'T-1' },
        geometry: { type: 'Point', coordinates: [100, -2] },
      },
    ] as never)
    handlers['click'].at(-1)!({ point: { x: 2, y: 2 }, lngLat: { lng: 100.5, lat: -2.5 } })
    expect(add.emitted('map-click')?.at(-1)?.[0]).toEqual([100.5, -2.5])
    expect(add.emitted('feature-click')).toBeUndefined()
    expect(mocks.canvasMock.style.cursor).toBe('crosshair')
  })

  it('pratinjau menambah source dan memfokuskan kamera', () => {
    const preview = {
      type: 'FeatureCollection' as const,
      features: [
        {
          type: 'Feature' as const,
          geometry: {
            type: 'Polygon' as const,
            coordinates: [[[100, -2], [101, -2], [101, -1], [100, -2]]],
          },
          properties: {},
        },
      ],
    }
    mount(WebGisMap, { props: { layers: [layer()], preview } })
    expect(mocks.mapMock.addSource).toHaveBeenCalledWith(
      'preview-src',
      expect.objectContaining({ data: preview }),
    )
    expect(mocks.mapMock.fitBounds).toHaveBeenCalled()
  })

  it('seleksi diterapkan ulang setelah data layer berubah', async () => {
    const w = mount(WebGisMap, {
      props: {
        layers: [layer()],
        selected: { layer: 'farm', name: 'FARM-1', doctype: 'Farm', featureId: 'FARM-1' },
      },
    })
    mocks.mapMock.setFeatureState.mockClear()
    await w.setProps({ layers: [layer({ data: { type: 'FeatureCollection', features: [] } })] })
    expect(mocks.mapMock.setFeatureState).toHaveBeenCalledWith(
      { source: 'farm-src', id: 'FARM-1' },
      { selected: true },
    )
  })

  it('fitBbox prop memanggil fitBounds dan resetView kembali ke awal', async () => {
    const w = mount(WebGisMap, { props: { layers: [layer()], fitBbox: [99, -3, 101, -2] } })
    await w.vm.$nextTick()
    expect(mapMock.fitBounds).toHaveBeenCalled()
    w.vm.resetView()
    expect(mapMock.flyTo).toHaveBeenCalled()
  })

  it('hover membatasi pencarian ke layer data yang sudah dibuat', () => {
    const w = mount(WebGisMap, { props: { layers: [layer()] } })
    mocks.mapMock.queryRenderedFeatures.mockReturnValue([])
    handlers['mousemove'][0]({ point: { x: 12, y: 9 }, lngLat: { lng: 100, lat: -2 } })

    const args = mocks.mapMock.queryRenderedFeatures.mock.calls.at(-1) as unknown as
      | [unknown, { layers: string[] }]
      | undefined
    expect(args?.[0]).toEqual([12, 9])
    expect(args?.[1]).toMatchObject({ layers: expect.arrayContaining(['farm-fill', 'farm-outline']) })
    expect(args?.[1]?.layers.some((id) => id.startsWith('preview'))).toBe(false)
    expect(w.emitted('feature-hover')).toBeUndefined()
  })

  it('anchor sudah tersedia tepat setelah peta siap', () => {
    mocks.mapMock.project.mockReturnValue({ x: 7, y: 8 })
    const w = mount(WebGisMap, {
      props: {
        layers: [layer()],
        selected: { layer: 'plant_geotag', name: 'T-1', doctype: 'Plant Geotag', lngLat: [100, -2] },
      },
    })
    expect(w.emitted('anchor')?.at(-1)?.[0]).toEqual({ x: 7, y: 8 })
  })

  const surveyorOverlay: MapOverlayState = {
    id: 'surveyor',
    kind: 'surveyor',
    data: { type: 'FeatureCollection', features: [] },
  }

  it('menyinkronkan overlay saat mount dan saat prop berubah', async () => {
    const w = mount(WebGisMap, { props: { layers: [layer()], overlays: [surveyorOverlay] } })
    expect(mapMock.addSource).toHaveBeenCalledWith(
      'overlay-surveyor-src',
      expect.objectContaining({ type: 'geojson' }),
    )
    expect(mapMock.addLayer).toHaveBeenCalledWith(
      expect.objectContaining({ id: 'overlay-surveyor-circle' }),
    )

    const route: MapOverlayState = {
      id: 'rute',
      kind: 'route',
      data: { type: 'FeatureCollection', features: [] },
    }
    await w.setProps({ overlays: [surveyorOverlay, route] })
    expect(mapMock.addLayer).toHaveBeenCalledWith(
      expect.objectContaining({ id: 'overlay-rute-line' }),
    )
  })

  it('membuat ulang overlay setelah style.load', () => {
    mount(WebGisMap, { props: { layers: [layer()], overlays: [surveyorOverlay] } })
    mapMock.addLayer.mockClear()
    handlers['style.load']?.forEach((fn) => fn())
    expect(mapMock.addLayer).toHaveBeenCalledWith(
      expect.objectContaining({ id: 'overlay-surveyor-circle' }),
    )
  })
})
