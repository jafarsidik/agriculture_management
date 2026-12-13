import { describe, it, expect } from 'vitest'
import type { MapFeature } from '@/api/gis'
import {
  pointInRing,
  featureContainsPoint,
  featureCentroid,
  featuresContaining,
  featuresWithin,
  featureName,
} from './spatial'

const square: [number, number][] = [
  [100, -2],
  [101, -2],
  [101, -1],
  [100, -1],
  [100, -2],
]

function polygon(name: string, coordinates: number[][][]): MapFeature {
  return {
    type: 'Feature',
    properties: { name },
    geometry: { type: 'Polygon', coordinates },
  }
}

function point(name: string, coordinates: [number, number]): MapFeature {
  return {
    type: 'Feature',
    properties: { name },
    geometry: { type: 'Point', coordinates },
  }
}

describe('utils/spatial', () => {
  it('pointInRing mendeteksi dalam/luar (termasuk tepi)', () => {
    expect(pointInRing([100.5, -1.5], square)).toBe(true)
    expect(pointInRing([99, -1.5], square)).toBe(false)
    expect(pointInRing([100.5, -3], square)).toBe(false)
  })

  it('pointInRing pada ring kosong tidak pernah dalam', () => {
    expect(pointInRing([0, 0], [])).toBe(false)
  })

  it('featureContainsPoint untuk Polygon dan MultiPolygon', () => {
    const poly = polygon('B-1', [square])
    expect(featureContainsPoint(poly, [100.5, -1.5])).toBe(true)
    expect(featureContainsPoint(poly, [110, 0])).toBe(false)

    const multi: MapFeature = {
      type: 'Feature',
      properties: { name: 'M-1' },
      geometry: {
        type: 'MultiPolygon',
        coordinates: [[square], [[[110, -4], [111, -4], [111, -3], [110, -3], [110, -4]]]],
      },
    }
    expect(featureContainsPoint(multi, [110.5, -3.5])).toBe(true)
  })

  it('featureContainsPoint untuk Point hanya cocok bila identik', () => {
    expect(featureContainsPoint(point('T-1', [100.5, -1.5]), [100.5, -1.5])).toBe(true)
    expect(featureContainsPoint(point('T-1', [100.5, -1.5]), [100.6, -1.5])).toBe(false)
  })

  it('featureCentroid mengembalikan titik atau pusat ring', () => {
    expect(featureCentroid(point('T-1', [100, -2]))).toEqual([100, -2])
    expect(featureCentroid(polygon('B-1', [square]))).toEqual([100.4, -1.6])
    expect(
      featureCentroid({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [[1, 1], [2, 2]] } }),
    ).toBeNull()
  })

  it('featuresContaining menyaring fitur yang memuat titik', () => {
    const features = [polygon('B-1', [square]), polygon('B-2', [[[110, -4], [111, -4], [111, -3], [110, -3], [110, -4]]])]
    const hits = featuresContaining(features, [100.5, -1.5])
    expect(hits.map(featureName)).toEqual(['B-1'])
  })

  it('featuresWithin menyortir menurut jarak dan menghormati radius', () => {
    const center: [number, number] = [100, -2]
    const features = [
      point('dekat', [100.001, -2]),
      point('sedang', [100.01, -2]),
      point('jauh', [100.5, -2]),
    ]
    const hits = featuresWithin(features, center, 2000)
    expect(hits.map((h) => featureName(h.feature))).toEqual(['dekat', 'sedang'])
    expect(hits[0].distanceMeters).toBeLessThan(hits[1].distanceMeters)
  })

  it('featureName memakai kode bila name kosong', () => {
    const feature: MapFeature = {
      type: 'Feature',
      properties: { kode: 'BLK-9' },
      geometry: { type: 'Point', coordinates: [0, 0] },
    }
    expect(featureName(feature)).toBe('BLK-9')
  })
})
