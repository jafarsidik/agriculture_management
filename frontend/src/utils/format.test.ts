import { describe, it, expect } from 'vitest'
import {
  formatNumber,
  formatDate,
  formatArea,
  formatHaNumber,
  formatTime,
  formatDuration,
  formatKm,
} from './format'

describe('format', () => {
  it('memakai pemisah ribuan Indonesia', () => {
    expect(formatNumber(1234567)).toBe('1.234.567')
  })
  it('memformat tanggal dd-mm-yyyy', () => {
    expect(formatDate('2026-11-18')).toBe('18-11-2026')
  })
  it('memformat luas dengan satu desimal dan satuan ha', () => {
    expect(formatArea(1234.54)).toBe('1.234,5 ha')
  })
  it('memformat luas tanpa satuan untuk kartu', () => {
    expect(formatHaNumber(1234.54)).toBe('1.234,5')
    expect(formatHaNumber(Number.NaN)).toBe('-')
  })
  it('memformat jam dari timestamp server atau ISO', () => {
    expect(formatTime('2026-11-20 09:05:07')).toBe('09:05')
    expect(formatTime('2026-11-20T09:05:07Z')).toBe('09:05')
    expect(formatTime('bukan waktu')).toBe('-')
  })
  it('memformat durasi dan jarak Bahasa Indonesia', () => {
    expect(formatDuration(215)).toBe('3j 35m')
    expect(formatDuration(0)).toBe('0m')
    expect(formatDuration(Number.NaN)).toBe('-')
    expect(formatDuration(-5)).toBe('-')
    expect(formatKm(12.44)).toBe('12,4')
    expect(formatKm(Number.NaN)).toBe('-')
  })
})
