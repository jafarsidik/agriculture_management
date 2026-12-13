import { describe, it, expect } from 'vitest'
import { toDonutRows, toSCurveRows, formatPercent, DONUT_COLORS } from './chartData'

describe('dashboard/chartData', () => {
  it('memetakan doughnut dengan urutan tetap dan membuang nilai nol', () => {
    const rows = toDonutRows({
      p0: 12,
      p1: 0,
      p2: 3,
      sisa_kewajiban: 100,
      serah_terima: 0,
    })

    expect(rows).toEqual([
      { kategori: 'Disetujui', jumlah: 12 },
      { kategori: 'Ditolak', jumlah: 3 },
      { kategori: 'Sisa Kewajiban', jumlah: 100 },
    ])
    expect(DONUT_COLORS.Disetujui).toBe('#16a34a')
  })

  it('menormalkan nilai non-finite menjadi nol', () => {
    const rows = toDonutRows({
      p0: Number.NaN,
      p1: Number.POSITIVE_INFINITY,
      p2: 0,
      sisa_kewajiban: 0,
      serah_terima: 0,
    })
    expect(rows).toEqual([])
  })

  it('menyusun kurva S dan mengisi nilai yang hilang dengan nol', () => {
    const rows = toSCurveRows({
      periode: ['2026-06-30', '2026-12-31'],
      rencana: [100],
      realisasi: [50, 60],
    })

    expect(rows).toEqual([
      { periode: '2026-06-30', rencana: 100, realisasi: 50 },
      { periode: '2026-12-31', rencana: 0, realisasi: 60 },
    ])
  })

  it('memformat persen id-ID dan fallback non-finite', () => {
    expect(formatPercent(72)).toBe('72%')
    expect(formatPercent(Number.NaN)).toBe('-')
  })
})