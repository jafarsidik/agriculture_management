import { describe, it, expect } from 'vitest'
import { useMeasure } from './useMeasure'

describe('webgis/useMeasure', () => {
  it('jarak = panjang jalur, luas = poligon (3+ titik)', () => {
    const m = useMeasure()
    m.toggle()
    expect(m.active.value).toBe(true)
    m.addPoint([0, 0])
    m.addPoint([0, 1])
    expect(m.result.value?.type).toBe('distance')
    expect(m.result.value?.distance_m).toBeGreaterThan(110_000)
    m.addPoint([1, 1])
    expect(m.result.value?.type).toBe('area')
    // Segitiga (0,0)-(0,1)-(1,1) ≈ setengah bujur sangkar 1° ≈ 618.000 ha.
    expect(m.result.value?.area_ha).toBeGreaterThan(500_000)
    expect(m.result.value?.area_ha).toBeLessThan(800_000)
    // Keliling poligon tertutup (0,0)-(0,1)-(1,1): ±111+111+157 km.
    expect(m.result.value?.perimeter_m).toBeGreaterThan(300_000)
    expect(m.result.value?.perimeter_m).toBeLessThan(450_000)
  })

  it('clear mengosongkan titik dan hasil', () => {
    const m = useMeasure()
    m.addPoint([0, 0])
    m.addPoint([0, 1])
    m.clear()
    expect(m.points.value).toEqual([])
    expect(m.result.value).toBeNull()
    expect(m.active.value).toBe(false)
  })
})