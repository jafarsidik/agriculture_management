import type { MapFeature } from '@/api/gis'
import { haversineMeters, type LngLat } from './geo'

/**
 * Geometri spasial ringan untuk kueri di sisi klien (tanpa turf). Hanya
 * memproses fitur yang sudah dimuat pada viewport, sehingga tetap terbatas.
 */

/** Uji titik-dalam-poligon dengan ray casting (ring luar). */
export function pointInRing(point: LngLat, ring: LngLat[]): boolean {
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i]
    const [xj, yj] = ring[j]
    const intersects =
      yi > point[1] !== yj > point[1] &&
      point[0] < ((xj - xi) * (point[1] - yi)) / (yj - yi) + xi
    if (intersects) inside = !inside
  }
  return inside
}

function toRing(raw: unknown): LngLat[] {
  if (!Array.isArray(raw)) return []
  return raw
    .filter(
      (pair): pair is [number, number] =>
        Array.isArray(pair) &&
        pair.length >= 2 &&
        typeof pair[0] === 'number' &&
        typeof pair[1] === 'number',
    )
    .map(([lng, lat]) => [lng, lat] as LngLat)
}

/** Apakah fitur (poligon) memuat titik; titik hanya cocok bila identik. */
export function featureContainsPoint(feature: MapFeature, point: LngLat): boolean {
  const geometry = feature.geometry
  if (geometry.type === 'Polygon') {
    return pointInRing(point, toRing(geometry.coordinates[0]))
  }
  if (geometry.type === 'MultiPolygon') {
    return geometry.coordinates.some((polygon) => pointInRing(point, toRing(polygon[0])))
  }
  if (geometry.type === 'Point') {
    const [lng, lat] = geometry.coordinates
    return Math.abs(lng - point[0]) < 1e-9 && Math.abs(lat - point[1]) < 1e-9
  }
  return false
}

/** Titik wakil sebuah fitur (titik itu sendiri atau pusat ring luar). */
export function featureCentroid(feature: MapFeature): LngLat | null {
  const geometry = feature.geometry
  if (geometry.type === 'Point') return geometry.coordinates
  const ring =
    geometry.type === 'Polygon'
      ? toRing(geometry.coordinates[0])
      : geometry.type === 'MultiPolygon'
        ? toRing(geometry.coordinates[0]?.[0])
        : []
  if (!ring.length) return null
  const sum = ring.reduce<[number, number]>(
    (acc, [lng, lat]) => [acc[0] + lng, acc[1] + lat],
    [0, 0],
  )
  return [sum[0] / ring.length, sum[1] / ring.length]
}

/** Fitur yang memuat titik (point-in-polygon). */
export function featuresContaining(features: MapFeature[], point: LngLat): MapFeature[] {
  return features.filter((feature) => featureContainsPoint(feature, point))
}

export interface NearbyFeature {
  feature: MapFeature
  distanceMeters: number
}

/** Fitur dalam radius (meter) dari titik pusat, terdekat lebih dahulu. */
export function featuresWithin(
  features: MapFeature[],
  center: LngLat,
  radiusMeters: number,
): NearbyFeature[] {
  const results: NearbyFeature[] = []
  for (const feature of features) {
    const centroid = featureCentroid(feature)
    if (!centroid) continue
    const distance = haversineMeters(center, centroid)
    if (distance <= radiusMeters) results.push({ feature, distanceMeters: distance })
  }
  return results.sort((a, b) => a.distanceMeters - b.distanceMeters)
}

/** Nama fitur dari properti `name` (fallback `kode`). */
export function featureName(feature: MapFeature): string {
  return String(feature.properties.name ?? feature.properties.kode ?? '')
}
