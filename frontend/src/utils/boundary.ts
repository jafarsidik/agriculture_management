export type LngLat = [number, number]

export interface PolygonGeometry {
  type: 'Polygon'
  coordinates: number[][][]
}

/** Bangun GeoJSON Polygon dari titik editor; ring ditutup. `null` bila < 3 titik. */
export function toPolygon(points: LngLat[]): PolygonGeometry | null {
  if (points.length < 3) return null
  const ring = points.map((point) => [point[0], point[1]])
  ring.push([points[0][0], points[0][1]])
  return { type: 'Polygon', coordinates: [ring] }
}

/** Ambil ring (tanpa titik penutup) dari geometri Polygon hasil get_features. */
export function ringFromGeometry(geometry: unknown): LngLat[] {
  if (!geometry || typeof geometry !== 'object') return []
  const polygon = geometry as { type?: string; coordinates?: unknown }
  if (polygon.type !== 'Polygon' || !Array.isArray(polygon.coordinates)) return []
  const ring = (polygon.coordinates as unknown[])[0]
  if (!Array.isArray(ring)) return []
  const points: LngLat[] = []
  for (const point of ring) {
    if (!Array.isArray(point) || point.length < 2) continue
    const lng = Number(point[0])
    const lat = Number(point[1])
    if (!Number.isFinite(lng) || !Number.isFinite(lat)) continue
    points.push([lng, lat])
  }
  if (points.length >= 2) {
    const first = points[0]
    const last = points[points.length - 1]
    if (first[0] === last[0] && first[1] === last[1]) points.pop()
  }
  return points
}