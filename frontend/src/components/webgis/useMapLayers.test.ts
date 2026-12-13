import { describe, it, expect, vi } from 'vitest'
import { useMapLayers } from './useMapLayers'
import type { MapLayerId } from '@/api/gis'
import type { MapFeatureCollection } from '@/api/gis'
import type { MapLayerState, MapOverlayState } from './types'

const empty: MapFeatureCollection = { type: 'FeatureCollection', features: [] }

const states = (id: MapLayerId, data: MapFeatureCollection | null = empty): MapLayerState[] => [
  { id, label: id, visible: true, opacity: 1, data },
]

function fakeMap() {
  const source = { setData: vi.fn() }
  return {
    source,
    addSource: vi.fn(),
    addLayer: vi.fn(),
    getSource: vi.fn(() => source),
    removeLayer: vi.fn(),
    setPaintProperty: vi.fn(),
    setLayoutProperty: vi.fn(),
  }
}

/** Layer yang benar-benar dibuat; gagal keras bila tidak ada. */
function layerAt(map: ReturnType<typeof fakeMap>, id: string): any {
  const call = map.addLayer.mock.calls.find((item) => item[0].id === id)
  if (!call) throw new Error(`layer ${id} tidak dibuat`)
  return call[0]
}

describe('webgis/useMapLayers', () => {
  it('menambahkan id fitur stabil dan layer klaster + angka', () => {
    const map = fakeMap()
    useMapLayers(map as never).sync(states('plant_geotag'))
    expect(map.addSource).toHaveBeenCalledWith(
      'plant_geotag-src',
      expect.objectContaining({ promoteId: 'name' }),
    )
    const ids = map.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toEqual(
      expect.arrayContaining(['plant_geotag-circle', 'plant_geotag-cluster', 'plant_geotag-cluster-count']),
    )
    const cluster = layerAt(map, 'plant_geotag-cluster')
    expect(cluster.filter).toEqual(['==', ['get', 'cluster'], true])
    const count = layerAt(map, 'plant_geotag-cluster-count')
    expect(count.layout['text-field']).toEqual(['to-string', ['get', 'point_count']])
    expect(count.layout['text-font']).toEqual(['Open Sans Semibold'])
  })

  it('waypoint memakai satu aksen, radius 9, dan huruf tipe', () => {
    const map = fakeMap()
    useMapLayers(map as never).sync(states('waypoint'))
    const circle = layerAt(map, 'waypoint-circle')
    expect(circle.paint['circle-radius']).toBe(9)
    expect(circle.paint['circle-color']).toBe('#7c3aed')
    const label = layerAt(map, 'waypoint-label')
    expect(label.filter).toEqual(['!=', ['get', 'cluster'], true])
    expect(JSON.stringify(label.layout['text-field'])).toContain('Start')
    expect(JSON.stringify(label.layout['text-field'])).toContain('S')
  })

  it('menyembunyikan semua sub-layer saat layer dimatikan', () => {
    const map = fakeMap()
    const sync = useMapLayers(map as never)
    sync.sync(states('plant_geotag'))
    sync.sync(states('plant_geotag').map((state) => ({ ...state, visible: false })))
    expect(map.setLayoutProperty).toHaveBeenCalledWith(
      'plant_geotag-cluster-count',
      'visibility',
      'none',
    )
    expect(map.setLayoutProperty).toHaveBeenCalledWith('plant_geotag-circle', 'visibility', 'none')
  })

  it('pratinjau menambah source/layer amber lalu mengosongkannya', () => {
    const map = fakeMap()
    const sync = useMapLayers(map as never)
    sync.syncPreview(empty)
    expect(map.addSource).toHaveBeenCalledWith(
      'preview-src',
      expect.objectContaining({ type: 'geojson' }),
    )
    const ids = map.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toEqual(expect.arrayContaining(['preview-fill', 'preview-line']))

    map.source.setData.mockClear()
    sync.syncPreview(null)
    expect(map.source.setData).toHaveBeenCalledWith(empty)
    expect(map.setLayoutProperty).toHaveBeenCalledWith('preview-fill', 'visibility', 'none')
  })

  it('garis poligon ikut menyorot hover dan seleksi', () => {
    const map = fakeMap()
    useMapLayers(map as never).sync(states('farm_plot'))
    const outline = layerAt(map, 'farm_plot-outline')
    expect(JSON.stringify(outline.paint['line-width'])).toContain('feature-state')
    expect(JSON.stringify(outline.paint['line-color'])).toContain('feature-state')
  })
})

const overlay = (over: Partial<MapOverlayState> = {}): MapOverlayState => ({
  id: 'surveyor',
  kind: 'surveyor',
  data: empty,
  ...over,
})

describe('webgis/useMapLayers overlays', () => {
  it('membuat layer surveyor dan label', () => {
    const map = fakeMap()
    useMapLayers(map as never).syncOverlays([overlay()])
    expect(map.addSource).toHaveBeenCalledWith(
      'overlay-surveyor-src',
      expect.objectContaining({ type: 'geojson', data: empty }),
    )
    const ids = map.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toEqual(expect.arrayContaining(['overlay-surveyor-circle', 'overlay-surveyor-label']))
    const circle = layerAt(map, 'overlay-surveyor-circle')
    expect(JSON.stringify(circle.paint['circle-color'])).toContain('status_online')
    expect(JSON.stringify(circle.paint['circle-radius'])).toContain('selected')
    const label = layerAt(map, 'overlay-surveyor-label')
    expect(label.layout['text-offset']).toEqual([0, -1.6])
    expect(label.layout['text-anchor']).toBe('bottom')
  })

  it('membuat casing dan garis rute', () => {
    const map = fakeMap()
    useMapLayers(map as never).syncOverlays([overlay({ id: 'rute', kind: 'route' })])
    const ids = map.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toEqual(expect.arrayContaining(['overlay-rute-casing', 'overlay-rute-line']))
    expect(layerAt(map, 'overlay-rute-line').paint['line-color']).toBe('#2563eb')
  })

  it('memperbarui data lewat setData tanpa membuat source baru', () => {
    const map = fakeMap()
    const sync = useMapLayers(map as never)
    sync.syncOverlays([overlay()])
    const next = { type: 'FeatureCollection', features: [] } as MapFeatureCollection
    sync.syncOverlays([overlay({ data: next })])
    expect(map.addSource).toHaveBeenCalledTimes(1)
    expect(map.source.setData).toHaveBeenCalledWith(next)
  })

  it('dataLayerIds tidak memuat layer overlay', () => {
    const map = fakeMap()
    const sync = useMapLayers(map as never)
    sync.sync(states('farm'))
    sync.syncOverlays([overlay()])
    expect(sync.dataLayerIds()).toEqual(expect.arrayContaining(['farm-fill', 'farm-outline']))
    expect(sync.dataLayerIds().some((id) => id.startsWith('overlay-'))).toBe(false)
  })

  it('membuat ulang overlay setelah reset', () => {
    const map = fakeMap()
    const sync = useMapLayers(map as never)
    sync.syncOverlays([overlay()])
    sync.reset()
    sync.syncOverlays([overlay()])
    expect(map.addLayer).toHaveBeenCalledWith(
      expect.objectContaining({ id: 'overlay-surveyor-circle' }),
    )
  })

  it('membuat overlay marker lokasi pengguna', () => {
    const map = fakeMap()
    useMapLayers(map as never).syncOverlays([overlay({ id: 'lokasi-saya', kind: 'marker' })])
    const ids = map.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toEqual(
      expect.arrayContaining(['overlay-lokasi-saya-halo', 'overlay-lokasi-saya-circle']),
    )
  })

  it('membuat overlay pengukuran: fill, garis, titik, dan label nomor', () => {
    const map = fakeMap()
    useMapLayers(map as never).syncOverlays([overlay({ id: 'measure', kind: 'measure' })])
    const ids = map.addLayer.mock.calls.map((call) => call[0].id)
    expect(ids).toEqual(
      expect.arrayContaining([
        'overlay-measure-fill',
        'overlay-measure-line',
        'overlay-measure-point',
        'overlay-measure-label',
      ]),
    )
    // Filter memisahkan geometri agar poligon tidak digambar sebagai garis.
    expect(layerAt(map, 'overlay-measure-fill').filter).toEqual([
      '==',
      ['geometry-type'],
      'Polygon',
    ])
    expect(layerAt(map, 'overlay-measure-line').filter).toEqual([
      '==',
      ['geometry-type'],
      'LineString',
    ])
    const label = layerAt(map, 'overlay-measure-label')
    expect(label.layout['text-field']).toEqual(['to-string', ['get', 'index']])
  })
})
