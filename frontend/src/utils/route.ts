import type { MapFeatureCollection } from '@/api/gis'

export type LngLat = [number, number]

/** Ambil koordinat LineString dari GeoJSON rute (atau kosong bila tidak ada). */
export function lineCoordinates(collection: MapFeatureCollection | null | undefined): LngLat[] {
  if (!collection) return []
  const feature = collection.features.find((item) => item.geometry?.type === 'LineString')
  if (!feature) return []
  const coordinates = (feature.geometry as { coordinates?: unknown }).coordinates
  if (!Array.isArray(coordinates)) return []
  const points: LngLat[] = []
  for (const point of coordinates) {
    if (!Array.isArray(point) || point.length < 2) continue
    const lng = Number(point[0])
    const lat = Number(point[1])
    if (!Number.isFinite(lng) || !Number.isFinite(lat)) continue
    points.push([lng, lat])
  }
  return points
}

/** Koleksi satu titik untuk marker playback. */
export function pointCollection(point: LngLat | null): MapFeatureCollection {
  const features = point
    ? [
        {
          type: 'Feature' as const,
          properties: { nama: 'Posisi rute' },
          geometry: { type: 'Point' as const, coordinates: point },
        },
      ]
    : []
  return { type: 'FeatureCollection', features }
}