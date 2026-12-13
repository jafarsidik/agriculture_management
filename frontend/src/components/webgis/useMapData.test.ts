import { describe, it, expect, vi, beforeEach } from 'vitest'
import { isReactive } from 'vue'

interface Call {
  layer: string
  resolve: (v: unknown) => void
  aborted: boolean
}

const api = vi.hoisted(() => {
  const calls: Call[] = []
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
  return { calls, getFeatures }
})

vi.mock('@/api/gis', () => ({ getFeatures: api.getFeatures }))

import { useMapData } from './useMapData'

const collection = { type: 'FeatureCollection', features: [] }

describe('webgis/useMapData', () => {
  beforeEach(() => {
    api.calls.length = 0
  })

  it('memuat layer terlihat dan menyimpan data', async () => {
    const data = useMapData()
    const p = data.load([99, -3, 101, -2], 11)
    expect(api.calls.map((c) => c.layer)).toEqual(['blok', 'tanaman'])
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(data.layers.value.find((l) => l.id === 'blok')?.data).toEqual(collection)
  })

  it('load kedua membatalkan request lama (abort)', async () => {
    const data = useMapData()
    const p1 = data.load([99, -3, 101, -2], 11)
    const p2 = data.load([100, -2, 102, -1], 11)
    expect(api.calls.filter((c) => c.layer === 'blok')[0].aborted).toBe(true)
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

  it('setSk menyusun filter parent per layer', async () => {
    const data = useMapData()
    data.setSk('SK-1')
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(api.getFeatures).toHaveBeenCalledWith(
      expect.objectContaining({ layer: 'petak', filters: [['blok', 'like', 'SK-1%']] }),
    )
  })

  it('setVisible(false) tidak memuat dan mengosongkan data layer itu', async () => {
    const data = useMapData()
    data.setVisible('blok', false)
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(api.calls.map((c) => c.layer)).toEqual(['tanaman'])
    expect(data.layers.value.find((l) => l.id === 'blok')?.data).toBeNull()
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
    expect(data.layers.value.find((l) => l.id === 'blok')?.data).toEqual(cached)

    const p1 = data.load(bboxB, 11)
    const pending = [...api.calls].slice(-2)
    const p2 = data.load(bboxA, 11)

    expect(pending.every((c) => c.aborted)).toBe(true)
    pending.forEach((c) => c.resolve(stale))
    await Promise.all([p1, p2])

    const blok = data.layers.value.find((l) => l.id === 'blok')?.data
    expect(blok).toEqual(cached)
    expect(isReactive(blok)).toBe(false)
  })

  it('reload membersihkan cache dan memuat ulang tampilan terakhir', async () => {
    const data = useMapData()
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    const before = api.calls.length

    const p2 = data.reload()
    expect(api.calls.length).toBeGreaterThan(before)
    expect(api.calls.at(-1)?.layer).toBe('tanaman')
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
          properties: { name: 'B-1' },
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

    expect(data.layerBbox('blok')).toEqual([100, -2, 101, -1])
    const stats = data.layerStats('blok')
    expect(stats?.count).toBe(1)
    expect(stats?.areaHa).toBeGreaterThan(0)
  })

  it('layerBbox/layerStats null sebelum ada data', () => {
    const data = useMapData()
    expect(data.layerBbox('blok')).toBeNull()
    expect(data.layerStats('blok')).toBeNull()
  })

  it('setSkScope memakai filter in dan mengosongkan saat cakupan kosong', async () => {
    const data = useMapData()
    data.setSkScope(['SK-1', 'SK-2'])
    const p = data.load([99, -3, 101, -2], 11)
    api.calls.forEach((c) => c.resolve(collection))
    await p
    expect(api.getFeatures).toHaveBeenCalledWith(
      expect.objectContaining({
        layer: 'blok',
        filters: [['sk_rehab_das', 'in', ['SK-1', 'SK-2']]],
      }),
    )
    expect(data.layers.value.find((l) => l.id === 'blok')?.data).toBeTruthy()

    api.calls.length = 0
    data.setSkScope([])
    await data.load([99, -3, 101, -2], 11)
    expect(api.calls).toHaveLength(0)
    expect(data.layers.value.find((l) => l.id === 'blok')?.data).toBeNull()
  })
})
