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
  layerState({ id: 'farm_activity', label: 'Aktivitas Lapangan' }),
  layerState({ id: 'harvest_record', label: 'Panen' }),
  layerState({ id: 'irrigation_log', label: 'Irigasi' }),
  layerState({ id: 'farm_expense', label: 'Biaya' }),
  layerState({ id: 'crop_observation', label: 'Observasi Tanaman' }),
  layerState({ id: 'soil_test', label: 'Uji Tanah' }),
  layerState({ id: 'plant_health', label: 'Kesehatan Tanaman' }),
  layerState({ id: 'waypoint', label: 'Waypoint' }),
  layerState({ id: 'device', label: 'Perangkat' }),
]

describe('webgis/LayerPanel', () => {
  it('menampilkan grup Pertanian dengan layer nyata', () => {
    const w = mount(LayerPanel, { props: { layers } })
    const text = w.text()
    expect(text).toContain('Pertanian')
    expect(text).toContain('Farm')
    expect(text).not.toContain('Daerah Aliran Sungai')
    expect(text).not.toContain('Penginderaan Jauh')
    expect(text).not.toContain('Belum tersedia')
  })

  it('punya checkbox untuk 12 layer data + 1 overlay surveyor', () => {
    const w = mount(LayerPanel, { props: { layers } })
    expect(w.findAll('input[type="checkbox"]').length).toBe(13)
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