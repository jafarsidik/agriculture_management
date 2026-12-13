import { describe, it, expect } from 'vitest'
import { parseBoundaryGeoJSON, collectionBbox, collectionStats } from './geojson'

const polygon = {
  type: 'Polygon',
  coordinates: [[[100, -2], [101, -2], [101, -1], [100, -1], [100, -2]]],
}

describe('utils/geojson', () => {
  it('menerima FeatureCollection dan menghitung bbox', () => {
    const fc = parseBoundaryGeoJSON(
      JSON.stringify({
        type: 'FeatureCollection',
        features: [{ type: 'Feature', properties: { nama: 'A' }, geometry: polygon }],
      }),
    )
    expect(fc.type).toBe('FeatureCollection')
    expect(fc.features).toHaveLength(1)
    expect(fc.features[0].properties).toEqual({ nama: 'A' })
    expect(collectionBbox(fc)).toEqual([100, -2, 101, -1])
  })

  it('membungkus Feature dan geometri telanjang menjadi FeatureCollection', () => {
    const feature = parseBoundaryGeoJSON(
      JSON.stringify({ type: 'Feature', properties: {}, geometry: polygon }),
    )
    expect(feature.features).toHaveLength(1)

    const geometry = parseBoundaryGeoJSON(JSON.stringify(polygon))
    expect(geometry.features).toHaveLength(1)
    expect(geometry.features[0].properties).toEqual({})
  })

  it('mendukung MultiPolygon', () => {
    const fc = parseBoundaryGeoJSON(
      JSON.stringify({
        type: 'FeatureCollection',
        features: [
          {
            type: 'Feature',
            properties: {},
            geometry: {
              type: 'MultiPolygon',
              coordinates: [
                [polygon.coordinates[0]],
                [[[110, -4], [111, -4], [111, -3], [110, -3], [110, -4]]],
              ],
            },
          },
        ],
      }),
    )
    expect(collectionBbox(fc)).toEqual([100, -4, 111, -1])
  })

  it('menolak JSON rusak, geometri non-poligon, dan koordinat di luar rentang', () => {
    expect(() => parseBoundaryGeoJSON('bukan json')).toThrow(/JSON/i)
    expect(() =>
      parseBoundaryGeoJSON(
        JSON.stringify({
          type: 'Feature',
          properties: {},
          geometry: { type: 'Point', coordinates: [100, -2] },
        }),
      ),
    ).toThrow(/Polygon/i)
    expect(() =>
      parseBoundaryGeoJSON(
        JSON.stringify({
          type: 'Feature',
          properties: {},
          geometry: { type: 'Polygon', coordinates: [[[200, -2], [201, -2], [201, -1]]] },
        }),
      ),
    ).toThrow(/rentang/i)
  })

  it('bbox null untuk koleksi kosong', () => {
    expect(collectionBbox({ type: 'FeatureCollection', features: [] })).toBeNull()
  })

  it('menolak FeatureCollection tanpa geometri', () => {
    expect(() =>
      parseBoundaryGeoJSON(JSON.stringify({ type: 'FeatureCollection', features: [] })),
    ).toThrow(/geometri/i)
  })

  it('collectionStats menghitung fitur dan luas poligon', () => {
    const fc = {
      type: 'FeatureCollection' as const,
      features: [
        { type: 'Feature' as const, properties: {}, geometry: polygon as never },
        {
          type: 'Feature' as const,
          properties: {},
          geometry: { type: 'Point' as const, coordinates: [100, -2] as [number, number] },
        },
      ],
    }
    const stats = collectionStats(fc)
    expect(stats.count).toBe(2)
    // ~1 derajat persegi di ekuator ≈ 12.300 km².
    expect(stats.areaHa).toBeGreaterThan(1_000_000)
    expect(stats.areaHa).toBeLessThan(1_500_000)
  })

  it('collectionStats area 0 untuk koleksi titik', () => {
    const stats = collectionStats({
      type: 'FeatureCollection',
      features: [
        { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [100, -2] } },
      ],
    })
    expect(stats).toEqual({ count: 1, areaHa: 0 })
  })
})
