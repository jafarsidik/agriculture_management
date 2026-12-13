import { describe, it, expect } from 'vitest'
import {
  makeEntitas,
  makeSkRehabDas,
  makeSkIppkh,
  makeBlok,
  makePetak,
  makeTanaman,
} from './das'

describe('fixtures/das', () => {
  it('deterministik untuk seed yang sama', () => {
    expect(makeTanaman('P1', 10)).toEqual(makeTanaman('P1', 10))
  })

  it('menghasilkan titik realistis di dalam bbox Indonesia', () => {
    const t = makeTanaman('P1', 1500)
    expect(t.length).toBe(1500)
    expect(t.every((f) => f.geometry.coordinates[0] > 90 && f.geometry.coordinates[0] < 141)).toBe(true)
    expect(t.every((f) => f.geometry.coordinates[1] > -12 && f.geometry.coordinates[1] < 7)).toBe(true)
  })

  it('memberi properti tanaman yang lengkap dan konsisten', () => {
    const t = makeTanaman('P1', 200)
    const kondisi = ['Baik', 'Tumbuh', 'Sedang', 'Mati']
    const validasi = ['Perlu Review', 'Disetujui', 'Ditolak']
    for (const f of t) {
      expect(f.properties.petak).toBe('P1')
      expect(String(f.properties.kode)).toMatch(/^TNM-/)
      expect(kondisi).toContain(f.properties.kondisi)
      expect(validasi).toContain(f.properties.status_validasi)
    }
  })

  it('sk rehab das punya rencana_progres', () => {
    const sk = makeSkRehabDas()
    expect(sk.length).toBeGreaterThanOrEqual(4)
    expect(sk.every((s) => Array.isArray(s.rencana_progres) && s.rencana_progres.length > 0)).toBe(true)
  })

  it('membuat entitas, SK IPPKH, blok dan petak dengan jumlah sesuai', () => {
    expect(makeEntitas().length).toBeGreaterThanOrEqual(2)
    expect(makeSkIppkh().length).toBeGreaterThanOrEqual(3)
    expect(makeBlok('SK-RKP-2026-001', 7).length).toBe(7)
    expect(makePetak('BLK-001', 5).length).toBe(5)
    expect(makeBlok('SK-RKP-2026-001', 3)[0].sk_rehab_das).toBe('SK-RKP-2026-001')
  })
})
