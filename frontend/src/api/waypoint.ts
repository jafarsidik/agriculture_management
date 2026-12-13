import { insertResource, setValueResource } from './resource'

/**
 * Ambil koordinat dari respons Waypoint. Backend nyata memakai
 * `longitude`/`latitude`; mock lama mengirim `posisi`.
 */
export function waypointPosition(
  record: Record<string, unknown>,
  fallback: [number, number] | null = null,
): [number, number] | null {
  const lng = record.longitude
  const lat = record.latitude
  if (
    typeof lng === 'number' &&
    typeof lat === 'number' &&
    Number.isFinite(lng) &&
    Number.isFinite(lat)
  ) {
    return [lng, lat]
  }
  const posisi = record.posisi
  if (
    Array.isArray(posisi) &&
    posisi.length === 2 &&
    posisi.every((item) => typeof item === 'number' && Number.isFinite(item))
  ) {
    return [posisi[0], posisi[1]]
  }
  return fallback
}

/** Input pembuatan Waypoint dari peta. */
export interface WaypointInput {
  kode: string
  nama: string
  tipe: string
  posisi: [number, number]
  catatan?: string
}

function assertPosition(posisi: [number, number]): void {
  const [lng, lat] = posisi
  if (
    !Number.isFinite(lng) ||
    !Number.isFinite(lat) ||
    lng < -180 ||
    lng > 180 ||
    lat < -90 ||
    lat > 90
  ) {
    throw new Error('Posisi waypoint di luar rentang longitude/latitude.')
  }
}

/**
 * Buat Waypoint baru dengan `name = kode` melalui insert DocType standar.
 * DocType menyimpan koordinat pada field `longitude`/`latitude`; `posisi`
 * hanya bentuk ringkas di sisi UI.
 */
export async function createWaypoint(input: WaypointInput): Promise<Record<string, unknown>> {
  if (!input.kode.trim()) throw new Error('Kode waypoint wajib diisi.')
  if (!input.nama.trim()) throw new Error('Nama waypoint wajib diisi.')
  if (!input.tipe) throw new Error('Tipe waypoint wajib diisi.')
  assertPosition(input.posisi)
  const [longitude, latitude] = input.posisi
  const data = await insertResource('Waypoint').submit({
    kode: input.kode,
    nama: input.nama,
    tipe: input.tipe,
    catatan: input.catatan ?? '',
    longitude,
    latitude,
    name: input.kode,
  })
  return data as Record<string, unknown>
}

/** Pindahkan Waypoint ke posisi baru melalui set_value standar. */
export async function updateWaypointPosition(
  name: string,
  posisi: [number, number],
): Promise<Record<string, unknown>> {
  if (!name) throw new Error('Waypoint wajib dipilih.')
  assertPosition(posisi)
  const [longitude, latitude] = posisi
  const data = await setValueResource('Waypoint').submit({ name, longitude, latitude })
  return data as Record<string, unknown>
}