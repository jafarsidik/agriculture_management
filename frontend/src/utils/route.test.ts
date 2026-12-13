import { describe, it, expect } from 'vitest'
import type { MapFeatureCollection } from '@/api/gis'
import { lineCoordinates, pointCollection } from './route'

const collection = (geometry: unknown): MapFeatureCollection =>
  ({
    type: 'FeatureCollection',
    features: [{ type: 'Feature', properties: {}, geometry }],
  }) as MapFeatureCollection

describe('utils/route', () => {
  it('extracts LineString coordinates', () => {
    const route = collection({
      type: 'LineString',
      coordinates: [
        [114.0, -3.0],
        [114.1, -2.95],
      ],
    })
    expect(lineCoordinates(route)).toEqual([
      [114.0, -3.0],
      [114.1, -2.95],
    ])
  })

  it('returns empty for missing/non-line routes', () => {
    expect(lineCoordinates(null)).toEqual([])
    expect(lineCoordinates(collection({ type: 'Point', coordinates: [1, 2] }))).toEqual([])
  })

  it('builds a point collection for playback', () => {
    const withPoint = pointCollection([114.05, -2.95])
    expect(withPoint.features).toHaveLength(1)
    expect(pointCollection(null).features).toHaveLength(0)
  })
})