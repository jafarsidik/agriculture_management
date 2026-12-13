import { describe, it, expect } from 'vitest'
import { decodeState, encodeState, EMPTY_WEBGIS_STATE } from './webgisState'

describe('utils/webgisState', () => {
  it('round-trips filters, dates and visible layers', () => {
    const encoded = encodeState({
      sk: 'FARM-1',
      provinsi: 'Jawa Barat',
      kondisi: 'Baik',
      dateFrom: '2026-01-01',
      dateTo: '2026-12-31',
      layers: ['farm_plot', 'plant_geotag'],
    })
    const decoded = decodeState(`?${encoded}`)
    expect(decoded.sk).toBe('FARM-1')
    expect(decoded.provinsi).toBe('Jawa Barat')
    expect(decoded.kondisi).toBe('Baik')
    expect(decoded.dateFrom).toBe('2026-01-01')
    expect(decoded.layers).toEqual(['farm_plot', 'plant_geotag'])
  })

  it('omits empty values and falls back to defaults', () => {
    expect(encodeState({ sk: '', layers: [] })).toBe('')
    expect(decodeState('')).toEqual(EMPTY_WEBGIS_STATE)
  })
})