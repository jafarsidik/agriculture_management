import { describe, it, expect } from 'vitest'
import { makeSurveyorRoute, makeSurveyorSessions } from './monitoring'

describe('mock/fixtures/monitoring', () => {
  it('rute deterministik dan memakai LineString', () => {
    const a = makeSurveyorRoute('SRV-001', '2026-11-20')
    const b = makeSurveyorRoute('SRV-001', '2026-11-20')
    expect(a).toEqual(b)
    expect(a.geojson.features[0].geometry.type).toBe('LineString')
    expect((a.geojson.features[0].geometry as { coordinates: unknown[] }).coordinates.length)
      .toBeGreaterThan(1)
  })

  it('rute berbeda untuk tanggal berbeda', () => {
    expect(makeSurveyorRoute('SRV-001', '2026-11-20')).not.toEqual(
      makeSurveyorRoute('SRV-001', '2026-11-19'),
    )
  })

  it('ringkasan rute konsisten dengan sesi pada tanggal itu', () => {
    const route = makeSurveyorRoute('SRV-001', '2026-11-20')
    const sessions = makeSurveyorSessions({
      surveyor: 'SRV-001',
      dari: '2026-11-20',
      sampai: '2026-11-20',
    })
    expect(route.ringkasan.jumlah_titik).toBe(
      sessions.sesi.reduce((total, item) => total + item.jumlah_titik, 0),
    )
    expect(route.ringkasan.jarak_km).toBeCloseTo(
      sessions.sesi.reduce((total, item) => total + item.jarak_km, 0),
      1,
    )
  })

  it('surveyor Libur tidak punya rute/sesi', () => {
    const route = makeSurveyorRoute('SRV-004', '2026-11-20')
    expect(route.geojson.features).toEqual([])
    expect(route.ringkasan.jumlah_titik).toBe(0)
    const sessions = makeSurveyorSessions({
      surveyor: 'SRV-004',
      dari: '2026-11-14',
      sampai: '2026-11-20',
    })
    expect(sessions.sesi).toEqual([])
    expect(sessions.cakupan).toHaveLength(7)
    expect(sessions.cakupan.every((row) => row.sesi === 0)).toBe(true)
  })

  it('sesi menghormati rentang dan cakupan memuat semua tanggal', () => {
    const result = makeSurveyorSessions({
      surveyor: 'SRV-001',
      dari: '2026-11-14',
      sampai: '2026-11-20',
    })
    expect(result.cakupan.map((row) => row.tanggal)).toEqual([
      '2026-11-14', '2026-11-15', '2026-11-16', '2026-11-17',
      '2026-11-18', '2026-11-19', '2026-11-20',
    ])
    expect(result.sesi.every((row) => row.tanggal >= '2026-11-14' && row.tanggal <= '2026-11-20'))
      .toBe(true)
    const starts = result.sesi.map((row) => row.mulai)
    expect(starts).toEqual([...starts].sort().reverse())
  })

  it('menolak surveyor/tanggal/rentang tidak valid', () => {
    expect(() => makeSurveyorRoute('TIDAK-ADA', '2026-11-20')).toThrow(/surveyor/i)
    expect(() => makeSurveyorRoute('SRV-001', '2026-02-31')).toThrow(/tanggal/i)
    expect(() =>
      makeSurveyorSessions({ surveyor: 'SRV-001', dari: '2026-11-20', sampai: '2026-11-14' }),
    ).toThrow(/rentang/i)
    expect(() =>
      makeSurveyorSessions({ surveyor: 'SRV-001', dari: '2026-01-01', sampai: '2026-03-01' }),
    ).toThrow(/31/i)
  })
})
