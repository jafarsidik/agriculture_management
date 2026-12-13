import { describe, it, expect } from 'vitest'
import { clusterPoints } from './cluster'
import type { MapFeature } from './cluster'

// `grid` = helper lokal test: n titik merata dalam bbox lng/lat yang diberikan
function grid(count: number, west: number, south: number, east: number, north: number): MapFeature[] {
  const points: MapFeature[] = []
  for (let i = 0; i < count; i++) {
    const lng = west + ((east - west) * i) / count
    const lat = south + ((north - south) * ((i * 7919) % count)) / count
    points.push({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [lng, lat] },
      properties: {},
    })
  }
  return points
}

describe('clusterPoints', () => {
  it('mengklaster titik pada zoom rendah', () => {
    const pts = grid(2000, -98.5, 1.5, -97.5, 2.5)
    const fc = clusterPoints(pts, 6)
    expect(fc.type).toBe('FeatureCollection')
    expect(fc.features.length).toBeLessThan(pts.length)
    expect(fc.features.every((f) => f.properties.cluster === true)).toBe(true)
    expect(fc.features.reduce((sum, f) => sum + Number(f.properties.point_count), 0)).toBe(2000)
  })

  it('mengembalikan titik individual pada zoom tinggi', () => {
    const pts = grid(500, -98.5, 1.5, -97.5, 2.5)
    const fc = clusterPoints(pts, 15)
    expect(fc.features.length).toBe(500)
    expect(fc.features[0].properties.cluster).toBeUndefined()
  })

  it('mempertahankan jumlah titik pada zoom perbatasan', () => {
    const pts = grid(700, 114, -3, 115, -2)
    const fc = clusterPoints(pts, 11)
    expect(fc.features.reduce((sum, f) => sum + Number(f.properties.point_count), 0)).toBe(700)
  })
})
