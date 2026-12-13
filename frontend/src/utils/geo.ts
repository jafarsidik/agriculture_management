/**
 * Utilitas geometri ringan untuk peta: jarak, luas bola, dan bbox.
 * Sengaja tanpa dependensi (tidak memakai turf) sesuai keputusan desain
 * Fase 3a.
 */

export type LngLat = [number, number]
/** Bbox dalam urutan [west, south, east, north] (derajat). */
export type BboxTuple = [number, number, number, number]

/** Jari-jari bumi rata-rata (meter), sama dengan yang dipakai turf. */
const EARTH_RADIUS_M = 6371008.8

const toRad = (deg: number): number => (deg * Math.PI) / 180

/** Jarak lingkaran besar antara dua titik (meter). */
export function haversineMeters(a: LngLat, b: LngLat): number {
  const dLat = toRad(b[1] - a[1])
  const dLng = toRad(b[0] - a[0])
  const lat1 = toRad(a[1])
  const lat2 = toRad(b[1])
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)))
}

/** Panjang jalur (meter) = jumlah segmen antar titik berurutan. */
export function pathLengthMeters(points: LngLat[]): number {
  let total = 0
  for (let i = 1; i < points.length; i++) {
    total += haversineMeters(points[i - 1], points[i])
  }
  return total
}

/**
 * Luas poligon di permukaan bola (hektar), rumus yang sama dengan turf.area.
 * Poligon ditutup otomatis (titik terakhir tersambung ke titik pertama).
 */
export function polygonAreaHa(points: LngLat[]): number {
  if (points.length < 3) return 0
  let total = 0
  for (let i = 0; i < points.length; i++) {
    const [lng1, lat1] = points[i]
    const [lng2, lat2] = points[(i + 1) % points.length]
    total +=
      (toRad(lng2) - toRad(lng1)) * (2 + Math.sin(toRad(lat1)) + Math.sin(toRad(lat2)))
  }
  const areaM2 = Math.abs((total * EARTH_RADIUS_M * EARTH_RADIUS_M) / 2)
  return areaM2 / 1e4
}

/** Bbox yang melingkupi titik-titik; asumsikan `coords` tidak kosong. */
export function bboxOf(coords: LngLat[]): BboxTuple {
  let west = Infinity
  let south = Infinity
  let east = -Infinity
  let north = -Infinity
  for (const [lng, lat] of coords) {
    if (lng < west) west = lng
    if (lng > east) east = lng
    if (lat < south) south = lat
    if (lat > north) north = lat
  }
  return [west, south, east, north]
}

/** Gabungan beberapa bbox; `null` bila daftar kosong. */
export function unionBboxes(list: BboxTuple[]): BboxTuple | null {
  if (list.length === 0) return null
  return list.reduce<BboxTuple>(
    (acc, bbox) => [
      Math.min(acc[0], bbox[0]),
      Math.min(acc[1], bbox[1]),
      Math.max(acc[2], bbox[2]),
      Math.max(acc[3], bbox[3]),
    ],
    [Infinity, Infinity, -Infinity, -Infinity],
  )
}

/** Bulatkan bbox `digits` desimal (untuk kunci cache). */
export function roundBbox(bbox: BboxTuple, digits = 4): BboxTuple {
  const round = (n: number): number => Number(n.toFixed(digits))
  return [round(bbox[0]), round(bbox[1]), round(bbox[2]), round(bbox[3])]
}
