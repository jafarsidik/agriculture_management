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
  /** `false` = poligon tanpa fill (mis. Petak: garis di atas Blok). */
  fill?: boolean
  legend: LayerLegendItem[]
  /** Filter parent berdasarkan SK terpilih; `null` = tanpa filter. */
  filters(sk: string | null): ListFilter[]
  /** Field yang boleh difilter lewat dropdown (mis. kondisi tanaman). */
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

const BLOK_COLORS = colorScale('status', [
  ['Belum Ditanam', '#f59e0b'],
  ['Sedang Ditanam', '#3b82f6'],
  ['Selesai', '#16a34a'],
])

const TANAMAN_COLORS = colorScale('kondisi', [
  ['Baik', '#16a34a'],
  ['Tumbuh', '#84cc16'],
  ['Sedang', '#f59e0b'],
  ['Mati', '#dc2626'],
])

const PETAK_COLORS = constantColor('#0ea5e9', 'Batas petak')

const WAYPOINT_COLORS = constantColor('#7c3aed', 'Waypoint')

/** Definisi keempat layer, urut sesuai tampilan di panel. */
export const LAYER_DEFS: LayerDef[] = [
  {
    id: 'blok',
    label: 'Blok',
    doctype: 'Blok',
    geometry: 'polygon',
    color: BLOK_COLORS.colorFor,
    colorField: 'status',
    legend: BLOK_COLORS.legend,
    filters: (sk) => (sk ? [['sk_rehab_das', '=', sk]] : []),
    filterFields: ['status', 'pelaksana'],
  },
  {
    id: 'petak',
    label: 'Petak',
    doctype: 'Petak',
    geometry: 'polygon',
    color: PETAK_COLORS.colorFor,
    colorField: null,
    fill: false,
    outlineColor: PETAK_COLORS.legend[0].color,
    legend: PETAK_COLORS.legend,
    filters: (sk) => (sk ? [['blok', 'like', `${sk}%`]] : []),
    filterFields: ['jenis_tanaman'],
  },
  {
    id: 'tanaman',
    label: 'Tanaman',
    doctype: 'Tanaman',
    geometry: 'point',
    color: TANAMAN_COLORS.colorFor,
    colorField: 'kondisi',
    legend: TANAMAN_COLORS.legend,
    filters: (sk) => (sk ? [['sk_rehab_das', '=', sk]] : []),
    filterFields: ['kondisi', 'status_validasi', 'jenis_tanaman'],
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
]

/** Definisi layer berdasarkan id (dijamin ada). */
export function layerDef(id: MapLayerId): LayerDef {
  const def = LAYER_DEFS.find((item) => item.id === id)
  if (!def) throw new Error(`Layer peta tidak dikenal: ${id}`)
  return def
}
