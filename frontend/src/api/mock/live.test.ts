import { describe, it, expect } from 'vitest'
import { simulateLiveTick } from './live'
import type { SurveyorLive } from '../monitoring'

const base: SurveyorLive[] = [
  {
    surveyor: 'SRV-001',
    nama: 'Andi',
    posisi: [114.6, -2.9],
    kecepatan: 0,
    status_online: true,
    waktu: '2026-11-20 09:00:00',
  },
  {
    surveyor: 'SRV-002',
    nama: 'Budi',
    posisi: [109.3, -0.1],
    kecepatan: 0,
    status_online: false,
    waktu: '2026-11-19 16:00:00',
  },
]

describe('mock/live', () => {
  it('menggerakkan surveyor online saja', () => {
    const next = simulateLiveTick(base, 1, '2026-11-20T10:00:00Z')
    expect(next[0].posisi).not.toEqual(base[0].posisi)
    expect(next[1].posisi).toEqual(base[1].posisi)
    expect(next[0].waktu).toBe('2026-11-20T10:00:00Z')
    expect(next[1].waktu).toBe(base[1].waktu)
  })

  it('kecepatan berada di rentang 3–19 km/jam', () => {
    for (let tick = 0; tick < 12; tick++) {
      const next = simulateLiveTick(base, tick, '2026-11-20T10:00:00Z')
      expect(next[0].kecepatan).toBeGreaterThanOrEqual(3)
      expect(next[0].kecepatan).toBeLessThanOrEqual(19)
    }
  })

  it('deterministik dan tidak memutasi input', () => {
    const snapshot = JSON.parse(JSON.stringify(base))
    expect(simulateLiveTick(base, 3, '2026-11-20T10:00:00Z')).toEqual(
      simulateLiveTick(base, 3, '2026-11-20T10:00:00Z'),
    )
    expect(base).toEqual(snapshot)
  })
})
