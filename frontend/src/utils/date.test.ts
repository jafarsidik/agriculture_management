import { describe, it, expect } from 'vitest'
import { addDaysIso, isIsoDate, todayIso } from './date'

describe('utils/date', () => {
  it('todayIso memakai tanggal lokal', () => {
    expect(todayIso(new Date(2026, 10, 20, 23, 30))).toBe('2026-11-20')
  })

  it('addDaysIso melintasi bulan dan tahun', () => {
    expect(addDaysIso('2026-11-20', -6)).toBe('2026-11-14')
    expect(addDaysIso('2026-01-02', -3)).toBe('2025-12-30')
  })

  it('addDaysIso menolak tanggal tidak valid', () => {
    expect(() => addDaysIso('2026-02-31', 1)).toThrow(/tidak valid/i)
  })

  it('isIsoDate memeriksa format dan tanggal nyata', () => {
    expect(isIsoDate('2026-11-20')).toBe(true)
    expect(isIsoDate('2024-02-29')).toBe(true)
    expect(isIsoDate('2026-02-29')).toBe(false)
    expect(isIsoDate('2026-2-1')).toBe(false)
    expect(isIsoDate('2026-13-01')).toBe(false)
  })
})
