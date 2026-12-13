import type { MapFeatureCollection, MapLayerId } from '@/api/gis'
import type { BboxTuple } from '@/utils/geo'

/** Keadaan satu layer di peta: visibilitas, opasitas, dan data GeoJSON-nya. */
export interface MapLayerState {
  id: MapLayerId
  label: string
  visible: boolean
  opacity: number
  data: MapFeatureCollection | null
}

/** Jenis overlay non-data (bukan bagian panel layer WebGIS). */
export type MapOverlayKind = 'surveyor' | 'route' | 'marker' | 'measure' | 'choropleth'

/** Overlay peta di luar empat layer data, mis. marker surveyor dan rute. */
export interface MapOverlayState {
  id: string
  kind: MapOverlayKind
  /** Selalu ada; koleksi kosong = tidak menampilkan apa pun. */
  data: MapFeatureCollection
}

/** Mode interaksi peta: jelajah, tambah/pindah waypoint, atau kueri spasial. */
export type MapMode = 'browse' | 'add-waypoint' | 'move-waypoint' | 'spatial' | 'edit-boundary'

/** Jenis kueri spasial sisi klien (hanya atas fitur yang sudah dimuat). */
export type SpatialMode = 'identify' | 'nearby'

/** Satu hasil kueri spasial yang bisa dipilih seperti fitur peta. */
export interface SpatialHit {
  layer: MapLayerId
  name: string
  doctype: string
  lngLat: [number, number]
  /** Jarak dari titik kueri (m); hanya untuk mode `nearby`. */
  distanceMeters?: number
}

/** Fitur yang sedang dipilih (dari klik di peta). */
export interface MapSelection {
  layer: MapLayerId
  name: string
  doctype: string
  /** Nama tampilan manusiawi (mis. kode tanaman / nama plot). */
  label?: string
  /** Koordinat fitur, dipakai untuk anchor popup dan fly-to setelah tulis. */
  lngLat?: [number, number]
  /** Id stabil fitur (name) untuk feature-state. */
  featureId?: string
}

/** Fitur yang sedang di-hover beserta posisi piksel kursor. */
export interface MapHover {
  selection: MapSelection
  point: { x: number; y: number }
}

/** Peristiwa peta bergerak (bbox + zoom) — sudah di-debounce oleh peta. */
export interface MapMoveEvent {
  bbox: BboxTuple
  zoom: number
}

/** Hasil pengukuran jarak/luas. */
export interface MeasureResult {
  type: 'distance' | 'area'
  distance_m?: number
  area_ha?: number
  /** Keliling poligon (m); hanya untuk pengukuran luas. */
  perimeter_m?: number
}
