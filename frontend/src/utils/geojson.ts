import type { MapFeature, MapFeatureCollection } from '@/api/gis'
import { polygonAreaHa, type BboxTuple, type LngLat } from './geo'

type MapGeometry = MapFeature['geometry']

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/** Menelusuri pasangan koordinat secara rekursif (ring, lubang, MultiPolygon). */
function walkCoordinatePairs(value: unknown, visit: (lng: number, lat: number) => void): void {
  if (!Array.isArray(value)) return
  if (value.length >= 2 && value.every((item) => typeof item === 'number')) {
    visit(value[0], value[1])
    return
  }
  for (const item of value) walkCoordinatePairs(item, visit)
}

const RANGE_ERROR = 'Koordinat di luar rentang longitude/latitude.'

function validateCoordinates(value: unknown): void {
  if (!Array.isArray(value)) throw new Error(RANGE_ERROR)
  if (value.length >= 2 && value.every((item) => typeof item === 'number')) {
    const [lng, lat] = value as number[]
    if (
      !Number.isFinite(lng) ||
      !Number.isFinite(lat) ||
      lng < -180 ||
      lng > 180 ||
      lat < -90 ||
      lat > 90
    ) {
      throw new Error(RANGE_ERROR)
    }
    return
  }
  for (const item of value) {
    if (Array.isArray(item)) validateCoordinates(item)
    else if (value.length === 0) return
    else throw new Error(RANGE_ERROR)
  }
}

function toGeometry(value: unknown): MapGeometry {
  if (!isRecord(value) || (value.type !== 'Polygon' && value.type !== 'MultiPolygon')) {
    throw new Error('Geometri hanya mendukung Polygon atau MultiPolygon.')
  }
  validateCoordinates(value.coordinates)
  return value as MapGeometry
}

function toFeature(value: unknown): MapFeature {
  if (!isRecord(value) || value.type !== 'Feature') {
    throw new Error('Berkas bukan Feature GeoJSON yang valid.')
  }
  return {
    type: 'Feature',
    properties: isRecord(value.properties) ? value.properties : {},
    geometry: toGeometry(value.geometry),
  }
}

/**
 * Mengurai berkas boundary GeoJSON (FeatureCollection, Feature, atau geometri
 * telanjang). Hanya Polygon/MultiPolygon; koordinat divalidasi ke rentang
 * longitude/latitude. Pesan error berbahasa Indonesia.
 */
export function parseBoundaryGeoJSON(text: string): MapFeatureCollection {
  let raw: unknown
  try {
    raw = JSON.parse(text)
  } catch {
    throw new Error('Berkas bukan JSON yang valid.')
  }
  if (!isRecord(raw)) throw new Error('Berkas bukan JSON yang valid.')

  if (raw.type === 'FeatureCollection') {
    if (!Array.isArray(raw.features)) {
      throw new Error('FeatureCollection tidak memiliki daftar features.')
    }
    if (raw.features.length === 0) {
      throw new Error('Tidak ada geometri Polygon/MultiPolygon di berkas ini.')
    }
    return { type: 'FeatureCollection', features: raw.features.map(toFeature) }
  }
  if (raw.type === 'Feature') {
    return { type: 'FeatureCollection', features: [toFeature(raw)] }
  }
  return {
    type: 'FeatureCollection',
    features: [{ type: 'Feature', properties: {}, geometry: toGeometry(raw) }],
  }
}

/** Bbox [minLng, minLat, maxLng, maxLat] dari seluruh geometri, atau null. */
export function collectionBbox(collection: MapFeatureCollection): BboxTuple | null {
  let minLng = Infinity
  let minLat = Infinity
  let maxLng = -Infinity
  let maxLat = -Infinity

  for (const feature of collection.features) {
    walkCoordinatePairs(feature.geometry.coordinates, (lng, lat) => {
      if (lng < minLng) minLng = lng
      if (lat < minLat) minLat = lat
      if (lng > maxLng) maxLng = lng
      if (lat > maxLat) maxLat = lat
    })
  }

  if (minLng === Infinity) return null
  return [minLng, minLat, maxLng, maxLat]
}

/** Ringkasan sebuah koleksi: jumlah fitur + luas poligon (hektar). */
export interface CollectionStats {
  count: number
  /** Luas poligon bersih (ring luar dikurangi lubang); 0 untuk layer titik. */
  areaHa: number
}

function toRing(raw: unknown): LngLat[] {
  if (!Array.isArray(raw)) return []
  return raw
    .filter(
      (pair): pair is [number, number] =>
        Array.isArray(pair) && pair.length >= 2 && typeof pair[0] === 'number' && typeof pair[1] === 'number',
    )
    .map(([lng, lat]) => [lng, lat] as LngLat)
}

/** Ring luar menambah luas, lubang berikutnya mengurangi. */
function polygonNetAreaHa(rings: unknown): number {
  if (!Array.isArray(rings)) return 0
  let area = 0
  rings.forEach((ring, index) => {
    const value = polygonAreaHa(toRing(ring))
    area += index === 0 ? value : -value
  })
  return area
}

export function collectionStats(collection: MapFeatureCollection): CollectionStats {
  let areaHa = 0
  for (const feature of collection.features) {
    const geometry = feature.geometry
    if (geometry.type === 'Polygon') {
      areaHa += polygonNetAreaHa(geometry.coordinates)
    } else if (geometry.type === 'MultiPolygon') {
      for (const polygon of geometry.coordinates) areaHa += polygonNetAreaHa(polygon)
    }
  }
  return { count: collection.features.length, areaHa: Math.max(0, areaHa) }
}