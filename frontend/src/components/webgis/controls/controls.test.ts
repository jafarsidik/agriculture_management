import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import BasemapSwitch from './BasemapSwitch.vue'
import CursorCoord from './CursorCoord.vue'
import Legend from './Legend.vue'
import MapExtras from './MapExtras.vue'

const stubs = {
  Select: {
    props: ['modelValue', 'options'],
    template:
      '<select @change="$emit(\'update:modelValue\', $event.target.value)"><option v-for="o in options" :key="o.value" :value="o.value">{{ o.label }}</option></select>',
  },
}

describe('webgis/controls', () => {
  it('BasemapSwitch memancarkan pilihan', async () => {
    const w = mount(BasemapSwitch, { props: { modelValue: 'osm' }, global: { stubs } })
    await w.get('select').setValue('satelit')
    expect(w.emitted('update:modelValue')?.at(-1)).toEqual(['satelit'])
  })

  it('BasemapSwitch menyediakan terrain dan topografi', () => {
    const w = mount(BasemapSwitch, { props: { modelValue: 'osm' }, global: { stubs } })
    const values = w.findAll('option').map((option) => option.attributes('value'))
    expect(values).toEqual(expect.arrayContaining(['terrain', 'topografi']))
  })

  it('CursorCoord menampilkan 4 desimal dan aria-label', () => {
    const w = mount(CursorCoord, { props: { lngLat: [108.456789, -6.987654] } })
    expect(w.get('[aria-label="Koordinat kursor"]').text()).toContain('108.4568')
    expect(w.get('[aria-label="Koordinat kursor"]').text()).toContain('-6.9877')
  })

  it('Legend merender semua item', () => {
    const w = mount(Legend, {
      props: {
        items: [
          { label: 'Selesai', color: '#111' },
          { label: 'Mati', color: '#f00' },
        ],
      },
    })
    expect(w.text()).toContain('Selesai')
    expect(w.text()).toContain('Mati')
  })

  it('CursorCoord menyalin koordinat ke papan klip', async () => {
    const writeText = vi.fn(async () => undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    const w = mount(CursorCoord, { props: { lngLat: [108.456789, -6.987654] } })
    await w.get('[aria-label="Salin koordinat"]').trigger('click')
    expect(writeText).toHaveBeenCalledWith('108.456789, -6.987654')
    expect(w.text()).toContain('Tersalin')
  })

  it('MapExtras memancarkan locate dan toggle-fullscreen', async () => {
    const w = mount(MapExtras, { props: { fullscreen: false, locating: false } })
    await w.get('[aria-label="Lokasi GPS saya"]').trigger('click')
    await w.get('[aria-label="Layar penuh"]').trigger('click')
    expect(w.emitted('locate')).toHaveLength(1)
    expect(w.emitted('toggle-fullscreen')).toHaveLength(1)
  })
})