<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  Map as MapLibreMap,
  NavigationControl,
  ScaleControl,
  setWorkerUrl,
  type MapMouseEvent,
  type StyleSpecification,
} from 'maplibre-gl'
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import type { MapFeatureCollection, MapLayerId } from '@/api/gis'
import { collectionBbox } from '@/utils/geojson'
import type { BboxTuple } from '@/utils/geo'
import { LAYER_DEFS, layerDef } from './layers'
import { useMapLayers } from './useMapLayers'
import type {
  MapHover,
  MapLayerState,
  MapMode,
  MapMoveEvent,
  MapOverlayState,
  MapSelection,
  MeasureResult,
} from './types'

const props = withDefaults(
  defineProps<{
    center?: [number, number]
    zoom?: number
    fitBbox?: BboxTuple | null
    basemap?: 'osm' | 'satelit' | 'terrain' | 'topografi' | 'kosong'
    layers: MapLayerState[]
    selected?: MapSelection | null
    measure?: boolean
    mode?: MapMode
    preview?: MapFeatureCollection | null
    overlays?: MapOverlayState[]
  }>(),
  {
    center: undefined,
    zoom: undefined,
    fitBbox: null,
    basemap: 'osm',
    selected: null,
    measure: false,
    mode: 'browse',
    preview: null,
    overlays: () => [],
  },
)

const emit = defineEmits<{
  ready: []
  move: [event: MapMoveEvent]
  'feature-click': [selection: MapSelection]
  'feature-hover': [hover: MapHover | null]
  anchor: [point: { x: number; y: number } | null]
  cursor: [lngLat: [number, number]]
  'map-click': [lngLat: [number, number]]
  'measure-result': [result: MeasureResult]
  'measure-click': [lngLat: [number, number]]
  error: [message: string]
}>()

type BasemapKind = 'osm' | 'satelit' | 'terrain' | 'topografi' | 'kosong'

// MapLibre merakit URL worker dari template string saat runtime, sehingga Vite
// tidak pernah menyalin berkas worker ke hasil build → worker 404 → peta kosong.
// Impor `?url` memaksa Vite meng-emit worker; `setWorkerUrl` mengarahkan MapLibre
// ke URL hasil build (berlaku di dev maupun produksi). Vite menamai berkas hasil
// dengan ekstensi `.js` (lihat plugin `maplibreWorkerAsJsPlugin` di vite.config.ts)
// agar server produksi melayaninya sebagai `application/javascript`; `.mjs`
// dilayani sebagai `application/octet-stream` yang ditolak module worker browser.
setWorkerUrl(maplibreWorkerUrl)

const DEFAULT_CENTER: [number, number] = [118, -2]
const DEFAULT_ZOOM = 4.6
const MOVE_DEBOUNCE_MS = 250
/** Glyph publik (tanpa API key) untuk teks `point_count` dan huruf waypoint. */
const GLYPHS_URL = 'https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf'

const LAYER_IDS = LAYER_DEFS.map((def) => def.id)
/** Sub-layer Maplibre milik data (bukan basemap), mis. `blok-fill`. */
const DATA_LAYER_PATTERN =
  /^(farm|farm_plot|plant_geotag|waypoint|device)-(fill|outline|circle|cluster|cluster-count|label)$/

const container = ref<HTMLElement | null>(null)
const mapError = ref<string | null>(null)

let map: MapLibreMap | null = null
let layerSync: ReturnType<typeof useMapLayers> | null = null
let moveTimer: ReturnType<typeof setTimeout> | undefined
let hoverFrame: number | null = null
let anchorFrame: number | null = null
let hoverScheduled = false
let anchorScheduled = false
let pendingHoverPoint: { x: number; y: number } | null = null
let hoverKey: string | null = null
let hoverState: { source: string; id: string } | null = null
let selectedState: { source: string; id: string } | null = null

function isMapLayerId(value: string): value is MapLayerId {
  return (LAYER_IDS as string[]).includes(value)
}

function scheduleFrame(callback: () => void): number {
  if (typeof requestAnimationFrame === 'function') return requestAnimationFrame(callback)
  return window.setTimeout(callback, 0)
}

function cancelFrame(id: number): void {
  if (typeof cancelAnimationFrame === 'function') cancelAnimationFrame(id)
  else window.clearTimeout(id)
}

/**
 * Gaya peta dasar tanpa API key. Semua penyedia raster mencantumkan atribusi;
 * ketentuan lisensi produksi tetap perlu ditinjau (lihat dokumen audit).
 */
const RASTER_BASEMAPS: Record<
  Exclude<BasemapKind, 'kosong'>,
  { tiles: string; attribution: string }
> = {
  osm: {
    tiles: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '© OpenStreetMap contributors',
  },
  satelit: {
    tiles:
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Esri World Imagery',
  },
  terrain: {
    tiles:
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}',
    attribution: 'Esri, Hillshade',
  },
  topografi: {
    tiles: 'https://tile.opentopomap.org/{z}/{x}/{y}.png',
    attribution: '© OpenTopoMap (CC-BY-SA)',
  },
}

function basemapStyle(kind: BasemapKind): StyleSpecification {
  if (kind === 'kosong') {
    return { version: 8, glyphs: GLYPHS_URL, sources: {}, layers: [] }
  }
  const preset = RASTER_BASEMAPS[kind] ?? RASTER_BASEMAPS.osm
  return {
    version: 8,
    glyphs: GLYPHS_URL,
    sources: {
      [kind]: {
        type: 'raster',
        tiles: [preset.tiles],
        tileSize: 256,
        attribution: preset.attribution,
      },
    },
    layers: [{ id: kind, type: 'raster', source: kind }],
  }
}

function syncLayers(states: MapLayerState[]): void {
  if (!layerSync) return
  try {
    layerSync.sync(states)
  } catch {
    // Gaya belum siap (Maplibre menolak source sebelum style termuat).
    // Bangun ulang saat event `style.load` tiba.
    layerSync.reset()
  }
}

function syncPreview(): void {
  if (!layerSync) return
  try {
    layerSync.syncPreview(props.preview)
  } catch {
    layerSync.reset()
  }
  if (props.preview) {
    const bbox = collectionBbox(props.preview)
    if (bbox) fitBbox(bbox)
  }
}

/** Sinkronkan overlay (marker surveyor, rute) tanpa menyentuh layer data. */
function syncOverlays(): void {
  if (!layerSync) return
  try {
    layerSync.syncOverlays(props.overlays)
  } catch {
    layerSync.reset()
  }
}

function bboxNow(): BboxTuple {
  const bounds = map!.getBounds()
  return [bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()]
}

function onMoveEnd(): void {
  if (moveTimer) clearTimeout(moveTimer)
  moveTimer = setTimeout(() => {
    if (!map) return
    emit('move', { bbox: bboxNow(), zoom: map.getZoom() })
  }, MOVE_DEBOUNCE_MS)
}

/** Posisi piksel fitur terpilih; ikut bergerak saat peta digeser/di-zoom. */
function emitAnchor(): void {
  if (!map || !props.selected?.lngLat) {
    emit('anchor', null)
    return
  }
  const point = map.project(props.selected.lngLat)
  emit('anchor', { x: point.x, y: point.y })
}

function scheduleAnchor(): void {
  if (anchorScheduled) return
  anchorScheduled = true
  anchorFrame = scheduleFrame(() => {
    anchorScheduled = false
    anchorFrame = null
    emitAnchor()
  })
}

function updateCursor(): void {
  const canvas = map?.getCanvas()
  if (!canvas) return
  if (props.measure || props.mode !== 'browse') {
    canvas.style.cursor = 'crosshair'
  } else {
    canvas.style.cursor = hoverKey ? 'pointer' : ''
  }
}

function clearHoverState(): void {
  if (map && hoverState) {
    try {
      map.removeFeatureState(hoverState, 'hover')
    } catch {
      // Style belum siap; state hover memang belum terpasang.
    }
  }
  hoverState = null
  hoverKey = null
}

/** Seleksi dari satu fitur data; klaster dan fitur tanpa nama diabaikan. */
function selectionFromFeature(feature: {
  layer?: { id?: string }
  id?: string | number
  properties?: Record<string, unknown>
}): MapSelection | null {
  if (feature.properties?.cluster) return null
  const layerId = String(feature.layer?.id ?? '').split('-')[0]
  if (!isMapLayerId(layerId)) return null
  const name = String(feature.properties?.name ?? '')
  if (!name) return null
  const featureId =
    feature.id !== undefined && feature.id !== null ? String(feature.id) : name
  return {
    layer: layerId,
    name,
    doctype: layerDef(layerId).doctype,
    label: String(feature.properties?.label ?? name),
    featureId,
  }
}

function processHover(): void {
  if (!map || props.measure || props.mode !== 'browse' || !pendingHoverPoint) return

  const dataLayers = layerSync?.dataLayerIds() ?? []
  const hits = dataLayers.length
    ? map
        .queryRenderedFeatures([pendingHoverPoint.x, pendingHoverPoint.y], {
          layers: dataLayers,
        })
        .filter((hit) => DATA_LAYER_PATTERN.test(String(hit.layer?.id ?? '')))
    : []
  const selection = hits.length > 0 ? selectionFromFeature(hits[0]) : null

  if (!selection) {
    if (hoverKey !== null) {
      clearHoverState()
      emit('feature-hover', null)
      updateCursor()
    }
    return
  }

  const key = `${selection.layer}|${selection.name}`
  if (key === hoverKey) return

  clearHoverState()
  hoverKey = key
  hoverState = { source: `${selection.layer}-src`, id: selection.featureId ?? selection.name }
  try {
    map.setFeatureState(hoverState, { hover: true })
  } catch {
    hoverState = null
  }
  emit('feature-hover', {
    selection,
    point: { x: pendingHoverPoint.x, y: pendingHoverPoint.y },
  })
  updateCursor()
}

function onMouseMove(event: MapMouseEvent): void {
  if (!map) return
  const point = map.unproject(event.point)
  emit('cursor', [point.lng, point.lat])

  if (props.measure || props.mode !== 'browse') return
  pendingHoverPoint = { x: event.point.x, y: event.point.y }
  if (hoverScheduled) return
  hoverScheduled = true
  hoverFrame = scheduleFrame(() => {
    hoverScheduled = false
    hoverFrame = null
    processHover()
  })
}

function onMouseOut(): void {
  // Batalkan frame hover yang masih tertunda agar tidak menerbitkan hover
  // setelah kursor keluar dari peta.
  if (hoverFrame !== null) {
    cancelFrame(hoverFrame)
    hoverFrame = null
  }
  hoverScheduled = false
  pendingHoverPoint = null
  if (hoverKey !== null) emit('feature-hover', null)
  clearHoverState()
  updateCursor()
}

function onClick(event: MapMouseEvent): void {
  if (!map) return

  // Ukur tetap bekerja di kanvas kosong: jangan menunggu ada fitur.
  if (props.measure) {
    emit('measure-click', [event.lngLat.lng, event.lngLat.lat])
    return
  }

  // Mode tambah/pindah: setiap klik menempatkan titik, termasuk di atas fitur.
  if (props.mode !== 'browse') {
    emit('map-click', [event.lngLat.lng, event.lngLat.lat])
    return
  }

  // Maplibre hanya mengisi `event.features` untuk listener ber-scope layer,
  // jadi kueri sendiri lalu saring ke sub-layer data (bukan basemap).
  const hits = map
    .queryRenderedFeatures(event.point)
    .filter((hit) => DATA_LAYER_PATTERN.test(String(hit.layer?.id ?? '')))
  const feature = hits[0]
  if (!feature) {
    emit('map-click', [event.lngLat.lng, event.lngLat.lat])
    return
  }

  if (feature.properties?.cluster) {
    const geometry = feature.geometry as { coordinates?: [number, number] }
    if (geometry.coordinates) {
      map.easeTo({ center: geometry.coordinates, zoom: map.getZoom() + 2 })
    }
    return
  }

  const selection = selectionFromFeature(feature)
  if (!selection) return
  emit('feature-click', {
    ...selection,
    lngLat: [event.lngLat.lng, event.lngLat.lat],
  })
}

/** Terapkan feature-state `selected`, bersihkan state lama lebih dulu. */
function applySelection(): void {
  if (!map) return
  if (selectedState) {
    try {
      map.removeFeatureState(selectedState, 'selected')
    } catch {
      // Abaikan; state akan ditimpa di bawah.
    }
    selectedState = null
  }
  const selection = props.selected
  if (!selection) return
  const id = selection.featureId ?? selection.name
  if (!id) return
  selectedState = { source: `${selection.layer}-src`, id }
  try {
    map.setFeatureState(selectedState, { selected: true })
  } catch {
    selectedState = null
  }
}

function fitBbox(bbox: BboxTuple): void {
  map?.fitBounds(
    [
      [bbox[0], bbox[1]],
      [bbox[2], bbox[3]],
    ],
    { padding: 32, maxZoom: 14 },
  )
}

function flyTo(lngLat: [number, number], zoom?: number): void {
  map?.flyTo({ center: lngLat, zoom: zoom ?? map.getZoom() })
}

function resetView(): void {
  map?.flyTo({ center: props.center ?? DEFAULT_CENTER, zoom: props.zoom ?? DEFAULT_ZOOM })
}

function clearMeasure(): void {
  emit('measure-result', { type: 'distance' })
}

onMounted(() => {
  const el = container.value
  if (!el) return
  let instance: MapLibreMap
  try {
    instance = new MapLibreMap({
      container: el,
      style: basemapStyle(props.basemap ?? 'osm'),
      center: props.center ?? DEFAULT_CENTER,
      zoom: props.zoom ?? DEFAULT_ZOOM,
    })
  } catch (error) {
    mapError.value = error instanceof Error ? error.message : 'Peta gagal dimuat'
    emit('error', mapError.value)
    return
  }

  map = instance
  layerSync = useMapLayers(instance, LAYER_DEFS)

  instance.addControl(new NavigationControl(), 'top-right')
  instance.addControl(new ScaleControl({ unit: 'metric' }), 'bottom-left')

  instance.on('moveend', onMoveEnd)
  instance.on('move', scheduleAnchor)
  instance.on('mousemove', onMouseMove)
  instance.on('mouseout', onMouseOut)
  instance.on('click', onClick)
  instance.on('style.load', () => {
    layerSync?.reset()
    selectedState = null
    hoverState = null
    hoverKey = null
    syncLayers(props.layers)
    syncOverlays()
    applySelection()
    syncPreview()
    emitAnchor()
  })

  syncLayers(props.layers)
  syncOverlays()
  applySelection()
  syncPreview()
  updateCursor()
  if (props.fitBbox) fitBbox(props.fitBbox)
  emitAnchor()
  emit('ready')
})

onBeforeUnmount(() => {
  if (moveTimer) clearTimeout(moveTimer)
  if (hoverFrame !== null) cancelFrame(hoverFrame)
  if (anchorFrame !== null) cancelFrame(anchorFrame)
  layerSync?.remove()
  map?.remove()
  map = null
})

/**
 * Tanda tangan ringkas state layer. Menghindari `deep: true` (yang menelusuri
 * seluruh GeoJSON tiap perubahan) tapi tetap mendeteksi data/visibilitas/
 * opasitas baru.
 */
function layerSignature(layers: MapLayerState[]): unknown[] {
  return layers.map((layer) => [layer.id, layer.visible, layer.opacity, layer.data])
}

watch(
  () => layerSignature(props.layers),
  () => {
    syncLayers(props.layers)
    applySelection()
  },
)

watch(
  () => props.selected,
  () => {
    applySelection()
    emitAnchor()
  },
)

watch(
  () => props.preview,
  () => syncPreview(),
)

watch(
  () => props.overlays,
  () => syncOverlays(),
)

watch(
  () => props.basemap,
  (kind) => {
    map?.setStyle(basemapStyle((kind ?? 'osm') as BasemapKind))
  },
)

watch(
  () => props.fitBbox,
  (bbox) => {
    if (bbox) fitBbox(bbox)
  },
)

watch(
  () => [props.measure, props.mode] as const,
  () => {
    if (hoverKey !== null) emit('feature-hover', null)
    clearHoverState()
    updateCursor()
  },
)

/** Snapshot peta sebagai data URL PNG (untuk unduh / cetak). */
function exportPng(): string | null {
  const canvas = map?.getCanvas()
  if (!canvas) return null
  try {
    return canvas.toDataURL('image/png')
  } catch {
    return null
  }
}

defineExpose({ flyTo, fitBbox, resetView, clearMeasure, exportPng })
</script>

<template>
  <div ref="container" class="relative h-full w-full">
    <p
      v-if="mapError"
      class="absolute left-1/2 top-3 z-10 -translate-x-1/2 rounded-md bg-red-50 px-3 py-1.5 text-sm text-red-700 shadow"
      role="alert"
    >
      {{ mapError }}
    </p>
  </div>
</template>