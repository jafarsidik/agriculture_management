import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import MapLegendOverlay from './MapLegendOverlay.vue'
import type { MapLayerState } from '../types'

function layerState(overrides: Partial<MapLayerState> = {}): MapLayerState {
  return { id: 'farm', label: 'Farm', visible: true, opacity: 1, data: null, ...overrides }
}

describe('webgis/MapLegendOverlay', () => {
  it('shows legend rows for visible layers only', () => {
    const w = mount(MapLegendOverlay, {
      props: {
        layers: [
          layerState({ id: 'plant_geotag', label: 'Tanaman' }),
          layerState({ id: 'farm', label: 'Farm', visible: false }),
        ],
      },
    })
    const text = w.text()
    expect(text).toContain('Tanaman')
    expect(text).toContain('Baik')
    expect(text).not.toContain('Farm')
  })

  it('collapses to just the header', async () => {
    const w = mount(MapLegendOverlay, {
      props: { layers: [layerState({ id: 'plant_geotag', label: 'Tanaman' })] },
    })
    expect(w.text()).toContain('Baik')

    await w.find('button').trigger('click')

    expect(w.text()).not.toContain('Baik')
  })
})