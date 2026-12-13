import { describe, it, expect } from 'vitest'
import {
  LAYER_GROUPS,
  availableCatalogCount,
  findCatalogEntry,
  isCatalogAvailable,
} from './layerCatalog'

describe('webgis/layerCatalog', () => {
  it('lima grup sesuai spec', () => {
    expect(LAYER_GROUPS.map((group) => group.id)).toEqual([
      'administratif',
      'das',
      'rehabilitasi',
      'lingkungan',
      'remote-sensing',
    ])
    for (const group of LAYER_GROUPS) {
      expect(group.entries.length).toBeGreaterThan(0)
    }
  })

  it('grup rehabilitasi memuat layer data nyata', () => {
    const ids = LAYER_GROUPS.find((g) => g.id === 'rehabilitasi')!.entries.map((e) => e.layer)
    expect(ids).toContain('farm')
    expect(ids).toContain('farm_plot')
    expect(ids).toContain('plant_geotag')
  })

  it('setiap entri tanpa sumber nyata wajib punya alasan tidak tersedia', () => {
    for (const group of LAYER_GROUPS) {
      for (const entry of group.entries) {
        const hasSource = Boolean(entry.layer || entry.overlay)
        if (!hasSource) {
          expect(entry.unavailable, `${entry.id} harus punya alasan`).toBeTruthy()
        }
        // Entri tersedia tidak boleh sekaligus menyatakan unavailable.
        if (hasSource) expect(entry.unavailable).toBeFalsy()
      }
    }
  })

  it('isCatalogAvailable memisahkan nyata dan belum tersedia', () => {
    expect(isCatalogAvailable(findCatalogEntry('rehab-farm')!)).toBe(true)
    expect(isCatalogAvailable(findCatalogEntry('rs-ndvi')!)).toBe(false)
  })

  it('findCatalogEntry mengembalikan undefined untuk id asing', () => {
    expect(findCatalogEntry('tidak-ada')).toBeUndefined()
  })

  it('hitung entri tersedia', () => {
    const { total, available } = availableCatalogCount()
    expect(total).toBeGreaterThan(available)
    expect(available).toBeGreaterThanOrEqual(5)
  })
})
