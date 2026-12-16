import { describe, it, expect } from 'vitest'
import { can, roleSummary } from './roles'
import type { Capability } from './roles'

describe('api/roles', () => {
  it('AG Field Officer bisa menulis, tapi tidak review/admin', () => {
    expect(can(['AG Field Officer'], 'canWrite')).toBe(true)
    expect(can(['AG Field Officer'], 'canReview')).toBe(false)
    expect(can(['AG Field Officer'], 'canAdmin')).toBe(false)
  })

  it('AG Manager punya semua kemampuan', () => {
    const caps: Capability[] = ['canWrite', 'canReview', 'canAdmin']
    expect(caps.every((cap) => can(['AG Manager'], cap))).toBe(true)
  })

  it('role tak dikenal diperlakukan read-only', () => {
    expect(can(['Role Aneh'], 'canWrite')).toBe(false)
    expect(can([], 'canWrite')).toBe(false)
  })

  it('roleSummary menyederhanakan peran tunggal', () => {
    expect(roleSummary(['AG Manager'])).toBe('AG Manager')
    expect(roleSummary(['Management'])).toBe('Management')
  })

  it('roleSummary memilih peran berprioritas tertinggi + sisanya', () => {
    expect(roleSummary(['AG Field Officer', 'AG Manager'])).toBe('AG Manager +1 lainnya')
    expect(roleSummary(['AG Field Officer', 'Management'])).toBe('AG Field Officer +1 lainnya')
  })

  it('roleSummary mengabaikan role Frappe tak dikenal', () => {
    expect(roleSummary(['Report User', 'Script Manager'])).toBe('Pengguna')
    expect(roleSummary(['AG Field Officer', 'Report User'])).toBe('AG Field Officer')
  })

  it('roleSummary menangani daftar kosong', () => {
    expect(roleSummary([])).toBe('Tanpa role')
  })

  it('System Manager (role admin Frappe bawaan) diperlakukan admin penuh', () => {
    expect(can(['System Manager'], 'canAdmin')).toBe(true)
    expect(can(['System Manager'], 'canWrite')).toBe(true)
    expect(roleSummary(['System Manager', 'Report User', 'Script Manager'])).toBe('System Manager')
  })

  it('role GIS dipetakan sesuai spec (Tahap 4)', () => {
    expect(can(['GIS Administrator'], 'canWrite')).toBe(true)
    expect(can(['GIS Administrator'], 'canReview')).toBe(true)
    expect(can(['GIS Analyst'], 'canWrite')).toBe(true)
    expect(can(['GIS Analyst'], 'canReview')).toBe(false)
    expect(can(['Project Manager'], 'canReview')).toBe(true)
    expect(can(['Project Manager'], 'canWrite')).toBe(false)
    expect(can(['Supervisor'], 'canReview')).toBe(true)
    expect(can(['Management'], 'canWrite')).toBe(false)
    expect(can(['Management'], 'canReview')).toBe(false)
  })

  it('roleSummary mengenali role GIS', () => {
    expect(roleSummary(['GIS Analyst'])).toBe('GIS Analyst')
    expect(roleSummary(['Management', 'GIS Administrator'])).toBe('GIS Administrator +1 lainnya')
  })
})
