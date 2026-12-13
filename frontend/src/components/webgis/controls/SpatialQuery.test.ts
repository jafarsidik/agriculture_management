import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import SpatialQuery from './SpatialQuery.vue'
import type { SpatialHit } from '../types'

const stubs = {
  Select: {
    props: ['modelValue', 'options'],
    template:
      '<select aria-label="radius" @change="$emit(\'update:modelValue\', Number($event.target.value))"><option v-for="o in options" :key="o.value" :value="o.value">{{ o.label }}</option></select>',
  },
}

const hit: SpatialHit = {
  layer: 'plant_geotag',
  name: 'TNM-1',
  doctype: 'Tanaman',
  lngLat: [100, -2],
  distanceMeters: 123,
}

describe('webgis/controls/SpatialQuery', () => {
  it('memancarkan mode saat tombol ditekan', async () => {
    const w = mount(SpatialQuery, {
      props: { active: null, radius: 500, results: [], queryPoint: null },
      global: { stubs },
    })
    await w.findAll('button').find((b) => b.text() === 'Identifikasi titik')!.trigger('click')
    expect(w.emitted('set-mode')?.[0]).toEqual(['identify'])
  })

  it('menonaktifkan mode saat tombol aktif ditekan lagi', async () => {
    const w = mount(SpatialQuery, {
      props: { active: 'identify', radius: 500, results: [], queryPoint: null },
      global: { stubs },
    })
    await w.findAll('button').find((b) => b.text() === 'Identifikasi titik')!.trigger('click')
    expect(w.emitted('set-mode')?.[0]).toEqual([null])
  })

  it('menampilkan hasil dan memancarkan select', async () => {
    const w = mount(SpatialQuery, {
      props: { active: 'identify', radius: 500, results: [hit], queryPoint: [100, -2] },
      global: { stubs },
    })
    expect(w.text()).toContain('TNM-1')
    expect(w.text()).toContain('Tanaman')
    await w.findAll('button').find((b) => b.text().includes('TNM-1'))!.trigger('click')
    expect(w.emitted('select')?.[0]).toEqual([hit])
  })

  it('menampilkan pemilih radius pada mode sekitar dan jarak pada hasil', async () => {
    const w = mount(SpatialQuery, {
      props: { active: 'nearby', radius: 500, results: [hit], queryPoint: [100, -2] },
      global: { stubs },
    })
    expect(w.find('select').exists()).toBe(true)
    expect(w.text()).toContain('123 m')
  })

  it('menampilkan titik acuan bila belum ada hasil', () => {
    const w = mount(SpatialQuery, {
      props: { active: 'identify', radius: 500, results: [], queryPoint: [100.12345, -2.54321] },
      global: { stubs },
    })
    expect(w.text()).toContain('Titik acuan')
    expect(w.text()).toContain('Tidak ada fitur termuat')
  })
})
