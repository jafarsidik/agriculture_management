import type { MapLayerId } from '@/api/gis'
import type { ListFilter } from '@/api/types'

/** Satu baris legenda: label nilai + warna yang dipakai di peta. */
export interface LayerLegendItem {
  label: string
  color: string
}

/**
 * Definisi statis sebuah layer peta. Warna, legenda, dan aturan filter parent
 * berasal dari satu sumber ini agar konsisten di peta, legenda, dan kueri.
 */
export interface LayerDef {
  id: MapLayerId
  label: string
  doctype: string
  geometry: 'point' | 'polygon'
  /** Warna yang dipakai Maplibre (dari properti fitur). */
  color(properties: Record<string, unknown>): string
  /** Properti yang menentukan warna untuk ekspresi `match` Maplibre; null = warna tetap. */
  colorField: string | null
  /** Warna garis tepi poligon; bawaan abu-abu gelap. */
  outlineColor?: string
  /** `false` = poligon tanpa fill (mis. Farm Plot: garis di atas Farm). */
  fill?: boolean
  legend: LayerLegendItem[]
  /** Filter parent berdasarkan Farm/Plot terpilih; `null` = tanpa filter. */
  filters(parent: string | null): ListFilter[]
  /** Field yang boleh difilter lewat dropdown. */
  filterFields: string[]
}

const FALLBACK_COLOR = '#6b7280'

/** Warna cadangan saat nilai properti tak ada di legenda. */
export const COLOR_FALLBACK = FALLBACK_COLOR

/** Urutan warna untuk daftar nilai (kondisi/status) + legenda. */
interface ColorScale {
  colorFor(properties: Record<string, unknown>): string
  legend: LayerLegendItem[]
}

/** Bangun skala warna dari peta nilai → warna; legenda dari sumber yang sama. */
function colorScale(
  field: string,
  entries: Array<[value: string, color: string]>,
): ColorScale {
  const map = new Map(entries)
  return {
    colorFor: (properties) => map.get(String(properties[field])) ?? FALLBACK_COLOR,
    legend: entries.map(([label, color]) => ({ label, color })),
  }
}

/** Warna tetap untuk layer tanpa kategori. */
function constantColor(color: string, label: string): ColorScale {
  return {
    colorFor: () => color,
    legend: [{ label, color }],
  }
}

const FARM_COLORS = colorScale('status', [
  ['Active', '#16a34a'],
  ['Inactive', '#6b7280'],
  ['Fallow', '#f59e0b'],
])

const PLANT_COLORS = colorScale('kondisi', [
  ['Baik', '#16a34a'],
  ['Tumbuh', '#84cc16'],
  ['Sedang', '#f59e0b'],
  ['Mati', '#dc2626'],
])

const PLOT_COLORS = constantColor('#0ea5e9', 'Batas plot')

const WAYPOINT_COLORS = constantColor('#7c3aed', 'Waypoint')

const DEVICE_COLORS = constantColor('#ef4444', 'Perangkat')

const ACTIVITY_COLORS = constantColor('#0891b2', 'Aktivitas Lapangan')

const HARVEST_COLORS = constantColor('#d97706', 'Panen')

const IRRIGATION_COLORS = constantColor('#2563eb', 'Irigasi')

const EXPENSE_COLORS = constantColor('#9333ea', 'Biaya')

const OBSERVATION_COLORS = colorScale('condition', [
  ['Sangat Baik', '#15803d'],
  ['Baik', '#16a34a'],
  ['Sedang', '#f59e0b'],
  ['Buruk', '#dc2626'],
])

const SOIL_COLORS = constantColor('#92400e', 'Uji tanah')

const PLANT_HEALTH_COLORS = colorScale('health_status', [
  ['Sehat', '#16a34a'],
  ['Ringan', '#84cc16'],
  ['Sedang', '#f59e0b'],
  ['Berat', '#dc2626'],
])

/** Definisi layer, urut sesuai tampilan di panel. */
export const LAYER_DEFS: LayerDef[] = [
  {
    id: 'farm',
    label: 'Farm',
    doctype: 'Farm',
    geometry: 'polygon',
    color: FARM_COLORS.colorFor,
    colorField: 'status',
    legend: FARM_COLORS.legend,
    filters: (parent) => (parent ? [['name', '=', parent]] : []),
    filterFields: ['status'],
  },
  {
    id: 'farm_plot',
    label: 'Farm Plot',
    doctype: 'Farm Plot',
    geometry: 'polygon',
    color: PLOT_COLORS.colorFor,
    colorField: null,
    fill: false,
    outlineColor: PLOT_COLORS.legend[0].color,
    legend: PLOT_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: [],
  },
  {
    id: 'plant_geotag',
    label: 'Tanaman',
    doctype: 'Plant Geotag',
    geometry: 'point',
    color: PLANT_COLORS.colorFor,
    colorField: 'kondisi',
    legend: PLANT_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: ['kondisi', 'status_validasi', 'crop'],
  },
  {
    id: 'farm_activity',
    label: 'Aktivitas Lapangan',
    doctype: 'Farm Activity',
    geometry: 'point',
    color: ACTIVITY_COLORS.colorFor,
    colorField: null,
    legend: ACTIVITY_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: [],
  },
  {
    id: 'harvest_record',
    label: 'Panen',
    doctype: 'Harvest Record',
    geometry: 'point',
    color: HARVEST_COLORS.colorFor,
    colorField: null,
    legend: HARVEST_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: [],
  },
  {
    id: 'irrigation_log',
    label: 'Irigasi',
    doctype: 'Irrigation Log',
    geometry: 'point',
    color: IRRIGATION_COLORS.colorFor,
    colorField: null,
    legend: IRRIGATION_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: [],
  },
  {
    id: 'farm_expense',
    label: 'Biaya',
    doctype: 'Farm Expense',
    geometry: 'point',
    color: EXPENSE_COLORS.colorFor,
    colorField: null,
    legend: EXPENSE_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: [],
  },
  {
    id: 'crop_observation',
    label: 'Observasi Tanaman',
    doctype: 'Crop Observation',
    geometry: 'point',
    color: OBSERVATION_COLORS.colorFor,
    colorField: 'condition',
    legend: OBSERVATION_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: ['condition'],
  },
  {
    id: 'soil_test',
    label: 'Uji Tanah',
    doctype: 'Soil Test',
    geometry: 'point',
    color: SOIL_COLORS.colorFor,
    colorField: null,
    legend: SOIL_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: [],
  },
  {
    id: 'plant_health',
    label: 'Kesehatan Tanaman',
    doctype: 'Plant Health Assessment',
    geometry: 'point',
    color: PLANT_HEALTH_COLORS.colorFor,
    colorField: 'health_status',
    legend: PLANT_HEALTH_COLORS.legend,
    filters: (parent) => (parent ? [['farm', '=', parent]] : []),
    filterFields: ['health_status'],
  },
  {
    id: 'waypoint',
    label: 'Waypoint',
    doctype: 'Waypoint',
    geometry: 'point',
    color: WAYPOINT_COLORS.colorFor,
    colorField: null,
    legend: WAYPOINT_COLORS.legend,
    filters: () => [],
    filterFields: [],
  },
  {
    id: 'device',
    label: 'Perangkat',
    doctype: 'Device',
    geometry: 'point',
    color: DEVICE_COLORS.colorFor,
    colorField: null,
    legend: DEVICE_COLORS.legend,
    filters: () => [],
    filterFields: [],
  },
]

/** Definisi layer berdasarkan id (dijamin ada). */
export function layerDef(id: MapLayerId): LayerDef {
  const def = LAYER_DEFS.find((item) => item.id === id)
  if (!def) throw new Error(`Layer peta tidak dikenal: ${id}`)
  return def
}

/** Field tanggal per layer untuk filter rentang waktu (null = tanpa tanggal). */
export const LAYER_DATE_FIELDS: Partial<Record<MapLayerId, string>> = {
  plant_geotag: 'waktu_tanam',
  farm_activity: 'activity_date',
  harvest_record: 'harvest_date',
  irrigation_log: 'irrigation_date',
  farm_expense: 'expense_date',
  crop_observation: 'observation_date',
  soil_test: 'test_date',
  plant_health: 'assessment_date',
}

export function dateFieldFor(id: MapLayerId): string | null {
  return LAYER_DATE_FIELDS[id] ?? null
}