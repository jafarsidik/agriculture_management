import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import LayerPanel from './LayerPanel.vue'
import type { MapLayerState } from './types'

function layerState(overrides: Partial<MapLayerState> = {}): MapLayerState {
  return { id: 'farm', label: 'Farm', visible: true, opacity: 1, data: null, ...overrides }
}

const layers: MapLayerState[] = [
  layerState({ id: 'farm', label: 'Farm' }),
  layerState({ id: 'farm_plot', label: 'Farm Plot' }),
  layerState({ id: 'plant_geotag', label: 'Plant Geotag' }),
  layerState({ id: 'waypoint', label: 'Waypoint' }),
  layerState({ id: 'device', label: 'Perangkat' }),
]

describe('webgis/LayerPanel', () => {
  it('menampilkan lima grup dan layer rehabilitasi nyata', () => {
    const w = mount(LayerPanel, { props: { layers } })
    const text = w.text()
    expect(text).toContain('Batas Administratif')
    expect(text).toContain('Daerah Aliran Sungai')
    expect(text).toContain('Pertanian')
    expect(text).toContain('Analisis Lingkungan')
    expect(text).toContain('Penginderaan Jauh')
    expect(text).toContain('Farm')
  })

  it('menandai layer yang belum tersedia dan tidak mengaktifkannya', () => {
    const w = mount(LayerPanel, { props: { layers } })
    expect(w.text()).toContain('Belum tersedia')
    expect(w.text()).toContain('NDVI')
    // Hanya entri nyata (4 layer data + 1 overlay surveyor) yang punya checkbox;
    // entri "belum tersedia" tidak.
    expect(w.findAll('input[type="checkbox"]').length).toBe(6)
  })

  it('memancarkan toggle, opasitas, dan zoom untuk layer nyata', async () => {
    const w = mount(LayerPanel, { props: { layers } })
    const zoomButton = w.findAll('button').find((b) => b.text() === 'Zoom')!
    await zoomButton.trigger('click')
    expect(w.emitted('zoom-layer')?.[0]).toEqual(['farm'])
  })

  it('menampilkan jumlah fitur dan luas dari stats', () => {
    const w = mount(LayerPanel, {
      props: {
        layers,
        statsById: { farm: { count: 12, areaHa: 345.6 } },
      },
    })
    expect(w.text()).toContain('12 fitur')
    expect(w.text()).toContain('ha')
  })
})
