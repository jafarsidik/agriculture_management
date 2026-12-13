import { describe, it, expect } from 'vitest'
import type { MapFeatureCollection } from '@/api/gis'
import type { MapLayerState } from '@/components/webgis/types'
import { buildPrintHtml, toCsv, toGeoJson, visibleLayers } from './mapExport'

function collection(name: string, extra: Record<string, unknown> = {}): MapFeatureCollection {
  return {
    type: 'FeatureCollection',
    features: [
      {
        type: 'Feature',
        properties: { name, ...extra },
        geometry: { type: 'Point', coordinates: [114.05, -2.95] },
      },
    ],
  }
}

function layer(overrides: Partial<MapLayerState> = {}): MapLayerState {
  return {
    id: 'farm_activity',
    label: 'Aktivitas Lapangan',
    visible: true,
    opacity: 1,
    data: collection('FA-1', { activity_type: 'Pemupukan' }),
    ...overrides,
  }
}

describe('utils/mapExport', () => {
  it('only exports visible layers that have data', () => {
    const out = visibleLayers([layer(), layer({ id: 'farm', visible: false })])
    expect(out.map((item) => item.id)).toEqual(['farm_activity'])
  })

  it('toGeoJson tags each feature with its layer', () => {
    const parsed = JSON.parse(toGeoJson([layer()]))
    expect(parsed.type).toBe('FeatureCollection')
    expect(parsed.features).toHaveLength(1)
    expect(parsed.features[0].properties.layer).toBe('farm_activity')
    expect(parsed.features[0].properties.name).toBe('FA-1')
  })

  it('toCsv has a header and one row per feature', () => {
    const csv = toCsv([layer()])
    const lines = csv.split('\n')
    expect(lines[0]).toContain('layer')
    expect(lines[0]).toContain('activity_type')
    expect(lines[1]).toContain('farm_activity')
    expect(lines[1]).toContain('Pemupukan')
  })

  it('buildPrintHtml includes the title and visible legend', () => {
    const html = buildPrintHtml('data:image/png;base64,AAA', [layer()], 'Peta Uji')
    expect(html).toContain('Peta Uji')
    expect(html).toContain('Aktivitas Lapangan')
    expect(html).toContain('data:image/png;base64,AAA')
    expect(html).toContain('swatch')
  })
})