import type { Map as MapLibreMap } from 'maplibre-gl'
import type { MapFeatureCollection } from '@/api/gis'
import { LAYER_DEFS, COLOR_FALLBACK, type LayerDef } from './layers'
import type { MapLayerState, MapOverlayState } from './types'

const EMPTY_COLLECTION: MapFeatureCollection = { type: 'FeatureCollection', features: [] }
const WAYPOINT_ACCENT = '#7c3aed'
const CLUSTER_COLOR = '#334155'
const HIGHLIGHT_STROKE = '#0f172a'
const MEASURE_ACCENT = '#db2777'
const TEXT_FONT = ['Open Sans Semibold']

/** Ekspresi `match` Maplibre dari legenda layer (satu sumber dengan legenda). */
function paintColor(def: LayerDef): unknown {
  if (!def.colorField || def.legend.length === 0) {
    return def.legend[0]?.color ?? COLOR_FALLBACK
  }
  const expression: unknown[] = ['match', ['get', def.colorField]]
  for (const item of def.legend) expression.push(item.label, item.color)
  expression.push(COLOR_FALLBACK)
  return expression
}

/** Lebar stroke mengikuti feature-state: selected → 3, hover → 2, dasar → base. */
function strokeWidth(base: number): unknown {
  return [
    'case',
    ['boolean', ['feature-state', 'selected'], false],
    3,
    ['boolean', ['feature-state', 'hover'], false],
    2,
    base,
  ]
}

function strokeColor(): unknown {
  return [
    'case',
    ['boolean', ['feature-state', 'selected'], false],
    HIGHLIGHT_STROKE,
    ['boolean', ['feature-state', 'hover'], false],
    HIGHLIGHT_STROKE,
    '#ffffff',
  ]
}

/** Huruf pada marker Waypoint: Start→S, End→E, Patok→P, Lainnya→L, selain itu
 * huruf pertama tipe yang di-uppercase. */
const WAYPOINT_LABEL_EXPRESSION: unknown = [
  'match',
  ['coalesce', ['get', 'tipe'], ''],
  'Start',
  'S',
  'End',
  'E',
  'Patok',
  'P',
  'Lainnya',
  'L',
  ['upcase', ['slice', ['coalesce', ['get', 'tipe'], 'W'], 0, 1]],
]

/** Id sub-layer data untuk satu layer (dipakai untuk visibilitas/opasitas). */
function subLayerIds(def: LayerDef): string[] {
  if (def.geometry === 'polygon') {
    const ids: string[] = []
    if (def.fill !== false) ids.push(`${def.id}-fill`)
    ids.push(`${def.id}-outline`)
    return ids
  }
  const ids = [`${def.id}-circle`, `${def.id}-cluster`, `${def.id}-cluster-count`]
  if (def.id === 'waypoint') ids.push(`${def.id}-label`)
  return ids
}

/**
 * Menyinkronkan `MapLayerState[]` ke source/layer Maplibre. Perubahan data
 * memakai `setData`; visibilitas/opasitas memutasi layer yang sudah ada
 * (tanpa membangun ulang) — penting agar ganti opasitas tidak memicu refetch.
 */
export function useMapLayers(map: MapLibreMap, defs: LayerDef[] = LAYER_DEFS) {
  const sources = new Set<string>()
  const createdLayers = new Set<string>()
  /** Data terakhir yang benar-benar dikirim ke tiap source. */
  const lastData = new Map<string, unknown>()
  let previewSourceCreated = false
  let previewLayersCreated = false

  function addLayerIfNeeded(id: string, layer: Record<string, unknown>): void {
    if (createdLayers.has(id)) return
    map.addLayer({ id, ...layer } as never)
    createdLayers.add(id)
  }

  function ensurePointLayers(def: LayerDef, sourceId: string): void {
    const circleId = `${def.id}-circle`
    const isWaypoint = def.id === 'waypoint'
    addLayerIfNeeded(circleId, {
      type: 'circle',
      source: sourceId,
      filter: ['!=', ['get', 'cluster'], true],
      paint: {
        'circle-color': isWaypoint ? WAYPOINT_ACCENT : paintColor(def),
        'circle-radius': isWaypoint
          ? 9
          : [
              'interpolate',
              ['linear'],
              ['zoom'],
              8,
              4,
              14,
              8,
            ],
        'circle-opacity': 0.95,
        'circle-stroke-width': strokeWidth(2),
        'circle-stroke-color': strokeColor(),
      },
    })

    const clusterId = `${def.id}-cluster`
    addLayerIfNeeded(clusterId, {
      type: 'circle',
      source: sourceId,
      filter: ['==', ['get', 'cluster'], true],
      paint: {
        'circle-color': CLUSTER_COLOR,
        'circle-radius': [
          'interpolate',
          ['linear'],
          ['get', 'point_count'],
          1,
          14,
          20,
          18,
          100,
          24,
          500,
          30,
        ],
        'circle-opacity': 0.9,
        'circle-stroke-width': 1,
        'circle-stroke-color': '#ffffff',
      },
    })

    const countId = `${def.id}-cluster-count`
    addLayerIfNeeded(countId, {
      type: 'symbol',
      source: sourceId,
      filter: ['==', ['get', 'cluster'], true],
      layout: {
        'text-field': ['to-string', ['get', 'point_count']],
        'text-size': 11,
        'text-font': TEXT_FONT,
        'text-allow-overlap': true,
      },
      paint: { 'text-color': '#ffffff' },
    })

    if (isWaypoint) {
      addLayerIfNeeded(`${def.id}-label`, {
        type: 'symbol',
        source: sourceId,
        filter: ['!=', ['get', 'cluster'], true],
        layout: {
          'text-field': WAYPOINT_LABEL_EXPRESSION,
          'text-size': 10,
          'text-font': TEXT_FONT,
          'text-allow-overlap': true,
        },
        paint: { 'text-color': '#ffffff' },
      })
    }
  }

  function ensureLayer(def: LayerDef, sourceId: string): void {
    if (def.geometry === 'polygon') {
      if (def.fill !== false) {
        addLayerIfNeeded(`${def.id}-fill`, {
          type: 'fill',
          source: sourceId,
          paint: { 'fill-color': paintColor(def), 'fill-opacity': 0.45 },
        })
      }
      addLayerIfNeeded(`${def.id}-outline`, {
        type: 'line',
        source: sourceId,
        paint: {
          'line-color': [
            'case',
            ['boolean', ['feature-state', 'selected'], false],
            HIGHLIGHT_STROKE,
            ['boolean', ['feature-state', 'hover'], false],
            HIGHLIGHT_STROKE,
            def.outlineColor ?? '#1f2937',
          ],
          'line-width': strokeWidth(1),
        },
      })
      return
    }

    ensurePointLayers(def, sourceId)
  }

  function ensurePreview(preview: MapFeatureCollection): void {
    if (!previewSourceCreated) {
      map.addSource('preview-src', { type: 'geojson', data: preview })
      previewSourceCreated = true
      lastData.set('preview-src', preview)
    } else {
      const source = map.getSource('preview-src') as
        | { setData?: (data: unknown) => void }
        | undefined
      source?.setData?.(preview)
      lastData.set('preview-src', preview)
    }

    if (!previewLayersCreated) {
      map.addLayer({
        id: 'preview-fill',
        type: 'fill',
        source: 'preview-src',
        paint: { 'fill-color': '#f59e0b', 'fill-opacity': 0.2 },
      } as never)
      map.addLayer({
        id: 'preview-line',
        type: 'line',
        source: 'preview-src',
        paint: {
          'line-color': '#f59e0b',
          'line-width': 2,
          'line-dasharray': [3, 2],
        },
      } as never)
      createdLayers.add('preview-fill')
      createdLayers.add('preview-line')
      previewLayersCreated = true
    }

    map.setLayoutProperty('preview-fill', 'visibility', 'visible')
    map.setLayoutProperty('preview-line', 'visibility', 'visible')
  }

  function applyVisibility(def: LayerDef, visible: boolean): void {
    for (const id of subLayerIds(def)) {
      if (createdLayers.has(id)) {
        map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none')
      }
    }
  }

  function applyOpacity(def: LayerDef, opacity: number): void {
    if (def.geometry === 'polygon') {
      if (createdLayers.has(`${def.id}-fill`)) {
        map.setPaintProperty(`${def.id}-fill`, 'fill-opacity', 0.45 * opacity)
      }
      if (createdLayers.has(`${def.id}-outline`)) {
        map.setPaintProperty(`${def.id}-outline`, 'line-opacity', opacity)
      }
      return
    }
    if (createdLayers.has(`${def.id}-circle`)) {
      map.setPaintProperty(`${def.id}-circle`, 'circle-opacity', 0.9 * opacity)
    }
    if (createdLayers.has(`${def.id}-cluster`)) {
      map.setPaintProperty(`${def.id}-cluster`, 'circle-opacity', 0.9 * opacity)
    }
    if (createdLayers.has(`${def.id}-cluster-count`)) {
      map.setPaintProperty(`${def.id}-cluster-count`, 'text-opacity', opacity)
    }
    if (createdLayers.has(`${def.id}-label`)) {
      map.setPaintProperty(`${def.id}-label`, 'text-opacity', opacity)
    }
  }

  function sync(states: MapLayerState[]): void {
    for (const def of defs) {
      const state = states.find((item) => item.id === def.id)
      if (!state) continue

      const sourceId = `${def.id}-src`
      if (state.visible && state.data) {
        if (!sources.has(sourceId)) {
          map.addSource(sourceId, {
            type: 'geojson',
            data: state.data,
            promoteId: 'name',
          })
          sources.add(sourceId)
          lastData.set(sourceId, state.data)
        } else if (lastData.get(sourceId) !== state.data) {
          const source = map.getSource(sourceId) as { setData?: (data: unknown) => void } | undefined
          source?.setData?.(state.data)
          lastData.set(sourceId, state.data)
        }
        ensureLayer(def, sourceId)
      }

      applyVisibility(def, state.visible)
      applyOpacity(def, state.opacity)
    }
  }

  /** Sinkronkan overlay non-data (marker surveyor, rute) tanpa menyentuh layer data. */
  function syncOverlays(states: MapOverlayState[]): void {
    for (const state of states) {
      const sourceId = `overlay-${state.id}-src`

      if (!sources.has(sourceId)) {
        map.addSource(sourceId, { type: 'geojson', data: state.data })
        sources.add(sourceId)
        lastData.set(sourceId, state.data)
      } else if (lastData.get(sourceId) !== state.data) {
        const source = map.getSource(sourceId) as
          | { setData?: (data: unknown) => void }
          | undefined
        source?.setData?.(state.data)
        lastData.set(sourceId, state.data)
      }

      if (state.kind === 'choropleth') {
        addLayerIfNeeded(`overlay-${state.id}-fill`, {
          type: 'fill',
          source: sourceId,
          paint: {
            'fill-color': [
              'step',
              ['get', 'bucket'],
              '#f3f4f6',
              1,
              '#fde68a',
              2,
              '#fbbf24',
              3,
              '#f97316',
              4,
              '#dc2626',
            ],
            'fill-opacity': 0.55,
          },
        })
        addLayerIfNeeded(`overlay-${state.id}-outline`, {
          type: 'line',
          source: sourceId,
          paint: { 'line-color': '#334155', 'line-width': 1 },
        })
        continue
      }

      if (state.kind === 'measure') {
        addLayerIfNeeded(`overlay-${state.id}-fill`, {
          type: 'fill',
          source: sourceId,
          filter: ['==', ['geometry-type'], 'Polygon'],
          paint: { 'fill-color': MEASURE_ACCENT, 'fill-opacity': 0.15 },
        })
        addLayerIfNeeded(`overlay-${state.id}-line`, {
          type: 'line',
          source: sourceId,
          filter: ['==', ['geometry-type'], 'LineString'],
          layout: { 'line-join': 'round', 'line-cap': 'round' },
          paint: {
            'line-color': MEASURE_ACCENT,
            'line-width': 2,
            'line-dasharray': [2, 1],
          },
        })
        addLayerIfNeeded(`overlay-${state.id}-point`, {
          type: 'circle',
          source: sourceId,
          filter: ['==', ['geometry-type'], 'Point'],
          paint: {
            'circle-color': '#ffffff',
            'circle-radius': 6,
            'circle-stroke-width': 2,
            'circle-stroke-color': MEASURE_ACCENT,
          },
        })
        addLayerIfNeeded(`overlay-${state.id}-label`, {
          type: 'symbol',
          source: sourceId,
          filter: ['==', ['geometry-type'], 'Point'],
          layout: {
            'text-field': ['to-string', ['get', 'index']],
            'text-size': 10,
            'text-font': TEXT_FONT,
            'text-allow-overlap': true,
          },
          paint: { 'text-color': MEASURE_ACCENT },
        })
        continue
      }

      if (state.kind === 'marker') {
        addLayerIfNeeded(`overlay-${state.id}-halo`, {
          type: 'circle',
          source: sourceId,
          paint: {
            'circle-color': '#2563eb',
            'circle-opacity': 0.18,
            'circle-radius': 18,
          },
        })
        addLayerIfNeeded(`overlay-${state.id}-circle`, {
          type: 'circle',
          source: sourceId,
          paint: {
            'circle-color': '#2563eb',
            'circle-radius': 6,
            'circle-opacity': 1,
            'circle-stroke-width': 2,
            'circle-stroke-color': '#ffffff',
          },
        })
        continue
      }

      if (state.kind === 'surveyor') {
        addLayerIfNeeded(`overlay-${state.id}-circle`, {
          type: 'circle',
          source: sourceId,
          paint: {
            'circle-color': [
              'case',
              ['boolean', ['get', 'selected'], false],
              '#1d4ed8',
              ['boolean', ['get', 'status_online'], false],
              '#16a34a',
              '#94a3b8',
            ],
            'circle-radius': [
              'case',
              ['boolean', ['get', 'selected'], false],
              11,
              7,
            ],
            'circle-opacity': 0.95,
            'circle-stroke-width': 2,
            'circle-stroke-color': '#ffffff',
          },
        })
        addLayerIfNeeded(`overlay-${state.id}-label`, {
          type: 'symbol',
          source: sourceId,
          layout: {
            'text-field': ['get', 'inisial'],
            'text-size': 10,
            'text-font': TEXT_FONT,
            'text-offset': [0, -1.6],
            'text-anchor': 'bottom',
            'text-allow-overlap': true,
          },
          paint: {
            'text-color': '#0f172a',
            'text-halo-color': '#ffffff',
            'text-halo-width': 1.5,
          },
        })
        continue
      }

      addLayerIfNeeded(`overlay-${state.id}-casing`, {
        type: 'line',
        source: sourceId,
        layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: {
          'line-color': '#ffffff',
          'line-width': 7,
          'line-opacity': 0.85,
        },
      })
      addLayerIfNeeded(`overlay-${state.id}-line`, {
        type: 'line',
        source: sourceId,
        layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: {
          'line-color': '#2563eb',
          'line-width': 4,
          'line-opacity': 0.9,
        },
      })
    }
  }

  /** Menampilkan (atau mengosongkan) layer pratinjau boundary. */
  function syncPreview(preview: MapFeatureCollection | null): void {    if (preview) {
      ensurePreview(preview)
      return
    }
    // Belum pernah ada pratinjau: jangan sentuh source sama sekali.
    if (!previewSourceCreated) return
    const source = map.getSource('preview-src') as
      | { setData?: (data: unknown) => void }
      | undefined
    source?.setData?.(EMPTY_COLLECTION)
    lastData.set('preview-src', EMPTY_COLLECTION)
    if (previewLayersCreated) {
      map.setLayoutProperty('preview-fill', 'visibility', 'none')
      map.setLayoutProperty('preview-line', 'visibility', 'none')
    }
  }

  /** Lupakan layer yang dibuat (dipakai saat style peta dimuat ulang). */
  function reset(): void {
    sources.clear()
    createdLayers.clear()
    lastData.clear()
    previewSourceCreated = false
    previewLayersCreated = false
  }

  function remove(): void {
    for (const id of [...createdLayers]) {
      map.removeLayer(id)
    }
    // Source ikut hilang saat map dihancurkan; cukup lupakan jejaknya.
    reset()
  }

  /** Id sub-layer data yang sudah benar-benar dibuat (untuk hit-test hover). */
  function dataLayerIds(): string[] {
    return [...createdLayers].filter(
      (id) => !id.startsWith('preview-') && !id.startsWith('overlay-'),
    )
  }

  return { sync, syncPreview, syncOverlays, reset, remove, dataLayerIds }
}