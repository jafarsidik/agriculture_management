<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Select } from 'frappe-ui'
import WebGisMap from '@/components/webgis/WebGisMap.vue'
import FeaturePanel from '@/components/webgis/FeaturePanel.vue'
import LayerPanel from '@/components/webgis/LayerPanel.vue'
import MapPopup from '@/components/webgis/MapPopup.vue'
import ReviewDialog from '@/components/webgis/ReviewDialog.vue'
import WaypointDialog from '@/components/webgis/WaypointDialog.vue'
import BasemapSwitch from '@/components/webgis/controls/BasemapSwitch.vue'
import CursorCoord from '@/components/webgis/controls/CursorCoord.vue'
import MapExtras from '@/components/webgis/controls/MapExtras.vue'
import MeasureTool from '@/components/webgis/controls/MeasureTool.vue'
import NdviPanel from '@/components/webgis/controls/NdviPanel.vue'
import SearchBox from '@/components/webgis/controls/SearchBox.vue'
import SpatialQuery from '@/components/webgis/controls/SpatialQuery.vue'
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
  SpatialHit,
  SpatialMode,
} from '@/components/webgis/types'
import {
  getFeatureDetail,
  type FeatureDetail,
  type MapFeature,
  type MapLayerId,
  type ReviewDecision,
} from '@/api/gis'
import {
  subscribeSurveyorLive,
  type LiveSubscription,
  type SurveyorLive,
} from '@/api/monitoring'
import { searchSkList, skExtent, skRegionRows, distinctValues, skNamesMatching, jenisTanamanOptions, blokPelaksanaOptions } from '@/api/sk'
import { waypointPosition } from '@/api/waypoint'
import { useSessionStore } from '@/stores/session'
import { friendlyError } from '@/utils/errors'
import type { CollectionStats } from '@/utils/geojson'
import {
  featureCentroid,
  featureName,
  featuresContaining,
  featuresWithin,
} from '@/utils/spatial'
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
const compact = ref(false)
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

/** Kueri spasial sisi klien atas fitur yang sudah dimuat pada tampilan ini. */
const spatialMode = ref<SpatialMode | null>(null)
const spatialRadius = ref(500)
const spatialPoint = ref<[number, number] | null>(null)
const spatialResults = ref<SpatialHit[]>([])
const spatialHint = ref<string | null>(null)
/** Layer titik yang dipakai mode "sekitar" (poligon tidak punya satu titik). */
const POINT_LAYERS: MapLayerId[] = ['tanaman', 'waypoint']

const reviewOpen = ref(false)
const reviewTarget = ref<{ doctype: string; name: string } | null>(null)
const reviewDecision = ref<ReviewDecision | null>(null)
const reviewNotice = ref<string | null>(null)

const waypointDialogOpen = ref(false)
const waypointMode = ref<'create' | 'move'>('create')
const waypointPos = ref<[number, number] | null>(null)
const movingName = ref('')
const movingFrom = ref<[number, number] | null>(null)
const waypointPosisi = computed<[number, number]>(() => waypointPos.value ?? [0, 0])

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
  return result
})

/** Token agar respons detail/SK lama tidak menimpa pilihan terbaru. */
let detailToken = 0
let skToken = 0

const sk = ref('')
const skQuery = ref('')
const skOptions = ref<Array<{ value: string; label: string }>>([
  { value: '', label: 'Semua SK' },
])
const kondisi = ref('')
const validasi = ref('')
const statusBlok = ref('')
const jenisTanaman = ref('')
const provinsi = ref('')
const kabupaten = ref('')
const kecamatan = ref('')
const desa = ref('')
const namaDas = ref('')
const subDas = ref('')
const pelaksana = ref('')

const kondisiOptions = [
  { value: '', label: 'Semua kondisi' },
  ...layerDef('tanaman').legend.map((item) => ({ value: item.label, label: item.label })),
]
const validasiOptions = [
  { value: '', label: 'Semua validasi' },
  ...['Perlu Review', 'Disetujui', 'Ditolak'].map((value) => ({ value, label: value })),
]
const statusBlokOptions = [
  { value: '', label: 'Semua status blok' },
  ...['Belum Ditanam', 'Sedang Ditanam', 'Selesai'].map((value) => ({ value, label: value })),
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
const kecamatanOptions = ref<{ value: string; label: string }[]>([
  { value: '', label: 'Semua kecamatan' },
])
const desaOptions = ref<{ value: string; label: string }[]>([{ value: '', label: 'Semua desa' }])
const dasOptions = ref<{ value: string; label: string }[]>([{ value: '', label: 'Semua DAS' }])
const subDasOptions = ref<{ value: string; label: string }[]>([
  { value: '', label: 'Semua sub-DAS' },
])
const pelaksanaOptions = ref<{ value: string; label: string }[]>([
  { value: '', label: 'Semua pelaksana' },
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
      label: `${String(row.nomor_sk ?? row.name ?? '')} — ${String(row.nama_das ?? '')}`,
    }))
    skOptions.value = [{ value: '', label: 'Semua SK' }, ...options]
  } catch {
    // Daftar SK hanya pelengkap; pencarian tetap bisa dipakai.
  }

  try {
    const rows = await skRegionRows()
    provinsiOptions.value = [
      { value: '', label: 'Semua provinsi' },
      ...distinctValues(rows, 'provinsi').map((value) => ({ value, label: value })),
    ]
    kabupatenOptions.value = [
      { value: '', label: 'Semua kabupaten' },
      ...distinctValues(rows, 'kabupaten').map((value) => ({ value, label: value })),
    ]
    kecamatanOptions.value = [
      { value: '', label: 'Semua kecamatan' },
      ...distinctValues(rows, 'kecamatan').map((value) => ({ value, label: value })),
    ]
    desaOptions.value = [
      { value: '', label: 'Semua desa' },
      ...distinctValues(rows, 'desa').map((value) => ({ value, label: value })),
    ]
    dasOptions.value = [
      { value: '', label: 'Semua DAS' },
      ...distinctValues(rows, 'nama_das').map((value) => ({ value, label: value })),
    ]
    subDasOptions.value = [
      { value: '', label: 'Semua sub-DAS' },
      ...distinctValues(rows, 'sub_das').map((value) => ({ value, label: value })),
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

  try {
    pelaksanaOptions.value = [
      { value: '', label: 'Semua pelaksana' },
      ...(await blokPelaksanaOptions()),
    ]
  } catch {
    // Daftar pelaksana hanya pelengkap.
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

function onMapClick(lngLat: [number, number]): void {
  if (mode.value === 'add-waypoint' || mode.value === 'move-waypoint') {
    waypointPos.value = lngLat
    waypointDialogOpen.value = true
    return
  }
  if (mode.value === 'spatial') {
    runSpatialQuery(lngLat)
    return
  }
  if (mode.value === 'browse') closeDetail()
}

/** Jalankan kueri spasial atas fitur yang sudah dimuat (tidak memuat data baru). */
function runSpatialQuery(point: [number, number]): void {
  spatialPoint.value = point
  const hits: SpatialHit[] = []
  for (const layer of layers.value) {
    const data = layer.data
    if (!layer.visible || !data) continue
    if (spatialMode.value === 'identify') {
      for (const feature of featuresContaining(data.features, point)) {
        hits.push({
          layer: layer.id,
          name: featureName(feature),
          doctype: layerDef(layer.id).doctype,
          lngLat: featureCentroid(feature) ?? point,
        })
      }
    } else if (spatialMode.value === 'nearby' && POINT_LAYERS.includes(layer.id)) {
      for (const item of featuresWithin(data.features, point, spatialRadius.value)) {
        hits.push({
          layer: layer.id,
          name: featureName(item.feature),
          doctype: layerDef(layer.id).doctype,
          lngLat: featureCentroid(item.feature) ?? point,
          distanceMeters: item.distanceMeters,
        })
      }
    }
  }
  spatialResults.value = hits
}

function onSpatialMode(next: SpatialMode | null): void {
  spatialMode.value = next
  spatialResults.value = []
  spatialPoint.value = null
  spatialHint.value =
    next === 'nearby' ? 'Fitur titik (tanaman, waypoint) yang termuat pada radius ini.' : null
  mode.value = next ? 'spatial' : 'browse'
  if (next) closeDetail()
}

function onSpatialRadius(meters: number): void {
  spatialRadius.value = meters
  if (spatialPoint.value) runSpatialQuery(spatialPoint.value)
}

function clearSpatial(): void {
  spatialMode.value = null
  spatialResults.value = []
  spatialPoint.value = null
  spatialHint.value = null
  if (mode.value === 'spatial') mode.value = 'browse'
}

function onSpatialSelect(hit: SpatialHit): void {
  mapRef.value?.flyTo?.(hit.lngLat, 16)
  void loadDetail({
    layer: hit.layer,
    name: hit.name,
    doctype: hit.doctype,
    lngLat: hit.lngLat,
    featureId: hit.name,
  })
}

function startAddWaypoint(): void {
  if (!canWrite.value) return
  mode.value = 'add-waypoint'
  closeDetail()
  waypointMode.value = 'create'
  movingName.value = ''
  movingFrom.value = null
  waypointPos.value = null
  waypointDialogOpen.value = false
}

function startMoveWaypoint(): void {
  if (!canWrite.value || selection.value?.layer !== 'waypoint') return
  waypointMode.value = 'move'
  movingName.value = selection.value.name
  movingFrom.value = selection.value.lngLat ?? null
  mode.value = 'move-waypoint'
  waypointPos.value = null
  waypointDialogOpen.value = false
  closeDetail()
}

function cancelMode(): void {
  mode.value = 'browse'
  waypointDialogOpen.value = false
  waypointPos.value = null
  movingFrom.value = null
  spatialMode.value = null
  spatialResults.value = []
  spatialPoint.value = null
  spatialHint.value = null
}

async function onWaypointDone(record: Record<string, unknown>): Promise<void> {
  const name = String(record.name ?? record.kode ?? '')
  const pos = waypointPosition(record, waypointPos.value)
  mode.value = 'browse'
  waypointDialogOpen.value = false
  waypointPos.value = null
  movingFrom.value = null
  // Layer waypoint bisa sedang tidak tampak; pastikan data baru ikut dimuat.
  setVisible('waypoint', true)
  await reload()
  if (pos) mapRef.value?.flyTo?.(pos, 14)
  if (name && pos) {
    await loadDetail({
      layer: 'waypoint',
      name,
      doctype: 'Waypoint',
      lngLat: pos,
      featureId: name,
    })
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
  if (!canReview.value || selection.value?.layer !== 'tanaman') return
  reviewTarget.value = { doctype: 'Tanaman', name: selection.value.name }
  reviewDecision.value = decision
  reviewOpen.value = true
}

async function onReviewDone(): Promise<void> {
  reviewOpen.value = false
  await reload()
  if (selection.value) await loadDetail(selection.value)
  reviewNotice.value = 'Status validasi diperbarui'
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Escape') return
  if (mode.value !== 'browse') cancelMode()
  else closeDetail()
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
}

function onSearchSelect(result: { name: string; nomor_sk: string }): void {
  skQuery.value = result.nomor_sk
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
  onFilterChange('jenis_tanaman', jenisTanaman.value)
}

function onPelaksana(value: unknown): void {
  pelaksana.value = String(value ?? '')
  onFilterChange('pelaksana', pelaksana.value)
}

/** Terapkan filter wilayah/DAS: cari SK yang cocok lalu batasi layer peta. */
async function applyRegionScope(): Promise<void> {
  const filters: ListFilter[] = []
  if (provinsi.value) filters.push(['provinsi', '=', provinsi.value])
  if (kabupaten.value) filters.push(['kabupaten', '=', kabupaten.value])
  if (kecamatan.value) filters.push(['kecamatan', '=', kecamatan.value])
  if (desa.value) filters.push(['desa', '=', desa.value])
  if (namaDas.value) filters.push(['nama_das', '=', namaDas.value])
  if (subDas.value) filters.push(['sub_das', '=', subDas.value])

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

function onKecamatan(value: unknown): void {
  kecamatan.value = String(value ?? '')
  void applyRegionScope()
}

function onDesa(value: unknown): void {
  desa.value = String(value ?? '')
  void applyRegionScope()
}

function onDas(value: unknown): void {
  namaDas.value = String(value ?? '')
  void applyRegionScope()
}

function onSubDas(value: unknown): void {
  subDas.value = String(value ?? '')
  void applyRegionScope()
}

function resetWilayah(): void {
  provinsi.value = ''
  kabupaten.value = ''
  kecamatan.value = ''
  desa.value = ''
  namaDas.value = ''
  subDas.value = ''
  void applyRegionScope()
}

onMounted(() => {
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
      :class="compact ? 'lg:p-3' : ''"
    >
      <div class="flex items-center justify-between gap-2">
        <label class="flex items-center gap-1.5 text-[11px] text-gray-600">
          <input
            v-model="compact"
            type="checkbox"
            class="rounded border-gray-300"
            aria-label="Mode ringkas"
          />
          Ringkas
        </label>
        <button
          type="button"
          class="rounded border border-gray-300 px-2 py-0.5 text-[11px] font-medium text-gray-600 hover:bg-gray-50"
          aria-label="Sembunyikan panel"
          @click="toggleSidebar"
        >
          Sembunyikan
        </button>
      </div>

      <section>
        <div class="flex items-center justify-between gap-2">
          <h2 class="text-sm font-semibold text-gray-900">Layer</h2>
          <span class="text-[11px] text-gray-500">
            {{ layers.filter((layer) => layer.visible).length }} aktif
          </span>
        </div>
        <div class="mt-3">
          <LayerPanel
            :layers="layers"
            :stats-by-id="statsById"
            :surveyor-live="surveyorLive"
            :loading="layersLoading"
            :compact="compact"
            @toggle-layer="onLayerToggle"
            @opacity-layer="onOpacityLayer"
            @zoom-layer="onZoomLayer"
            @legend-select="onLegendSelect"
            @toggle-overlay="onToggleOverlay"
          />
        </div>
      </section>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Kueri Spasial</h2>
        <p class="mt-1 text-[11px] text-gray-500">
          Kueri atas fitur yang sudah termuat pada tampilan ini.
        </p>
        <div class="mt-2">
          <SpatialQuery
            :active="spatialMode"
            :radius="spatialRadius"
            :results="spatialResults"
            :query-point="spatialPoint"
            :hint="spatialHint"
            @set-mode="onSpatialMode"
            @update:radius="onSpatialRadius"
            @select="onSpatialSelect"
            @clear="clearSpatial"
          />
        </div>
      </section>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Analisis Lingkungan &amp; NDVI</h2>
        <div class="mt-2">
          <NdviPanel />
        </div>
      </section>

      <section>
        <h2 class="text-sm font-semibold text-gray-900">Filter</h2>
        <div class="mt-3 space-y-3">
          <SearchBox v-model="skQuery" @select="onSearchSelect" />
          <Select
            :model-value="sk"
            :options="skOptions"
            aria-label="Pilih SK"
            @update:model-value="onSkSelect"
          />
          <Select
            :model-value="statusBlok"
            :options="statusBlokOptions"
            aria-label="Status blok"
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
            aria-label="Jenis tanaman"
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
            aria-label="Kabupaten"
            @update:model-value="onKabupaten"
          />
          <Select
            :model-value="kecamatan"
            :options="kecamatanOptions"
            aria-label="Kecamatan"
            @update:model-value="onKecamatan"
          />
          <Select
            :model-value="desa"
            :options="desaOptions"
            aria-label="Desa"
            @update:model-value="onDesa"
          />
          <Select
            :model-value="namaDas"
            :options="dasOptions"
            aria-label="DAS"
            @update:model-value="onDas"
          />
          <Select
            :model-value="subDas"
            :options="subDasOptions"
            aria-label="Sub-DAS"
            @update:model-value="onSubDas"
          />
          <Select
            :model-value="pelaksana"
            :options="pelaksanaOptions"
            aria-label="Pelaksana"
            @update:model-value="onPelaksana"
          />
          <button
            v-if="provinsi || kabupaten || kecamatan || desa || namaDas || subDas"
            type="button"
            class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            @click="resetWilayah"
          >
            Reset filter wilayah/DAS
          </button>
        </div>
      </section>

      <section>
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
            @move-waypoint="startMoveWaypoint"
          />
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
        @move-waypoint="startMoveWaypoint"
      />

      <div
        v-if="canWrite || mode !== 'browse'"
        class="absolute left-1/2 top-3 z-10 flex -translate-x-1/2 flex-col items-center gap-2"
      >
        <button
          v-if="canWrite && mode === 'browse'"
          type="button"
          class="rounded-md border border-gray-300 bg-white/95 px-3 py-1.5 text-xs font-medium text-gray-700 shadow hover:bg-gray-50"
          @click="startAddWaypoint"
        >
          Tambah waypoint
        </button>
        <div
          v-if="mode !== 'browse'"
          class="flex items-center gap-2 rounded-md bg-white/95 px-3 py-1.5 text-xs text-gray-700 shadow"
          role="status"
        >
          <span>
            {{
              mode === 'add-waypoint'
                ? 'Klik peta untuk menempatkan waypoint'
                : mode === 'move-waypoint'
                  ? `Klik lokasi baru untuk waypoint ${movingName}`
                  : 'Klik peta untuk menjalankan kueri spasial'
            }}
          </span>
          <button
            type="button"
            class="rounded border border-gray-300 px-2 py-0.5 font-medium hover:bg-gray-50"
            @click="cancelMode"
          >
            Batal
          </button>
        </div>
      </div>

      <div
        v-if="hover"
        class="pointer-events-none absolute z-10 max-w-48 truncate rounded bg-gray-900/90 px-2 py-0.5 text-xs text-white shadow"
        :style="{ left: `${hover.point.x}px`, top: `${hover.point.y}px` }"
      >
        {{ hover.selection.name }}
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

    <WaypointDialog
      v-if="waypointPos"
      v-model="waypointDialogOpen"
      :mode="waypointMode"
      :posisi="waypointPosisi"
      :name="movingName"
      :old-posisi="movingFrom"
      @done="onWaypointDone"
    />
  </div>
</template>