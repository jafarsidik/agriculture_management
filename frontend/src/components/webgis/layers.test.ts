import { describe, it, expect } from 'vitest'
import { LAYER_DEFS, layerDef } from './layers'

describe('webgis/layers', () => {
  it('empat layer dengan legenda', () => {
    expect(LAYER_DEFS.map((d) => d.id)).toEqual(['blok', 'petak', 'tanaman', 'waypoint'])
    for (const def of LAYER_DEFS) {
      expect(def.label.length).toBeGreaterThan(0)
      expect(def.legend.length).toBeGreaterThan(0)
      expect(def.doctype.length).toBeGreaterThan(0)
    }
  })

  it('filter parent sesuai aturan Fase 2', () => {
    expect(layerDef('blok').filters('SK-1')).toEqual([['sk_rehab_das', '=', 'SK-1']])
    expect(layerDef('petak').filters('SK-1')).toEqual([['blok', 'like', 'SK-1%']])
    expect(layerDef('tanaman').filters('SK-1')).toEqual([['sk_rehab_das', '=', 'SK-1']])
    expect(layerDef('waypoint').filters('SK-1')).toEqual([])
    for (const def of LAYER_DEFS) expect(def.filters(null)).toEqual([])
  })

  it('filterFields hanya pada layer yang punya field itu', () => {
    expect(layerDef('tanaman').filterFields).toEqual(['kondisi', 'status_validasi', 'jenis_tanaman'])
    expect(layerDef('blok').filterFields).toEqual(['status', 'pelaksana'])
    expect(layerDef('petak').filterFields).toEqual(['jenis_tanaman'])
    expect(layerDef('waypoint').filterFields).toEqual([])
  })

  it('warna berbeda per status/kondisi', () => {
    const blok = layerDef('blok')
    expect(blok.color({ status: 'Belum Ditanam' })).not.toBe(blok.color({ status: 'Selesai' }))
    const tanaman = layerDef('tanaman')
    expect(tanaman.color({ kondisi: 'Mati' })).not.toBe(tanaman.color({ kondisi: 'Baik' }))
  })
})
