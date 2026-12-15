import { apiMethod } from './transport'
import { methodResource } from './resource'
import type { ListFilter } from './types'
import type { BboxTuple } from '@/utils/geo'

export interface ImportJob {
  job_id: string
  status: 'proses' | 'selesai' | 'gagal'
  progress: number
  total: number
  pesan?: string
  ringkasan?: { fitur: number; luas_ha: number }
}

/**
 * Unggah berkas boundary untuk sebuah SK; mengembalikan job id.
 * Pemanggil mengirim metadata via `.submit({ file: file.name, crs, sk })` —
 * unggah multipart sebenarnya menunggu backend (lihat ASSUMPTIONS).
 */
export function importBoundary(
  file: File,
  crs: string,
  sk: string,
): ReturnType<typeof methodResource> {
  if (!file) throw new Error('Berkas boundary wajib dipilih.')
  if (!crs) throw new Error('CRS wajib dipilih.')
  if (!sk) throw new Error('SK Rehab DAS wajib diisi.')
  return methodResource(apiMethod('gis', 'import_boundary'))
}

/** Poll status job impor boundary. */
export async function importStatus(jobId: string): Promise<ImportJob> {
  const job = await methodResource(apiMethod('gis', 'import_status')).submit({
    job_id: jobId,
  })
  return job as ImportJob
}

/** Layer data yang bisa ditampilkan di peta. */
export type MapLayerId =
  | 'farm'
  | 'farm_plot'
  | 'plant_geotag'
  | 'farm_activity'
  | 'harvest_record'
  | 'irrigation_log'
  | 'farm_expense'
  | 'crop_observation'
  | 'soil_test'
  | 'plant_health'
  | 'waypoint'
  | 'device'

/** Fitur peta (GeoJSON) dengan geometri Point, LineString, Polygon, atau MultiPolygon (EPSG:4326). */
export interface MapFeature {
  type: 'Feature'
  geometry:
    | { type: 'Point'; coordinates: [number, number] }
    | { type: 'LineString'; coordinates: [number, number][] }
    | { type: 'Polygon'; coordinates: number[][][] }
    | { type: 'MultiPolygon'; coordinates: number[][][][] }
  properties: Record<string, unknown>
}

export interface MapFeatureCollection {
  type: 'FeatureCollection'
  features: MapFeature[]
}

/** Permintaan fitur untuk sebuah layer pada bbox + zoom tertentu. */
export interface FeatureQuery {
  layer: MapLayerId
  /** [west, south, east, north]. */
  bbox: BboxTuple
  zoom: number
  filters?: ListFilter[]
  limit?: number
}

/**
 * Resource fitur peta untuk satu layer. Sengaja mengembalikan resource (bukan
 * Promise) agar pemanggil bisa `.abort()` permintaan lama lalu `.submit()`.
 */
export function getFeatures(query: FeatureQuery): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('gis', 'get_features'), () => ({ ...query }))
}

/** Foto pada detail fitur (galeri). */
export interface MapPhoto {
  url: string
  tanggal?: string
  status_validasi?: string
  catatan?: string
}

/** Detail satu fitur; bentuknya bergantung doctype (agregat untuk Blok/Petak/SK). */
export interface FeatureDetail {
  name: string
  doctype?: string
  /** Nama tampilan manusiawi (mis. kode tanaman / nama plot). */
  label?: string
  foto?: MapPhoto[]
  [key: string]: unknown
}

/** Ambil detail fitur (memanggil `gis.get_feature_detail`). */
export async function getFeatureDetail(doctype: string, name: string): Promise<FeatureDetail> {
  const data = await methodResource(apiMethod('gis', 'get_feature_detail'), () => ({
    doctype,
    name,
  })).submit()
  return data as FeatureDetail
}

/** Satu perangkat lapangan + posisi terakhirnya (dari gis.get_devices). */
export interface DevicePoint {
  device_id: string
  surveyor: string | null
  status: string
  latitude: number | null
  longitude: number | null
  last_seen: string
}

/** Resource posisi perangkat (layer Device). */
export function getDevices(): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('gis', 'get_devices'))
}
/** Keputusan review validasi geotag. */
export type ReviewDecision = 'setujui' | 'tolak'

/** Hasil review validasi dari server. */
export interface ReviewResult {
  doctype: string
  name: string
  status_validasi: string
}

/**
 * Review validasi satu fitur Tanaman (`gis.review_validation`).
 * Review ulang diperbolehkan: status lama ditimpa keputusan baru.
 */
export async function reviewValidation(
  doctype: string,
  name: string,
  keputusan: ReviewDecision,
  catatan = '',
): Promise<ReviewResult> {
  const data = await methodResource(apiMethod('gis', 'review_validation')).submit({
    doctype,
    name,
    keputusan,
    catatan,
  })
  return data as ReviewResult
}

export interface BoundarySaveResult {
  doctype: string
  name: string
  bbox: [number, number, number, number]
  /** Peringatan non-blocking, mis. tumpang tindih perkiraan dengan plot lain. */
  warnings: string[]
}

/** Simpan batas Farm/Farm Plot yang digambar di WebGIS (`gis.save_boundary`). */
export async function saveBoundary(
  doctype: string,
  name: string,
  boundary: { type: 'Polygon'; coordinates: number[][][] },
): Promise<BoundarySaveResult> {
  const data = await methodResource(apiMethod('gis', 'save_boundary')).submit({
    doctype,
    name,
    boundary,
  })
  return data as BoundarySaveResult
}

export interface QualityItem {
  name: string
  label: string
  farm_plot?: string
  farm?: string
}

export interface QualityGroup {
  count: number
  items: QualityItem[]
}

export interface DataQuality {
  perlu_review: QualityGroup
  outside_plot: QualityGroup
  empty_plot: QualityGroup
}

/** Ringkasan kualitas data lapangan (`gis.get_data_quality`). */
export async function getDataQuality(): Promise<DataQuality> {
  const data = await methodResource(apiMethod('gis', 'get_data_quality')).submit({})
  return data as DataQuality
}

/** Setujui/tolak banyak Plant Geotag sekaligus (`gis.bulk_review_validation`). */
export async function bulkReviewValidation(
  names: string[],
  keputusan: ReviewDecision,
  catatan = '',
): Promise<{ updated: number }> {
  const data = await methodResource(apiMethod('gis', 'bulk_review_validation')).submit({
    names,
    keputusan,
    catatan,
  })
  return data as { updated: number }
}

export interface PlotMetric {
  id: string
  name: string
  area: number
  target: number
  planted: number
  progress_pct: number
  yield_kg: number
  cost: number
  cost_per_ha: number
}

/** Metrik per plot untuk choropleth (`gis.get_plot_metrics`). */
export async function getPlotMetrics(farm = ''): Promise<{ plots: PlotMetric[] }> {
  const data = await methodResource(apiMethod('gis', 'get_plot_metrics')).submit({ farm })
  return data as { plots: PlotMetric[] }
}

export interface GeofenceAlert {
  surveyor: string
  nama: string
  waktu: string
  longitude: number
  latitude: number
  farms: string[]
  message: string
}

/** Peringatan surveyor di luar kebun penugasan (`gis.get_geofence_alerts`). */
export async function getGeofenceAlerts(): Promise<{ alerts: GeofenceAlert[] }> {
  const data = await methodResource(apiMethod('gis', 'get_geofence_alerts')).submit({})
  return data as { alerts: GeofenceAlert[] }
}
