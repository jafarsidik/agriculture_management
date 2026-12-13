import type { FeatureQuery, MapLayerId } from './gis'
import type { ListConfig } from './types'
import { apiMethod } from './transport'
import { insertResource, methodResource, setValueResource } from './resource'
import type { BboxTuple } from '@/utils/geo'
import { todayIso } from '@/utils/date'

/** Layer yang boleh dipakai tautan publik. */
export const SHARE_LAYERS: { value: MapLayerId; label: string }[] = [
  { value: 'farm', label: 'Farm' },
  { value: 'farm_plot', label: 'Farm Plot' },
  { value: 'plant_geotag', label: 'Tanaman' },
  { value: 'waypoint', label: 'Waypoint' },
  { value: 'device', label: 'Perangkat' },
]

const VALID_LAYER_IDS = SHARE_LAYERS.map((layer) => layer.value)

/** Bbox awal bila pengguna tidak memilih SK. */
export const DEFAULT_SHARE_BBOX: BboxTuple = [95, -12, 141, 7]

/** Riwayat tautan peta publik (DocType nyata `Share WebGIS`). */
export const SHARE_LIST: ListConfig = {
  doctype: 'Share WebGIS',
  fields: ['name', 'token', 'judul', 'layer_aktif', 'bbox', 'aktif', 'kedaluwarsa', 'creation'],
  columns: [
    { key: 'token', label: 'Token', sortable: true, width: '190px' },
    { key: 'judul', label: 'Judul', sortable: true },
    { key: 'layer_aktif', label: 'Layer' },
    { key: 'aktif', label: 'Status', sortable: true, width: '130px' },
    { key: 'kedaluwarsa', label: 'Kedaluwarsa', format: 'date', width: '140px' },
  ],
  orderBy: 'creation desc',
  searchFields: ['token', 'judul'],
  pageLength: 20,
}

/** Bentuk tampilan publik yang sudah dinormalkan. */
export interface ShareView {
  token: string
  judul: string
  layer_aktif: MapLayerId[]
  bbox: BboxTuple | null
  aktif: boolean
  kedaluwarsa: string | null
}

export interface ShareInput {
  judul: string
  kedaluwarsa?: string
  layers: MapLayerId[]
  bbox?: BboxTuple
}

function parseJson(value: unknown): unknown {
  if (value == null || value === '') return null
  if (typeof value !== 'string') return value
  try {
    return JSON.parse(value)
  } catch {
    return null
  }
}

function isBbox(value: unknown): value is BboxTuple {
  return (
    Array.isArray(value) &&
    value.length === 4 &&
    value.every((item) => typeof item === 'number' && Number.isFinite(item))
  )
}

function asBoolean(value: unknown): boolean {
  return value === true || value === 1 || value === '1'
}

/** Normalkan `layer_aktif`/`bbox` yang bisa berupa JSON string (DocType) atau array (mock). */
export function normalizeShareView(raw: unknown): ShareView {
  const doc = (raw as Record<string, unknown>) ?? {}
  const layers = parseJson(doc.layer_aktif)
  const bbox = parseJson(doc.bbox)
  const kedaluwarsa = doc.kedaluwarsa ? String(doc.kedaluwarsa) : null

  return {
    token: String(doc.token ?? ''),
    judul: String(doc.judul ?? 'Peta publik'),
    layer_aktif: Array.isArray(layers)
      ? (layers.filter(
          (layer): layer is MapLayerId => VALID_LAYER_IDS.includes(layer as MapLayerId),
        ) as MapLayerId[])
      : [],
    bbox: isBbox(bbox) ? bbox : null,
    aktif: asBoolean(doc.aktif),
    kedaluwarsa,
  }
}

/** Tanggal ISO hari ini; bisa diinjeksi agar test deterministik. */
export function isShareExpired(view: Pick<ShareView, 'kedaluwarsa'>, today = todayIso()): boolean {
  if (!view.kedaluwarsa) return false
  return view.kedaluwarsa < today
}

/** Tautan boleh dibuka: aktif dan belum kedaluwarsa. */
export function isShareActive(
  view: Pick<ShareView, 'aktif' | 'kedaluwarsa'>,
  today = todayIso(),
): boolean {
  return view.aktif && !isShareExpired(view, today)
}

const SHARE_MANAGER_ROLES = ['Master Admin', 'Admin', 'System Manager']

/** Sesuai permission DocType: hanya role ini yang boleh membuat/mencabut tautan. */
export function canManageShare(roles: string[]): boolean {
  return roles.some((role) => SHARE_MANAGER_ROLES.includes(role))
}

/** Token publik unik berpolakan `pub-<slug>-<suffix>`. */
export function makeShareToken(judul: string): string {
  const slug =
    judul
      .toLowerCase()
      .normalize('NFKD')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .slice(0, 24) || 'peta'
  const suffix = Math.random().toString(36).slice(2, 7)
  return `pub-${slug}-${suffix}`
}

/**
 * Buat tautan publik lewat insert DocType (bekerja di mock & backend nyata).
 * Layer/bbox disimpan sebagai JSON string sesuai skema `Share WebGIS`.
 */
export function createShare(input: ShareInput): Promise<unknown> {
  return insertResource('Share WebGIS').submit({
    token: makeShareToken(input.judul),
    judul: input.judul,
    aktif: 1,
    kedaluwarsa: input.kedaluwarsa || '',
    layer_aktif: JSON.stringify(input.layers),
    bbox: JSON.stringify(input.bbox ?? DEFAULT_SHARE_BBOX),
  }) as Promise<unknown>
}

/** Cabut tautan: set `aktif = 0` (riwayat tetap tersimpan). */
export function revokeShare(name: string): Promise<unknown> {
  return setValueResource('Share WebGIS').submit({ name, aktif: 0 }) as Promise<unknown>
}

/** Ambil konfigurasi tampilan publik; guest boleh memanggil endpoint ini. */
export async function getPublicView(token: string): Promise<ShareView> {
  const raw = await methodResource(apiMethod('share', 'get_public_view'), () => ({ token })).submit()
  return normalizeShareView(raw)
}

/**
 * Fitur GeoJSON untuk tautan publik. Guest tidak boleh memanggil
 * `gis.get_features`, jadi endpoint ini memvalidasi token + layer yang
 * dibagikan di server.
 */
export function getPublicFeatures(
  token: string,
  query: FeatureQuery,
): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('share', 'get_public_features'), () => ({
    token,
    ...query,
  }))
}

/** URL publik absolut untuk sebuah token. */
export function shareUrl(token: string): string {
  const origin = typeof window !== 'undefined' ? window.location.origin : ''
  return `${origin}/share/${token}`
}