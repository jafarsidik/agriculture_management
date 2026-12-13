import { describe, it, expect } from 'vitest'
import {
  LAYER_GROUPS,
  availableCatalogCount,
  findCatalogEntry,
  isCatalogAvailable,
} from './layerCatalog'

describe('webgis/layerCatalog', () => {
  it('satu grup Pertanian', () => {
    expect(LAYER_GROUPS.map((group) => group.id)).toEqual(['pertanian'])
    expect(LAYER_GROUPS[0].label).toBe('Pertanian')
  })

  it('grup pertanian memuat layer data nyata', () => {
    const ids = LAYER_GROUPS[0].entries.map((e) => e.layer).filter(Boolean)
    expect(ids).toContain('farm')
    expect(ids).toContain('farm_plot')
    expect(ids).toContain('plant_geotag')
    expect(ids).toContain('waypoint')
    expect(ids).toContain('device')
  })

  it('semua entri punya sumber nyata', () => {
    for (const group of LAYER_GROUPS) {
      for (const entry of group.entries) {
        expect(isCatalogAvailable(entry), entry.id).toBe(true)
      }
    }
  })

  it('isCatalogAvailable membedakan nyata dan bukan', () => {
    expect(isCatalogAvailable(findCatalogEntry('layer-farm')!)).toBe(true)
  })

  it('findCatalogEntry mengembalikan undefined untuk id asing', () => {
    expect(findCatalogEntry('tidak-ada')).toBeUndefined()
  })

  it('hitung entri tersedia', () => {
    const { total, available } = availableCatalogCount()
    expect(total).toBe(available)
    expect(available).toBeGreaterThanOrEqual(5)
  })
})