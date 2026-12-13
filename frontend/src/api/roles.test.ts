import { describe, it, expect } from 'vitest'
import { can, menuForRoles, roleSummary } from './roles'
import type { Capability } from './roles'

describe('api/roles', () => {
  it('Konsultan tidak punya kemampuan menulis', () => {
    expect(can(['Konsultan'], 'canWrite')).toBe(false)
    expect(can(['Konsultan'], 'canReview')).toBe(false)
  })

  it('Admin bisa menulis & review, tapi bukan admin', () => {
    expect(can(['Admin'], 'canWrite')).toBe(true)
    expect(can(['Admin'], 'canReview')).toBe(true)
    expect(can(['Admin'], 'canAdmin')).toBe(false)
  })

  it('Surveyor bisa menulis, tapi tidak review/admin', () => {
    expect(can(['Surveyor'], 'canWrite')).toBe(true)
    expect(can(['Surveyor'], 'canReview')).toBe(false)
    expect(can(['Surveyor'], 'canAdmin')).toBe(false)
  })

  it('Master Admin punya semua kemampuan', () => {
    const caps: Capability[] = ['canWrite', 'canReview', 'canAdmin']
    expect(caps.every((cap) => can(['Master Admin'], cap))).toBe(true)
  })

  it('role tak dikenal diperlakukan read-only', () => {
    expect(can(['Role Aneh'], 'canWrite')).toBe(false)
    expect(can([], 'canWrite')).toBe(false)
  })

  it('menu tidak lagi memuat halaman yang dihapus', () => {
    const labels = menuForRoles(['Master Admin']).map((m) => m.label)
    expect(labels).not.toContain('Pengguna')
    expect(labels).not.toContain('Admin Logs')
    expect(labels).not.toContain('Visitor Logs')
    expect(labels).not.toContain('Lisensi')
    expect(labels).toContain('Ticketing')
  })

  it('Konsultan tetap melihat menu baca-saja', () => {
    const labels = menuForRoles(['Konsultan']).map((m) => m.label)
    expect(labels).toContain('Dashboard')
    expect(labels).toContain('Share WebGIS')
  })

  it('roleSummary menyederhanakan peran tunggal', () => {
    expect(roleSummary(['Konsultan'])).toBe('Konsultan')
    expect(roleSummary(['Admin'])).toBe('Admin')
  })

  it('roleSummary memilih peran berprioritas tertinggi + sisanya', () => {
    expect(roleSummary(['Surveyor', 'Admin', 'Master Admin'])).toBe('Master Admin +2 lainnya')
    expect(roleSummary(['Admin', 'Surveyor'])).toBe('Admin +1 lainnya')
  })

  it('roleSummary mengabaikan role Frappe tak dikenal', () => {
    expect(roleSummary(['Report User', 'Script Manager'])).toBe('Pengguna')
    expect(roleSummary(['Admin', 'Report User'])).toBe('Admin')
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
