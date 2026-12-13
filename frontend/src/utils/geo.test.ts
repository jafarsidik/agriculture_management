import { describe, it, expect } from 'vitest'
import {
  haversineMeters,
  pathLengthMeters,
  polygonAreaHa,
  bboxOf,
  unionBboxes,
  roundBbox,
} from './geo'

describe('utils/geo', () => {
  it('haversine ≈ 111 km untuk 1 derajat lintang', () => {
    expect(haversineMeters([0, 0], [0, 1])).toBeGreaterThan(110_000)
    expect(haversineMeters([0, 0], [0, 1])).toBeLessThan(112_000)
    expect(haversineMeters([100, 0], [100, 0])).toBe(0)
  })

  it('panjang jalur adalah jumlah segmen', () => {
    const meters = pathLengthMeters([
      [0, 0],
      [0, 1],
      [0, 2],
    ])
    expect(meters).toBeGreaterThan(220_000)
    expect(meters).toBeLessThan(224_000)
  })

  it('luas poligon ≈ 1 derajat persegi di ekuator (~12.300 km2)', () => {
    const ha = polygonAreaHa([
      [0, 0],
      [1, 0],
      [1, 1],
      [0, 1],
    ])
    expect(ha / 100).toBeGreaterThan(12_000)
    expect(ha / 100).toBeLessThan(12_700)
  })

  it('bboxOf menghitung batas, unionBboxes menggabungkan', () => {
    expect(
      bboxOf([
        [100, -3],
        [101, -2],
        [99.5, -2.5],
      ]),
    ).toEqual([99.5, -3, 101, -2])
    expect(
      unionBboxes([
        [0, 0, 1, 1],
        [2, -1, 3, 0],
      ]),
    ).toEqual([0, -1, 3, 1])
    expect(unionBboxes([])).toBeNull()
  })

  it('roundBbox membulatkan sesuai digit', () => {
    expect(roundBbox([99.123456, -3.987654, 101.5, -2.0], 3)).toEqual([
      99.123, -3.988, 101.5, -2,
    ])
  })
})
