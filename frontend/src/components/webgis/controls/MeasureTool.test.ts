import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import MeasureTool from './MeasureTool.vue'

describe('webgis/controls/MeasureTool', () => {
  it('menampilkan jarak meter untuk pengukuran garis', () => {
    const w = mount(MeasureTool, {
      props: { active: true, result: { type: 'distance', distance_m: 1234 } },
    })
    expect(w.text()).toContain('Jarak: 1.234 m')
    expect(w.text()).toContain('1,2 km')
  })

  it('menampilkan luas hektare dan keliling meter untuk poligon', () => {
    const w = mount(MeasureTool, {
      props: {
        active: true,
        result: { type: 'area', area_ha: 2.5, perimeter_m: 4321 },
      },
    })
    expect(w.text()).toContain('Luas: 2,5 ha')
    expect(w.text()).toContain('Keliling: 4.321 m')
  })
})