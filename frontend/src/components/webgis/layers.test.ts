import { describe, it, expect } from 'vitest'
import { LAYER_DEFS, layerDef, dateFieldFor } from './layers'

describe('webgis/layers', () => {
  it('layer agriculture dengan legenda', () => {
    expect(LAYER_DEFS.map((d) => d.id)).toEqual([
      'farm',
      'farm_plot',
      'plant_geotag',
      'farm_activity',
      'harvest_record',
      'irrigation_log',
      'farm_expense',
      'crop_observation',
      'soil_test',
      'plant_health',
      'waypoint',
      'device',
    ])
    for (const def of LAYER_DEFS) {
      expect(def.label.length).toBeGreaterThan(0)
      expect(def.legend.length).toBeGreaterThan(0)
      expect(def.doctype.length).toBeGreaterThan(0)
    }
  })

  it('plant_geotag diwarnai oleh kondisi', () => {
    expect(layerDef('plant_geotag').colorField).toBe('kondisi')
  })

  it('filter parent: semua layer ber-farm mengikuti farm terpilih', () => {
    expect(layerDef('farm_plot').filters('FARM-1')).toEqual([['farm', '=', 'FARM-1']])
    expect(layerDef('plant_geotag').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('farm_activity').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('harvest_record').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('irrigation_log').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('farm_expense').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('crop_observation').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('soil_test').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('plant_health').filters('X')).toEqual([['farm', '=', 'X']])
    expect(layerDef('farm').filters('X')).toEqual([['name', '=', 'X']])
    expect(layerDef('waypoint').filters('X')).toEqual([])
    expect(layerDef('device').filters('X')).toEqual([])
    for (const def of LAYER_DEFS) expect(def.filters(null)).toEqual([])
  })

  it('filterFields pada layer yang punya field itu', () => {
    expect(layerDef('plant_geotag').filterFields).toEqual(['kondisi', 'status_validasi', 'crop'])
    expect(layerDef('farm').filterFields).toEqual(['status'])
    expect(layerDef('crop_observation').filterFields).toEqual(['condition'])
    expect(layerDef('plant_health').filterFields).toEqual(['health_status'])
    expect(layerDef('waypoint').filterFields).toEqual([])
  })

  it('dateField per layer untuk filter waktu', () => {
    expect(dateFieldFor('plant_geotag')).toBe('waktu_tanam')
    expect(dateFieldFor('farm_activity')).toBe('activity_date')
    expect(dateFieldFor('harvest_record')).toBe('harvest_date')
    expect(dateFieldFor('irrigation_log')).toBe('irrigation_date')
    expect(dateFieldFor('farm_expense')).toBe('expense_date')
    expect(dateFieldFor('crop_observation')).toBe('observation_date')
    expect(dateFieldFor('soil_test')).toBe('test_date')
    expect(dateFieldFor('plant_health')).toBe('assessment_date')
    expect(dateFieldFor('farm')).toBeNull()
    expect(dateFieldFor('waypoint')).toBeNull()
  })

  it('warna berbeda per status/kondisi', () => {
    const farm = layerDef('farm')
    expect(farm.color({ status: 'Active' })).not.toBe(farm.color({ status: 'Fallow' }))
    const plant = layerDef('plant_geotag')
    expect(plant.color({ kondisi: 'Mati' })).not.toBe(plant.color({ kondisi: 'Baik' }))
  })
})