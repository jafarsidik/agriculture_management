<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Select } from 'frappe-ui'
import WebGisMap from '@/components/webgis/WebGisMap.vue'
import FeaturePanel from '@/components/webgis/FeaturePanel.vue'
import LayerPanel from '@/components/webgis/LayerPanel.vue'
import MapPopup from '@/components/webgis/MapPopup.vue'
import ReviewDialog from '@/components/webgis/ReviewDialog.vue'
import QualityDialog from '@/components/webgis/QualityDialog.vue'
import PenugasanDialog from '@/components/webgis/PenugasanDialog.vue'
import RouteDialog from '@/components/webgis/RouteDialog.vue'
import GeofenceDialog from '@/components/webgis/GeofenceDialog.vue'
import BasemapSwitch from '@/components/webgis/controls/BasemapSwitch.vue'
import CursorCoord from '@/components/webgis/controls/CursorCoord.vue'
import MapExtras from '@/components/webgis/controls/MapExtras.vue'
import MeasureTool from '@/components/webgis/controls/MeasureTool.vue'
import MapExport from '@/components/webgis/controls/MapExport.vue'
import MapLegendOverlay from '@/components/webgis/controls/MapLegendOverlay.vue'
import SearchBox from '@/components/webgis/controls/SearchBox.vue'
import { download, downloadDataUrl, printLayers, toCsv, toGeoJson } from '@/utils/mapExport'
import { layerDef } from '@/components/webgis/layers'
import { useMapData } from '@/components/webgis/useMapData'
import { useMeasure } from '@/components/webgis/useMeasure'
import type {
  MapHover,
  MapLayerState,
  MapMode,
  MapMoveEvent,
  MapOverlayState,
  MapSelection,
} from '@/components/webgis/types'
import {
  getFeatureDetail,
  getPlotMetrics,
  saveBoundary,
  type FeatureDetail,
  type MapFeature,
  type MapFeatureCollection,
  type MapLayerId,
  type PlotMetric,
  type ReviewDecision,
} from '@/api/gis'
import { ringFromGeometry, toPolygon, type LngLat } from '@/utils/boundary'
import { pointCollection } from '@/utils/route'
import { decodeState, encodeState } from '@/utils/webgisState'
import {
  subscribeSurveyorLive,
  type LiveSubscription,
  type SurveyorLive,
} from '@/api/monitoring'
import { searchFarm as searchSkList, farmExtent as skExtent, farmRegionRows as skRegionRows, distinctValues, farmNamesMatching as skNamesMatching, cropOptions as jenisTanamanOptions } from '@/api/farm'
import { useSessionStore } from '@/stores/session'
import { friendlyError } from '@/utils/errors'
import type { CollectionStats } from '@/utils/geojson'
import type { ListFilter } from '@/api/types'
import type { BboxTuple } from '@/utils/geo'

const DEFAULT_BBOX: BboxTuple = [95, -12, 141, 7]
const DEFAULT_ZOOM = 5
/** Zoom saat sebuah SK dipilih: cukup dekat agar titik tidak diklaster. */
const SK_ZOOM = 12

const {
  layers,
  loading: layersLoading,
  error: layersError,
  load,
  reload,
  setSk,
  setSkScope,
  setExtraFilter,
  dateFrom,
  dateTo,
  setDateRange,
  setVisible,
  setOpacity,
  layerBbox,
  layerStats,
} = useMapData()
const {
  active: measureActive,
  result: measureResult,
  points: measurePoints,
  addPoint: addMeasurePoint,
  toggle: toggleMeasure,
  clear: clearMeasure,
} = useMeasure()

const mapRef = ref<InstanceType<typeof WebGisMap> | null>(null)
const basemap = ref<'osm' | 'satelit' | 'terrain' | 'topografi' | 'kosong'>('osm')
const cursor = ref<[number, number] | null>(null)
const selection = ref<MapSelection | null>(null)
const detail = ref<FeatureDetail | null>(null)
const detailLoading = ref(false)
const detailError = ref<string | null>(null)
const fitBbox = ref<BboxTuple | null>(null)
const mapError = ref<string | null>(null)
const mapKey = ref(0)

/** Tata letak sidebar: sembunyikan/ringkas/ubah lebar. */
const mapWrapRef = ref<HTMLElement | null>(null)
const sidebarOpen = ref(true)
const sidebarWidth = ref(320)
const wide = ref(true)
let mediaQuery: MediaQueryList | null = null

/** Kontrol peta tambahan: layar penuh dan lokasi GPS. */
const isFullscreen = ref(false)
const locating = ref(false)
const gpsNotice = ref<string | null>(null)
const lokasiSaya = ref<[number, number] | null>(null)

const asideStyle = computed(() => (wide.value ? { width: `${sidebarWidth.value}px` } : {}))

const session = useSessionStore()
const canWrite = computed(() => session.capabilities.canWrite)
const canReview = computed(() => session.capabilities.canReview)

const anchor = ref<{ x: number; y: number } | null>(null)
const hover = ref<MapHover | null>(null)
const status = ref('')
const mode = ref<MapMode>('browse')

const reviewOpen = ref(false)
const reviewTarget = ref<{ doctype: string; name: string } | null>(null)
const reviewDecision = ref<ReviewDecision | null>(null)
const reviewNotice = ref<string | null>(null)

/** Editor batas plot: titik diklik/direkam, lalu disimpan sebagai Polygon. */
const editingBoundary = ref(false)
const editPoints = ref<LngLat[]>([])
const boundaryNotice = ref<string | null>(null)
const boundaryError = ref<string | null>(null)
const gpsRecording = ref(false)
let gpsWatchId: number | null = null

/** Dialog kualitas data + bulk review. */
const qualityOpen = ref(false)
const qualityNotice = ref<string | null>(null)
const permalinkNotice = ref<string | null>(null)
const penugasanOpen = ref(false)
const penugasanNotice = ref<string | null>(null)

/** Playback rute surveyor: garis rute + titik yang bergerak. */
const routeOpen = ref(false)
const routeData = ref<MapFeatureCollection | null>(null)
const routePoint = ref<LngLat | null>(null)
const geofenceOpen = ref(false)

/** Choropleth analitik per plot. */
const metric = ref<'none' | 'yield' | 'cost' | 'progress'>('none')
const metricValues = ref<Record<string, PlotMetric>>({})
const metricLoading = ref(false)
const metricError = ref<string | null>(null)
const metricOptions = [
  { value: 'none', label: 'Tanpa choropleth' },
  { value: 'yield', label: 'Hasil panen (kg)' },
  { value: 'cost', label: 'Biaya per ha' },
  { value: 'progress', label: 'Progres tanaman (%)' },
]


/** Ringkasan fitur/luas per layer data, untuk panel layer. */
const statsById = computed<Record<string, CollectionStats | null>>(() => {
  const out: Record<string, CollectionStats | null> = {}
  for (const layer of layers.value) out[layer.id] = layerStats(layer.id)
  return out
})

/** Overlay posisi surveyor (opsional; hanya berlangganan saat dinyalakan). */
const surveyorLive = ref(false)
const liveSurveyors = ref<SurveyorLive[]>([])
let liveSubscription: LiveSubscription | null = null

function initials(nama: string): string {
  const parts = nama.trim().split(/\s+/).filter(Boolean)
  return (
    parts
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase() ?? '')
      .join('') || '?'
  )
}

function startSurveyorLive(): void {
  if (liveSubscription) return
  liveSubscription = subscribeSurveyorLive({
    onSnapshot: (items) => {
      liveSurveyors.value = items
    },
    onStatus: () => {},
  })
}

function stopSurveyorLive(): void {
  liveSubscription?.stop()
  liveSubscription = null
  liveSurveyors.value = []
}

function onToggleOverlay(overlay: 'surveyor', value: boolean): void {
  if (overlay !== 'surveyor') return
  surveyorLive.value = value
  if (value) startSurveyorLive()
  else stopSurveyorLive()
}

function metricNumber(item: PlotMetric): number {
  if (metric.value === 'yield') return item.yield_kg
  if (metric.value === 'cost') return item.cost_per_ha
  return item.progress_pct
}

/** Overlay choropleth: geometry plot + nilai metrik + bucket warna. */
const metricOverlay = computed<MapOverlayState | null>(() => {
  if (metric.value === 'none') return null
  const plotLayer = layers.value.find((layer) => layer.id === 'farm_plot')
  const features = plotLayer?.data?.features ?? []
  if (features.length === 0) return null

  const numbers = Object.values(metricValues.value).map((item) => metricNumber(item))
  const max = numbers.length > 0 ? Math.max(...numbers) : 0
  const out: MapFeature[] = []
  for (const feature of features) {
    const name = String((feature.properties as Record<string, unknown> | null)?.name ?? '')
    const item = metricValues.value[name]
    if (!item) continue
    const value = metricNumber(item)
    let bucket = 0
    if (value > 0) {
      bucket =
        metric.value === 'progress'
          ? value < 25
            ? 1
            : value < 50
              ? 2
              : value < 75
                ? 3
                : 4
          : Math.min(4, Math.max(1, Math.ceil((value / (max || 1)) * 4)))
    }
    out.push({
      type: 'Feature',
      properties: { name, label: item.name, value, bucket },
      geometry: feature.geometry,
    } as MapFeature)
  }
  if (out.length === 0) return null
  return {
    id: 'choropleth',
    kind: 'choropleth',
    data: { type: 'FeatureCollection', features: out },
  }
})

const metricLegend = computed(() => {
  if (metric.value === 'none') return []
  const colors = ['#f3f4f6', '#fde68a', '#fbbf24', '#f97316', '#dc2626']
  if (metric.value === 'progress') {
    return ['0%', '<25%', '25–50%', '50–75%', '≥75%'].map((label, index) => ({
      label,
      color: colors[index],
    }))
  }
  return ['0', 'Rendah', 'Menengah', 'Tinggi', 'Sangat tinggi'].map((label, index) => ({
    label,
    color: colors[index],
  }))
})

const overlays = computed<MapOverlayState[]>(() => {
  const result: MapOverlayState[] = []
  if (surveyorLive.value) {
    const features = liveSurveyors.value.flatMap((item) =>
      item.posisi
        ? [
            {
              type: 'Feature' as const,
              properties: {
                surveyor: item.surveyor,
                nama: item.nama,
                inisial: initials(item.nama),
                status_online: item.status_online,
                selected: false,
              },
              geometry: { type: 'Point' as const, coordinates: item.posisi },
            },
          ]
        : [],
    )
    result.push({
      id: 'surveyor',
      kind: 'surveyor',
      data: { type: 'FeatureCollection', features },
    })
  }
  if (lokasiSaya.value) {
    result.push({
      id: 'lokasi-saya',
      kind: 'marker',
      data: {
        type: 'FeatureCollection',
        features: [
          {
            type: 'Feature' as const,
            properties: { nama: 'Lokasi saya' },
            geometry: { type: 'Point' as const, coordinates: lokasiSaya.value },
          },
        ],
      },
    })
  }
  // Alat ukur: verteks + garis (2 titik) atau poligon tertutup (3+ titik).
  const measureFeatures: MapFeature[] = measurePoints.value.map((coord, index) => ({
    type: 'Feature',
    properties: { index: index + 1 },
    geometry: { type: 'Point', coordinates: coord },
  }))
  if (measurePoints.value.length >= 2) {
    const line: [number, number][] =
      measurePoints.value.length >= 3
        ? [...measurePoints.value, measurePoints.value[0]]
        : [...measurePoints.value]
    measureFeatures.push({
      type: 'Feature',
      properties: {},
      geometry: { type: 'LineString', coordinates: line },
    })
  }
  if (measurePoints.value.length >= 3) {
    measureFeatures.push({
      type: 'Feature',
      properties: {},
      geometry: {
        type: 'Polygon',
        coordinates: [[...measurePoints.value, measurePoints.value[0]]],
      },
    })
  }
  result.push({
    id: 'measure',
    kind: 'measure',
    data: { type: 'FeatureCollection', features: measureFeatures },
  })

  // Editor batas: titik + garis + poligon pratinjau (reuse render overlay measure).
  if (editingBoundary.value && editPoints.value.length > 0) {
    const features: MapFeature[] = editPoints.value.map((coord, index) => ({
      type: 'Feature',
      properties: { index: index + 1 },
      geometry: { type: 'Point', coordinates: coord },
    }))
    if (editPoints.value.length >= 2) {
      features.push({
        type: 'Feature',
        properties: {},
        geometry: { type: 'LineString', coordinates: [...editPoints.value] },
      })
    }
    const polygon = toPolygon(editPoints.value)
    if (polygon) {
      features.push({ type: 'Feature', properties: {}, geometry: polygon })
    }
    result.push({
      id: 'boundary-edit',
      kind: 'measure',
      data: { type: 'FeatureCollection', features },
    })
  }

  // Playback rute surveyor: garis rute + marker yang bergerak.
  if (routeData.value) {
    result.push({ id: 'surveyor-route', kind: 'route', data: routeData.value })
  }
  if (routePoint.value) {
    result.push({
      id: 'route-playback',
      kind: 'marker',
      data: pointCollection(routePoint.value),
    })
  }
  if (metricOverlay.value) {
    result.push(metricOverlay.value)
  }
  return result
})

/** Token agar respons detail/SK lama tidak menimpa pilihan terbaru. */
let detailToken = 0
let skToken = 0

const sk = ref('')
const skQuery = ref('')
const skOptions = ref<Array<{ value: string; label: string }>>([
  { value: '', label: 'Semua Farm' },
])
const kondisi = ref('')
const validasi = ref('')
const statusBlok = ref('')
const jenisTanaman = ref('')
const provinsi = ref('')
const kabupaten = ref('')

/** Farm yang sedang dipilih (dropdown atau klik fitur Farm). */
const selectedFarm = computed(() => {
  if (sk.value) return sk.value
  if (selection.value?.layer === 'farm') return selection.value.name
  return ''
})

const kondisiOptions = [
  { value: '', label: 'Semua kondisi' },
  ...layerDef('plant_geotag').legend.map((item) => ({ value: item.label, label: item.label })),
]
const validasiOptions = [
  { value: '', label: 'Semua validasi' },
  ...['Perlu Review', 'Disetujui', 'Ditolak'].map((value) => ({ value, label: value })),
]
const statusBlokOptions = [
  { value: '', label: 'Semua status farm' },
  ...['Active', 'Inactive', 'Fallow'].map((value) => ({ value, label: value })),
]
const jenisOptions = ref<{ value: string; label: string }[]>([
  { value: '', label: 'Semua jenis tanaman' },
])
const provinsiOptions = ref<{ value: string; label: string }[]>([
  { value: '', label: 'Semua provinsi' },
])
const kabupatenOptions = ref<{ value: string; label: string }[]>([
  { value: '', label: 'Semua kabupaten' },
])
/** Tampilan terakhir peta; dipakai saat filter/layer berubah. */
const view = ref<{ bbox: BboxTuple; zoom: number } | null>(null)

function currentView(): { bbox: BboxTuple; zoom: number } {
  return view.value ?? { bbox: DEFAULT_BBOX, zoom: DEFAULT_ZOOM }
}

async function loadSkOptions(): Promise<void> {
  try {
    const rows = (await searchSkList().reload()) as Array<Record<string, unknown>> | null
    const options = (Array.isArray(rows) ? rows : []).map((row) => ({
      value: String(row.name ?? ''),
      label: `${String(row.farm_name ?? row.name ?? '')} — ${String(row.farm_code ?? '')}`,
    }))
    skOptions.value = [{ value: '', label: 'Semua Farm' }, ...options]
  } catch {
    // Daftar SK hanya pelengkap; pencarian tetap bisa dipakai.
  }

  try {
    const rows = await skRegionRows()
    provinsiOptions.value = [
      { value: '', label: 'Semua provinsi' },
      ...distinctValues(rows, 'province').map((value) => ({ value, label: value })),
    ]
    kabupatenOptions.value = [
      { value: '', label: 'Semua lokasi' },
      ...distinctValues(rows, 'location').map((value) => ({ value, label: value })),
    ]
  } catch {
    // Filter wilayah tidak wajib; biarkan opsi default.
  }

  try {
    jenisOptions.value = [
      { value: '', label: 'Semua jenis tanaman' },
      ...(await jenisTanamanOptions()),
    ]
  } catch {
    // Daftar jenis tanaman hanya pelengkap.
  }

}

function onReady(): void {
  mapError.value = null
  view.value = { bbox: DEFAULT_BBOX, zoom: DEFAULT_ZOOM }
  void load(DEFAULT_BBOX, DEFAULT_ZOOM)
}

function onMove(event: MapMoveEvent): void {
  view.value = event
  void load(event.bbox, event.zoom)
}

function onMapError(message: string): void {
  mapError.value = message
}

function retryMap(): void {
  mapError.value = null
  mapKey.value += 1
}

function toggleSidebar(): void {
  sidebarOpen.value = !sidebarOpen.value
}

/** Ubah lebar sidebar (desktop) dengan menyeret pegangan tepi kanan. */
function startResize(event: PointerEvent): void {
  const startX = event.clientX
  const startWidth = sidebarWidth.value
  function move(ev: PointerEvent): void {
    sidebarWidth.value = Math.min(460, Math.max(260, startWidth + (ev.clientX - startX)))
  }
  function up(): void {
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', up)
  }
  window.addEventListener('pointermove', move)
  window.addEventListener('pointerup', up)
}

function toggleFullscreen(): void {
  const el = mapWrapRef.value
  if (!el) return
  if (document.fullscreenElement) void document.exitFullscreen?.()
  else void el.requestFullscreen?.()
}

function onFullscreenChange(): void {
  isFullscreen.value = Boolean(document.fullscreenElement)
}

/** Tampilkan lokasi pengguna. Tidak pernah menandai posisi palsu saat gagal. */
function locateMe(): void {
  if (typeof navigator === 'undefined' || !navigator.geolocation) {
    gpsNotice.value = 'Perangkat tidak mendukung geolokasi.'
    return
  }
  locating.value = true
  gpsNotice.value = null
  navigator.geolocation.getCurrentPosition(
    (position) => {
      locating.value = false
      const coord: [number, number] = [position.coords.longitude, position.coords.latitude]
      lokasiSaya.value = coord
      mapRef.value?.flyTo?.(coord, 15)
    },
    (error) => {
      locating.value = false
      gpsNotice.value =
        error.code === error.PERMISSION_DENIED ? 'Izin lokasi ditolak.' : 'Lokasi tidak tersedia.'
    },
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

function syncWide(event: MediaQueryList | MediaQueryListEvent): void {
  wide.value = event.matches
}

/** Kembalikan kamera ke tampilan awal Indonesia dan muat ulang data view itu. */
function resetView(): void {
  skToken += 1
  const bbox: BboxTuple = [...DEFAULT_BBOX]
  view.value = { bbox, zoom: DEFAULT_ZOOM }
  // Array baru agar `fitBbox` watcher tetap terpicu pada reset berikutnya.
  fitBbox.value = bbox
  mapRef.value?.resetView?.()
  void load(bbox, DEFAULT_ZOOM)
}

async function loadDetail(target: MapSelection): Promise<void> {
  const myToken = ++detailToken
  selection.value = target
  detail.value = null
  detailError.value = null
  reviewNotice.value = null
  detailLoading.value = true
  try {
    const result = await getFeatureDetail(target.doctype, target.name)
    if (myToken !== detailToken) return
    detail.value = result
  } catch (error) {
    if (myToken !== detailToken) return
    detailError.value = friendlyError(error, 'Gagal memuat detail fitur')
  } finally {
    if (myToken === detailToken) detailLoading.value = false
  }
}

function closeDetail(): void {
  detailToken += 1
  selection.value = null
  detail.value = null
  detailError.value = null
  detailLoading.value = false
  hover.value = null
  reviewNotice.value = null
  anchor.value = null
}

function retryDetail(): void {
  if (selection.value) void loadDetail(selection.value)
}

function onMapClick(lngLat?: [number, number]): void {
  if (editingBoundary.value) {
    if (lngLat) editPoints.value = [...editPoints.value, lngLat]
    return
  }
  closeDetail()
}

function selectedPlotFeature(): MapFeature | null {
  const sel = selection.value
  if (!sel || sel.layer !== 'farm_plot') return null
  const data = layers.value.find((layer) => layer.id === 'farm_plot')?.data
  const feature = data?.features.find(
    (item) => (item.properties as Record<string, unknown> | null)?.name === sel.name,
  )
  return (feature as MapFeature | undefined) ?? null
}

function startEditBoundary(): void {
  const feature = selectedPlotFeature()
  if (!feature) {
    boundaryError.value = 'Pilih batas plot dulu, lalu tekan Edit batas.'
    return
  }
  editPoints.value = ringFromGeometry(feature.geometry)
  editingBoundary.value = true
  mode.value = 'edit-boundary'
  boundaryNotice.value = null
  boundaryError.value = null
}

function stopGps(): void {
  gpsRecording.value = false
  if (gpsWatchId !== null && typeof navigator !== 'undefined') {
    navigator.geolocation.clearWatch(gpsWatchId)
    gpsWatchId = null
  }
}

function stopEditBoundary(): void {
  stopGps()
  editingBoundary.value = false
  editPoints.value = []
  mode.value = 'browse'
}

function undoEditPoint(): void {
  editPoints.value = editPoints.value.slice(0, -1)
}

function clearEditPoints(): void {
  editPoints.value = []
}

function toggleGps(): void {
  if (gpsRecording.value) {
    stopGps()
    return
  }
  if (typeof navigator === 'undefined' || !navigator.geolocation) {
    boundaryError.value = 'Perangkat tidak mendukung geolokasi.'
    return
  }
  gpsRecording.value = true
  gpsWatchId = navigator.geolocation.watchPosition(
    (position) => {
      editPoints.value = [
        ...editPoints.value,
        [position.coords.longitude, position.coords.latitude],
      ]
    },
    () => {
      boundaryError.value = 'Gagal membaca GPS.'
      stopGps()
    },
    { enableHighAccuracy: true, maximumAge: 1000, timeout: 10000 },
  )
}

async function saveEditBoundary(): Promise<void> {
  const target = selection.value
  if (!target || target.layer !== 'farm_plot') return
  const polygon = toPolygon(editPoints.value)
  if (!polygon) {
    boundaryError.value = 'Minimal 3 titik untuk membentuk polygon.'
    return
  }
  boundaryError.value = null
  try {
    const result = await saveBoundary('Farm Plot', target.name, polygon)
    boundaryNotice.value =
      result.warnings.length > 0
        ? `Batas tersimpan. ${result.warnings.join(' ')}`
        : 'Batas plot tersimpan.'
    stopEditBoundary()
    await reload()
  } catch (error) {
    boundaryError.value = friendlyError(error, 'Gagal menyimpan batas')
  }
}

function onLegendSelect(id: MapLayerId, label: string): void {
  const def = layerDef(id)
  if (!def.colorField) return
  const current = def.colorField === 'kondisi' ? kondisi.value : status.value
  const next = current === label ? '' : label
  if (def.colorField === 'kondisi') kondisi.value = next
  else status.value = next
  onFilterChange(def.colorField, next)
}

/** Zoom kamera ke sebaran data layer yang sedang termuat. */
function onZoomLayer(id: MapLayerId): void {
  const bbox = layerBbox(id)
  if (!bbox) return
  fitBbox.value = bbox
  mapRef.value?.fitBbox(bbox)
}

function clearLegendFilter(field: 'kondisi' | 'status'): void {
  if (field === 'kondisi') kondisi.value = ''
  else status.value = ''
  onFilterChange(field, '')
}

function openReview(decision: ReviewDecision): void {
  if (!canReview.value || selection.value?.layer !== 'plant_geotag') return
  reviewTarget.value = { doctype: 'Plant Geotag', name: selection.value.name }
  reviewDecision.value = decision
  reviewOpen.value = true
}

async function onReviewDone(): Promise<void> {
  reviewOpen.value = false
  await reload()
  if (selection.value) await loadDetail(selection.value)
  reviewNotice.value = 'Status validasi diperbarui'
}

async function onQualityDone(updated: number): Promise<void> {
  qualityNotice.value = updated > 0 ? `${updated} validasi diperbarui` : 'Tidak ada perubahan'
  await reload()
}

function openPenugasan(): void {
  if (!selectedFarm.value) {
    penugasanNotice.value = 'Pilih Farm dulu.'
    return
  }
  penugasanNotice.value = null
  penugasanOpen.value = true
}

function onPenugasanDone(): void {
  penugasanNotice.value = 'Penugasan dibuat.'
}

function onRoutePick(payload: {
  route: MapFeatureCollection | null
  point: LngLat | null
}): void {
  routeData.value = payload.route
  routePoint.value = payload.point
}

async function onMetric(value: unknown): Promise<void> {
  const next = String(value ?? 'none') as 'none' | 'yield' | 'cost' | 'progress'
  metric.value = next
  metricError.value = null
  if (next === 'none') {
    metricValues.value = {}
    return
  }
  setVisible('farm_plot', true)
  void reload()
  metricLoading.value = true
  try {
    const result = await getPlotMetrics(sk.value || '')
    const mapped: Record<string, PlotMetric> = {}
    for (const item of result.plots) mapped[item.id] = item
    metricValues.value = mapped
  } catch (error) {
    metricError.value = friendlyError(error, 'Gagal memuat metrik')
  } finally {
    metricLoading.value = false
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') closeDetail()
}

async function onSelectSk(value: string): Promise<void> {
  const myToken = ++skToken
  sk.value = value
  setSk(value || null)
  // Batalkan permintaan detail yang masih berjalan agar respons lama tidak
  // mendarat tanpa seleksi.
  closeDetail()

  let bbox: BboxTuple | null = DEFAULT_BBOX
  if (value) {
    try {
      bbox = await skExtent(value)
    } catch {
      bbox = null
    }
  }
  if (myToken !== skToken) return

  // SK tanpa blok (atau gagal extent): jangan biarkan data SK lama tampil —
  // layer sudah terfilter, jadi muat ulang pada tampilan terakhir.
  if (!bbox) {
    const current = currentView()
    await load(current.bbox, current.zoom)
    return
  }

  const zoom = value ? SK_ZOOM : DEFAULT_ZOOM
  fitBbox.value = bbox
  view.value = { bbox, zoom }
  mapRef.value?.fitBbox(bbox)
  await load(bbox, zoom)
  if (metric.value !== 'none') void onMetric(metric.value)
}

function onSearchSelect(result: { name: string; farm_name: string }): void {
  skQuery.value = result.farm_name
  void onSelectSk(result.name)
}

function onLayerToggle(id: MapLayerId, value: unknown): void {
  const visible = Boolean(value)
  setVisible(id, visible)
  if (visible) {
    const { bbox, zoom } = currentView()
    void load(bbox, zoom)
  }
}

function onOpacityLayer(id: MapLayerId, percent: number): void {
  if (!Number.isFinite(percent)) return
  setOpacity(id, Math.min(1, Math.max(0, percent / 100)))
}

function onFilterChange(field: string, value: string): void {
  setExtraFilter(field, value)
  // Bersihkan cache agar hasil filter tidak tertukar dengan tampilan sebelumnya;
  // reload memakai bbox/zoom terakhir yang benar-benar diminta.
  void reload()
}

function onKondisi(value: unknown): void {
  kondisi.value = String(value ?? '')
  onFilterChange('kondisi', kondisi.value)
}

function onValidasi(value: unknown): void {
  validasi.value = String(value ?? '')
  onFilterChange('status_validasi', validasi.value)
}

function onSkSelect(value: unknown): void {
  void onSelectSk(String(value ?? ''))
}

function onStatusBlok(value: unknown): void {
  statusBlok.value = String(value ?? '')
  onFilterChange('status', statusBlok.value)
}

function onJenis(value: unknown): void {
  jenisTanaman.value = String(value ?? '')
  onFilterChange('crop', jenisTanaman.value)
}

/** Terapkan filter wilayah/DAS: cari SK yang cocok lalu batasi layer peta. */
async function applyRegionScope(): Promise<void> {
  const filters: ListFilter[] = []
  if (provinsi.value) filters.push(['province', '=', provinsi.value])
  if (kabupaten.value) filters.push(['location', '=', kabupaten.value])

  if (!filters.length) {
    setSkScope(null)
    await reload()
    return
  }
  try {
    setSkScope(await skNamesMatching(filters))
  } catch {
    setSkScope([])
  }
  await reload()
}

function onProvinsi(value: unknown): void {
  provinsi.value = String(value ?? '')
  void applyRegionScope()
}

function onKabupaten(value: unknown): void {
  kabupaten.value = String(value ?? '')
  void applyRegionScope()
}

function resetWilayah(): void {
  provinsi.value = ''
  kabupaten.value = ''
  void applyRegionScope()
}

function stamp(): string {
  return new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')
}

function onDateFrom(event: Event): void {
  setDateRange((event.target as HTMLInputElement).value, dateTo.value)
  void reload()
}

function onDateTo(event: Event): void {
  setDateRange(dateFrom.value, (event.target as HTMLInputElement).value)
  void reload()
}

function resetDate(): void {
  setDateRange('', '')
  void reload()
}

function exportPngFile(): void {
  const url = mapRef.value?.exportPng?.()
  if (url) downloadDataUrl(`peta-${stamp()}.png`, url)
}

function exportGeoJson(): void {
  download(`peta-${stamp()}.geojson`, toGeoJson(layers.value), 'application/geo+json')
}

function exportCsv(): void {
  download(`peta-${stamp()}.csv`, toCsv(layers.value), 'text/csv')
}

function printMap(): void {
  const url = mapRef.value?.exportPng?.()
  if (url) printLayers(url, layers.value)
}

/** Terapkan filter/layer dari URL saat halaman dibuka (tautan yang dibagikan). */
function applyInitialState(): void {
  const state = decodeState(window.location.search)
  if (state.sk) {
    sk.value = state.sk
    setSk(state.sk)
  }
  provinsi.value = state.provinsi
  kabupaten.value = state.kabupaten
  statusBlok.value = state.status
  kondisi.value = state.kondisi
  validasi.value = state.validasi
  jenisTanaman.value = state.crop
  if (state.status) setExtraFilter('status', state.status)
  if (state.kondisi) setExtraFilter('kondisi', state.kondisi)
  if (state.validasi) setExtraFilter('status_validasi', state.validasi)
  if (state.crop) setExtraFilter('crop', state.crop)
  setDateRange(state.dateFrom, state.dateTo)
  if (state.provinsi || state.kabupaten) void applyRegionScope()
  if (state.layers.length > 0) {
    const wanted = new Set(state.layers)
    for (const layer of layers.value) setVisible(layer.id, wanted.has(layer.id))
  }
}

/** Salin URL berisi state filter/layer saat ini; address bar ikut diperbarui. */
async function copyPermalink(): Promise<void> {
  const query = encodeState({
    sk: sk.value,
    provinsi: provinsi.value,
    kabupaten: kabupaten.value,
    status: statusBlok.value,
    kondisi: kondisi.value,
    validasi: validasi.value,
    crop: jenisTanaman.value,
    dateFrom: dateFrom.value,
    dateTo: dateTo.value,
    layers: layers.value.filter((layer) => layer.visible).map((layer) => layer.id),
  })
  const url = `${window.location.origin}${window.location.pathname}${query ? `?${query}` : ''}`
  window.history.replaceState(null, '', url)
  try {
    await navigator.clipboard?.writeText(url)
    permalinkNotice.value = 'Tautan disalin ke clipboard'
  } catch {
    permalinkNotice.value = 'Tautan diperbarui di address bar'
  }
}

onMounted(() => {
  applyInitialState()
  void loadSkOptions()
  window.addEventListener('keydown', onKeydown)
  document.addEventListener('fullscreenchange', onFullscreenChange)
  if (typeof window.matchMedia === 'function') {
    mediaQuery = window.matchMedia('(min-width: 1024px)')
    wide.value = mediaQuery.matches
    mediaQuery.addEventListener?.('change', syncWide)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  mediaQuery?.removeEventListener?.('change', syncWide)
  stopSurveyorLive()
  stopGps()
})
</script>

<template>
  <div
    class="flex h-[calc(100vh-8rem)] min-h-[480px] flex-col overflow-hidden rounded-lg border border-gray-200 bg-white lg:flex-row"
  >
    <aside
      v-show="sidebarOpen"
      :style="asideStyle"
      class="relative w-full shrink-0 space-y-5 overflow-y-auto border-b border-gray-200 p-4 lg:h-full lg:border-b-0 lg:border-r"
    >
      <div class="flex justify-end gap-2">
        <button
          type="button"
          class="rounded border border-gray-300 px-2 py-0.5 text-[11px] font-medium text-gray-600 hover:bg-gray-50"
          aria-label="Salin tautan peta"
          @click="copyPermalink"
        >
          Salin tautan
        </button>
        <button
          type="button"
          class="rounded border border-gray-300 px-2 py-0.5 text-[11px] font-medium text-gray-600 hover:bg-gray-50"
          aria-label="Sembunyikan panel"
          @click="toggleSidebar"
        >
          Sembunyikan
        </button>
      </div>
      <p v-if="permalinkNotice" role="status" class="text-right text-[11px] text-green-700">
        {{ permalinkNotice }}
      </p>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Layer</h2>
        <div class="mt-3">
          <LayerPanel
            :layers="layers"
            :stats-by-id="statsById"
            :surveyor-live="surveyorLive"
            :loading="layersLoading"
            @toggle-layer="onLayerToggle"
            @opacity-layer="onOpacityLayer"
            @zoom-layer="onZoomLayer"
            @legend-select="onLegendSelect"
            @toggle-overlay="onToggleOverlay"
          />
        </div>
      </section>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Filter</h2>
        <div class="mt-3 space-y-3">
          <SearchBox v-model="skQuery" @select="onSearchSelect" />
          <Select
            :model-value="sk"
            :options="skOptions"
            aria-label="Pilih Farm"
            @update:model-value="onSkSelect"
          />
          <Select
            :model-value="statusBlok"
            :options="statusBlokOptions"
            aria-label="Status farm"
            @update:model-value="onStatusBlok"
          />
          <Select
            :model-value="kondisi"
            :options="kondisiOptions"
            aria-label="Kondisi tanaman"
            @update:model-value="onKondisi"
          />
          <Select
            :model-value="validasi"
            :options="validasiOptions"
            aria-label="Validasi tanaman"
            @update:model-value="onValidasi"
          />
          <Select
            :model-value="jenisTanaman"
            :options="jenisOptions"
            aria-label="Crop"
            @update:model-value="onJenis"
          />
          <Select
            :model-value="provinsi"
            :options="provinsiOptions"
            aria-label="Provinsi"
            @update:model-value="onProvinsi"
          />
          <Select
            :model-value="kabupaten"
            :options="kabupatenOptions"
            aria-label="Lokasi"
            @update:model-value="onKabupaten"
          />
          <div class="grid grid-cols-2 gap-2">
            <label class="text-[11px] text-gray-500">
              Tanggal dari
              <input
                type="date"
                class="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
                :value="dateFrom"
                aria-label="Tanggal dari"
                @change="onDateFrom"
              />
            </label>
            <label class="text-[11px] text-gray-500">
              Tanggal sampai
              <input
                type="date"
                class="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
                :value="dateTo"
                aria-label="Tanggal sampai"
                @change="onDateTo"
              />
            </label>
          </div>
          <button
            v-if="dateFrom || dateTo"
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="resetDate"
          >
            Reset tanggal
          </button>
          <button
            v-if="provinsi || kabupaten"
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="resetWilayah"
          >
            Reset filter wilayah
          </button>
          <button
            v-if="canWrite"
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
            :disabled="!selectedFarm"
            @click="openPenugasan"
          >
            Buat Penugasan
          </button>
          <p v-if="penugasanNotice" class="text-xs text-green-700">{{ penugasanNotice }}</p>
          <button
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="routeOpen = true"
          >
            Rute Surveyor
          </button>
          <button
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="geofenceOpen = true"
          >
            Geofence
          </button>
        </div>
      </section>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Analitik</h2>
        <div class="mt-3 space-y-2">
          <Select
            :model-value="metric"
            :options="metricOptions"
            aria-label="Metrik choropleth"
            @update:model-value="onMetric"
          />
          <p v-if="metricLoading" class="text-[11px] text-gray-500">Memuat metrik…</p>
          <p v-if="metricError" class="text-xs text-red-600">{{ metricError }}</p>
          <ul v-if="metric !== 'none'" class="space-y-0.5">
            <li
              v-for="item in metricLegend"
              :key="item.label"
              class="flex items-center gap-1.5 text-[11px] text-gray-600"
            >
              <span
                class="inline-block size-3 rounded-sm border border-black/10"
                :style="{ backgroundColor: item.color }"
              />
              <span>{{ item.label }}</span>
            </li>
          </ul>
        </div>
      </section>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Kualitas Data</h2>
        <div class="mt-3 space-y-2">
          <button
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="qualityOpen = true"
          >
            Periksa kualitas data
          </button>
          <p v-if="qualityNotice" role="status" class="text-xs text-green-700">
            {{ qualityNotice }}
          </p>
        </div>
      </section>

      <section v-if="selection">
        <h2 class="text-sm font-semibold text-gray-900">Data</h2>
        <div class="mt-3">
          <FeaturePanel
            :detail="detail"
            :loading="detailLoading"
            :error="detailError"
            :can-write="canWrite"
            :can-review="canReview"
            :target="selection"
            @review="openReview"
          />
          <div
            v-if="selection?.layer === 'farm_plot' && canWrite"
            class="mt-3 space-y-2 border-t border-gray-100 pt-3"
          >
            <button
              v-if="!editingBoundary"
              type="button"
              class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
              @click="startEditBoundary"
            >
              Edit batas plot
            </button>
            <template v-else>
              <p class="text-[11px] text-gray-500">
                Klik peta untuk menambah titik, atau rekam GPS. Titik: {{ editPoints.length }}
              </p>
              <div class="flex flex-wrap gap-1">
                <button type="button" class="rounded border border-gray-300 px-2 py-1 text-[11px] hover:bg-gray-50" @click="undoEditPoint">
                  Undo
                </button>
                <button type="button" class="rounded border border-gray-300 px-2 py-1 text-[11px] hover:bg-gray-50" @click="clearEditPoints">
                  Kosongkan
                </button>
                <button type="button" class="rounded border border-gray-300 px-2 py-1 text-[11px] hover:bg-gray-50" @click="toggleGps">
                  {{ gpsRecording ? 'Stop GPS' : 'Rekam GPS' }}
                </button>
                <button type="button" class="rounded bg-green-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-green-700" @click="saveEditBoundary">
                  Simpan
                </button>
                <button type="button" class="rounded border border-gray-300 px-2 py-1 text-[11px] hover:bg-gray-50" @click="stopEditBoundary">
                  Batal
                </button>
              </div>
              <p v-if="boundaryError" class="text-xs text-red-600">{{ boundaryError }}</p>
            </template>
            <p v-if="boundaryNotice" role="status" class="text-xs text-green-700">
              {{ boundaryNotice }}
            </p>
          </div>
          <p v-if="reviewNotice" role="status" class="mt-2 text-xs text-green-700">
            {{ reviewNotice }}
          </p>
        </div>
      </section>

      <div
        v-if="wide"
        class="absolute inset-y-0 right-0 hidden w-1 cursor-col-resize bg-transparent hover:bg-gray-200 lg:block"
        role="separator"
        aria-label="Ubah lebar panel"
        @pointerdown.prevent="startResize"
      />
    </aside>

    <div ref="mapWrapRef" class="relative min-h-0 flex-1">
      <button
        v-if="!sidebarOpen"
        type="button"
        class="absolute left-3 top-3 z-10 rounded-md border border-gray-300 bg-white/95 px-2.5 py-1 text-xs font-medium text-gray-700 shadow hover:bg-gray-50"
        aria-label="Tampilkan panel"
        @click="toggleSidebar"
      >
        Panel
      </button>
      <WebGisMap
        :key="mapKey"
        ref="mapRef"
        class="h-full w-full"
        :layers="layers"
        :overlays="overlays"
        :basemap="basemap"
        :fit-bbox="fitBbox"
        :selected="selection"
        :measure="measureActive"
        :mode="mode"
        @ready="onReady"
        @move="onMove"
        @feature-click="loadDetail"
        @feature-hover="hover = $event"
        @anchor="anchor = $event"
        @map-click="onMapClick"
        @cursor="cursor = $event"
        @measure-click="addMeasurePoint"
        @error="onMapError"
      />

      <MapPopup
        :target="selection"
        :detail="detail"
        :loading="detailLoading"
        :error="detailError"
        :anchor="anchor"
        :can-write="canWrite"
        :can-review="canReview"
        @close="closeDetail"
        @retry="retryDetail"
        @review="openReview"
      />

      <MapLegendOverlay :layers="layers" />

      <div
        v-if="hover"
        class="pointer-events-none absolute z-10 max-w-48 truncate rounded bg-gray-900/90 px-2 py-0.5 text-xs text-white shadow"
        :style="{ left: `${hover.point.x}px`, top: `${hover.point.y}px` }"
      >
        {{ hover.selection.label ?? hover.selection.name }}
      </div>

      <div v-if="kondisi || status" class="absolute left-3 top-24 z-10 flex flex-wrap gap-1">
        <button
          v-if="kondisi"
          type="button"
          class="rounded bg-white/95 px-2 py-1 text-xs text-gray-700 shadow"
          @click="clearLegendFilter('kondisi')"
        >
          Filter legenda: {{ kondisi }} ×
        </button>
        <button
          v-if="status"
          type="button"
          class="rounded bg-white/95 px-2 py-1 text-xs text-gray-700 shadow"
          @click="clearLegendFilter('status')"
        >
          Filter legenda: {{ status }} ×
        </button>
      </div>

      <div class="absolute left-3 top-14 z-10 w-44">
        <BasemapSwitch v-model="basemap" />
      </div>

      <div
        data-map-footer
        class="absolute inset-x-3 bottom-12 z-10 flex flex-wrap items-center justify-between gap-2 rounded-md bg-white/95 px-3 py-2 shadow"
      >
        <div class="flex items-center gap-3">
          <CursorCoord :lng-lat="cursor" />
          <button
            type="button"
            class="rounded-md border border-gray-300 px-2.5 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="resetView"
          >
            Reset tampilan
          </button>
        </div>
        <div class="flex items-center gap-3">
          <MapExtras
            :fullscreen="isFullscreen"
            :locating="locating"
            @locate="locateMe"
            @toggle-fullscreen="toggleFullscreen"
          />
          <MapExport
            @png="exportPngFile"
            @geojson="exportGeoJson"
            @csv="exportCsv"
            @print="printMap"
          />
          <MeasureTool
            :active="measureActive"
            :result="measureResult"
            @toggle="toggleMeasure"
            @clear="clearMeasure"
          />
        </div>
      </div>

      <p
        v-if="gpsNotice"
        role="status"
        class="absolute left-1/2 top-14 z-10 -translate-x-1/2 rounded-md bg-white/95 px-3 py-1.5 text-xs text-gray-700 shadow"
      >
        {{ gpsNotice }}
      </p>

      <p
        v-if="layersLoading"
        class="absolute right-3 top-3 z-10 rounded-md bg-white/95 px-2 py-1 text-xs text-gray-600 shadow"
      >
        Memuat layer…
      </p>

      <p
        v-if="layersError"
        class="absolute inset-x-16 top-3 z-10 rounded-md bg-red-50 px-3 py-1.5 text-center text-xs text-red-700 shadow"
        role="alert"
      >
        {{ layersError }}
      </p>

      <div
        v-if="mapError"
        class="absolute inset-0 z-20 flex flex-col items-center justify-center gap-3 bg-white/90 p-6 text-center"
      >
        <p class="text-sm text-red-600">{{ mapError }}</p>
        <button
          type="button"
          class="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
          @click="retryMap"
        >
          Coba lagi
        </button>
      </div>
    </div>

    <ReviewDialog
      v-model="reviewOpen"
      :target="reviewTarget"
      :default-decision="reviewDecision"
      @done="onReviewDone"
    />

    <QualityDialog v-model="qualityOpen" :can-review="canReview" @done="onQualityDone" />

    <PenugasanDialog
      v-model="penugasanOpen"
      :farm="selectedFarm"
      :wilayah="kabupaten"
      @done="onPenugasanDone"
    />

    <RouteDialog v-model="routeOpen" @pick="onRoutePick" />

    <GeofenceDialog v-model="geofenceOpen" />

  </div>
</template>