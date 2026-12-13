export interface MapFeature {
  type: 'Feature'
  geometry: { type: 'Point'; coordinates: [number, number] }
  properties: Record<string, unknown>
}

export interface FeatureCollection {
  type: 'FeatureCollection'
  features: MapFeature[]
}

/** Di bawah zoom ini, titik dikembalikan sebagai klaster grid (perilaku server). */
export const CLUSTER_MAX_ZOOM = 12

/**
 * Meniru klaster di sisi server: pada zoom rendah, titik digabung ke sel grid dan
 * dikembalikan sebagai fitur klaster `{ cluster: true, point_count }`.
 */
export function clusterPoints(points: MapFeature[], zoom: number): FeatureCollection {
  if (zoom >= CLUSTER_MAX_ZOOM) {
    return {
      type: 'FeatureCollection',
      features: points.map((point) => ({
        type: 'Feature' as const,
        geometry: {
          type: 'Point' as const,
          coordinates: [...point.geometry.coordinates] as [number, number],
        },
        properties: { ...point.properties },
      })),
    }
  }

  const cellSize = 360 / Math.pow(2, zoom + 2)
  const buckets = new Map<string, { sumLng: number; sumLat: number; count: number }>()

  for (const point of points) {
    const [lng, lat] = point.geometry.coordinates
    const key = `${Math.floor(lng / cellSize)}:${Math.floor(lat / cellSize)}`
    const bucket = buckets.get(key)
    if (bucket) {
      bucket.sumLng += lng
      bucket.sumLat += lat
      bucket.count += 1
    } else {
      buckets.set(key, { sumLng: lng, sumLat: lat, count: 1 })
    }
  }

  const features: MapFeature[] = []
  for (const bucket of buckets.values()) {
    features.push({
      type: 'Feature',
      geometry: {
        type: 'Point',
        coordinates: [bucket.sumLng / bucket.count, bucket.sumLat / bucket.count],
      },
      properties: { cluster: true, point_count: bucket.count },
    })
  }

  return { type: 'FeatureCollection', features }
}
