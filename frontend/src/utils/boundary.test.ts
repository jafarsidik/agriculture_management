import { describe, it, expect } from 'vitest'
import { ringFromGeometry, toPolygon } from './boundary'

describe('utils/boundary', () => {
  it('needs at least 3 points to build a polygon', () => {
    expect(toPolygon([[114, -3], [114.1, -3]])).toBeNull()
  })

  it('closes the ring', () => {
    const polygon = toPolygon([
      [114, -3],
      [114.1, -3],
      [114.1, -2.9],
    ])
    expect(polygon?.coordinates[0]).toHaveLength(4)
    expect(polygon?.coordinates[0][0]).toEqual([114, -3])
    expect(polygon?.coordinates[0][3]).toEqual([114, -3])
  })

  it('ringFromGeometry strips the closing point', () => {
    const ring = ringFromGeometry({
      type: 'Polygon',
      coordinates: [[[114, -3], [114.1, -3], [114.1, -2.9], [114, -3]]],
    })
    expect(ring).toHaveLength(3)
  })

  it('ringFromGeometry ignores non-polygon geometry', () => {
    expect(ringFromGeometry({ type: 'Point', coordinates: [1, 2] })).toEqual([])
  })
})