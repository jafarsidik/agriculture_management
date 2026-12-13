import { describe, it, expect, vi, beforeEach } from 'vitest'
import { isReactive } from 'vue'

interface Call {
  layer: string
  resolve: (v: unknown) => void
  aborted: boolean
}

const api = vi.hoisted(() => {
  const calls: Call[] = []
  const devices = [
    {
      device_id: 'DEV-1',
      surveyor: 'SRV-1',
      status: 'approved',
      latitude: -2.95,
      longitude: 114.05,
      last_seen: '2026-12-01 10:00:00',
    },
    {
      device_id: 'DEV-2',
      surveyor: null,
      status: 'pending',
      latitude: null,
      longitude: null,
      last_seen: '',
    },
  ]
  const getFeatures = vi.fn((query: { layer: string }) => {
    let resolve!: (v: unknown) => void
    const promise = new Promise((r) => (resolve = r))
    const entry: Call = { layer: query.layer, resolve, aborted: false }
    calls.push(entry)
    return {
      submit: () => promise,
      abort: () => {
        entry.aborted = true
      },
    }
  })
  const getDevices = vi.fn(() => ({
    submit: async () => devices,
    abort: () => {},
  }))
  return { calls, getFeatures, getDevices }
})

vi.mock('@/api/gis', () => ({ getFeatures: api.getFeatures, getDevices: api.getDevices }))

import { useMapData } from './useMapData'

const collection = { type: 'FeatureCollection', features: [] }

describe('webgis/useMapData', () => {
  beforeEach(() => {
    api.calls.length = 0
    api.getDevices.mockClear()
  })

  it('memuat layer terlihat dan menyimpan data', async () => {
    const data = useMapData()
    const p = data.load([99, -3, 101, -2], 11)
    expect(api.calls.map((c) => c.layer)).toEqual(['farm_plot', 'plant_geotag', 'farm_activity'])
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(data.layers.value.find((l) => l.id === 'farm_plot')?.data).toEqual(collection)
  })

  it('load kedua membatalkan request lama (abort)', async () => {
    const data = useMapData()
    const p1 = data.load([99, -3, 101, -2], 11)
    const p2 = data.load([100, -2, 102, -1], 11)
    expect(api.calls.filter((c) => c.layer === 'farm_plot')[0].aborted).toBe(true)
    api.calls.forEach((c) => c.resolve(collection))
    await Promise.all([p1, p2])
  })

  it('cache menghindari request ulang untuk bbox+zoom sama', async () => {
    const data = useMapData()
    const p1 = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p1
    const before = api.calls.length
    const p2 = data.load([99, -3, 101, -2], 11)
    await p2
    expect(api.calls.length).toBe(before)
  })

  it('setSk menyusun filter parent Farm pada Farm Plot', async () => {
    const data = useMapData()
    data.setSk('FARM-1')
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(api.getFeatures).toHaveBeenCalledWith(
      expect.objectContaining({ layer: 'farm_plot', filters: [['farm', '=', 'FARM-1']] }),
    )
  })

  it('setVisible(false) tidak memuat dan mengosongkan data layer itu', async () => {
    const data = useMapData()
    data.setVisible('farm_plot', false)
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(api.calls.map((c) => c.layer)).toEqual(['plant_geotag', 'farm_activity'])
    expect(data.layers.value.find((l) => l.id === 'farm_plot')?.data).toBeNull()
  })

  it('cache-hit membatalkan permintaan lama dan tidak ditimpa hasil basi', async () => {
    const data = useMapData()
    const bboxA: [number, number, number, number] = [99, -3, 101, -2]
    const bboxB: [number, number, number, number] = [100, -2, 102, -1]
    const cached = { type: 'FeatureCollection', features: [{ id: 'cache' }] }
    const stale = { type: 'FeatureCollection', features: [{ id: 'basi' }] }

    const p0 = data.load(bboxA, 11)
    api.calls.forEach((c) => c.resolve(cached))
    await p0

    const p1 = data.load(bboxB, 11)
    const pending = [...api.calls].slice(-3)
    const p2 = data.load(bboxA, 11)

    expect(pending.every((c) => c.aborted)).toBe(true)
    pending.forEach((c) => c.resolve(stale))
    await Promise.all([p1, p2])

    const plot = data.layers.value.find((l) => l.id === 'farm_plot')?.data
    expect(plot).toEqual(cached)
    expect(isReactive(plot)).toBe(false)
  })

  it('reload membersihkan cache dan memuat ulang tampilan terakhir', async () => {
    const data = useMapData()
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    const before = api.calls.length

    const p2 = data.reload()
    expect(api.calls.length).toBeGreaterThan(before)
    expect(api.calls.at(-1)?.layer).toBe('farm_activity')
    api.calls.slice(before).forEach((c) => c.resolve(collection))
    await p2
  })

  it('reload tanpa load sebelumnya tidak memanggil API', async () => {
    const data = useMapData()
    await data.reload()
    expect(api.calls).toHaveLength(0)
  })

  it('layerBbox/layerStats meringkas data layer yang termuat', async () => {
    const data = useMapData()
    const poly = {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: { name: 'P-1' },
          geometry: {
            type: 'Polygon',
            coordinates: [
              [
                [100, -2],
                [101, -2],
                [101, -1],
                [100, -1],
                [100, -2],
              ],
            ],
          },
        },
      ],
    }
    const p = data.load([99, -3, 102, 0], 11)
    api.calls.forEach((c) => c.resolve(poly))
    await p

    expect(data.layerBbox('farm_plot')).toEqual([100, -2, 101, -1])
    const stats = data.layerStats('farm_plot')
    expect(stats?.count).toBe(1)
    expect(stats?.areaHa).toBeGreaterThan(0)
  })

  it('layerBbox/layerStats null sebelum ada data', () => {
    const data = useMapData()
    expect(data.layerBbox('farm_plot')).toBeNull()
    expect(data.layerStats('farm_plot')).toBeNull()
  })

  it('setSkScope memakai filter in dan mengosongkan saat cakupan kosong', async () => {
    const data = useMapData()
    data.setSkScope(['FARM-1', 'FARM-2'])
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(api.getFeatures).toHaveBeenCalledWith(
      expect.objectContaining({
        layer: 'farm_plot',
        filters: [['farm', 'in', ['FARM-1', 'FARM-2']]],
      }),
    )
    expect(data.layers.value.find((l) => l.id === 'farm_plot')?.data).toBeTruthy()

    api.calls.length = 0
    data.setSkScope([])
    await data.load([99, -3, 101, -2], 11)
    expect(api.calls).toHaveLength(0)
    expect(data.layers.value.find((l) => l.id === 'farm_plot')?.data).toBeNull()
  })

  it('setDateRange menambahkan filter tanggal pada layer bertanggal', async () => {
    const data = useMapData()
    data.setDateRange('2026-01-01', '2026-12-31')
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p

    const activity = api.getFeatures.mock.calls
      .map((call) => call[0] as { layer: string; filters?: unknown[] })
      .find((query) => query.layer === 'farm_activity')
    expect(activity?.filters).toContainEqual(['activity_date', '>=', '2026-01-01'])
    expect(activity?.filters).toContainEqual([
      'activity_date',
      '<=',
      '2026-12-31 23:59:59',
    ])
  })

  it('layer Device memuat posisi perangkat dan melewati yang tanpa koordinat', async () => {
    const data = useMapData()
    data.setVisible('device', true)
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p

    expect(api.getDevices).toHaveBeenCalled()
    const dev = data.layers.value.find((l) => l.id === 'device')?.data as {
      features: Array<{ properties: Record<string, unknown>; geometry: { coordinates: number[] } }>
    }
    expect(dev.features).toHaveLength(1)
    expect(dev.features[0].properties.device_id).toBe('DEV-1')
    expect(dev.features[0].geometry.coordinates).toEqual([114.05, -2.95])
  })
})