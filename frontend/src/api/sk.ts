import type { ListConfig, ListFilter } from './types'
import { docResource, fetchAllRows, listResource } from './resource'
import { unionBboxes, type BboxTuple } from '@/utils/geo'

/** Tabel SK IPPKH. */
export const SK_IPPKH_LIST: ListConfig = {
  doctype: 'SK IPPKH',
  fields: ['name', 'nomor_sk', 'tanggal_sk', 'entitas', 'luas_ha', 'keterangan'],
  columns: [
    { key: 'nomor_sk', label: 'Nomor SK', sortable: true },
    { key: 'tanggal_sk', label: 'Tanggal', format: 'date', sortable: true, width: '130px' },
    { key: 'entitas', label: 'Entitas', sortable: true },
    { key: 'luas_ha', label: 'Luas', format: 'area', align: 'end', sortable: true, width: '130px' },
    { key: 'keterangan', label: 'Keterangan' },
  ],
  orderBy: 'tanggal_sk desc',
  searchFields: ['nomor_sk', 'entitas', 'keterangan'],
}

/** Tabel SK Rehab DAS (master). */
export const SK_REHAB_LIST: ListConfig = {
  doctype: 'SK Rehab DAS',
  fields: [
    'name',
    'nomor_sk',
    'tahun_sk',
    'nama_das',
    'sub_das',
    'provinsi',
    'kabupaten',
    'kecamatan',
    'desa',
    'luas_kewajiban_ha',
    'status',
  ],
  columns: [
    { key: 'nomor_sk', label: 'Nomor SK', sortable: true, width: '170px' },
    { key: 'nama_das', label: 'Nama DAS', sortable: true },
    { key: 'provinsi', label: 'Provinsi', sortable: true },
    { key: 'kabupaten', label: 'Kabupaten' },
    {
      key: 'luas_kewajiban_ha',
      label: 'Luas Kewajiban',
      format: 'area',
      align: 'end',
      sortable: true,
      width: '150px',
    },
    { key: 'status', label: 'Status', sortable: true, width: '150px' },
  ],
  orderBy: 'nomor_sk asc',
  searchFields: ['nomor_sk', 'nama_das', 'provinsi', 'kabupaten'],
  selects: [
    {
      field: 'status',
      label: 'Status',
      options: [
        { value: 'Sedang Berjalan', label: 'Sedang Berjalan' },
        { value: 'Selesai', label: 'Selesai' },
      ],
    },
  ],
}

/** Dokumen SK Rehab DAS (ambil via `docResource('SK Rehab DAS', name).reload()`). */
export async function getSkRehab(name: string): Promise<Record<string, unknown>> {
  const doc = await docResource('SK Rehab DAS', name).reload()
  return (doc as Record<string, unknown>) ?? {}
}

/** Tab halaman detail SK Rehab DAS. */
export interface DetailTab {
  key: string
  label: string
}

export const SK_REHAB_TABS: DetailTab[] = [
  { key: 'blok', label: 'Blok' },
  { key: 'petak', label: 'Petak' },
  { key: 'jenis-tanaman', label: 'Jenis Tanaman' },
  { key: 'kegiatan', label: 'Kegiatan' },
  { key: 'tanaman', label: 'Tanaman' },
  { key: 'waypoint', label: 'Waypoint' },
  { key: 'dashboard', label: 'Dashboard' },
  { key: 'map', label: 'Map' },
]

/** Blok milik satu SK. */
export function blokList(sk: string): ListConfig {
  return {
    doctype: 'Blok',
    fields: ['name', 'kode', 'luasan_ha', 'status', 'pemilik', 'bbox'],
    columns: [
      { key: 'kode', label: 'Kode', sortable: true },
      { key: 'luasan_ha', label: 'Luas', format: 'area', align: 'end', sortable: true, width: '130px' },
      { key: 'status', label: 'Status', sortable: true, width: '130px' },
      { key: 'pemilik', label: 'Pemilik' },
    ],
    filters: [['sk_rehab_das', '=', sk]],
    orderBy: 'kode asc',
    searchFields: ['kode', 'pemilik', 'status'],
  }
}

/** Petak milik satu SK (blok diawali nama SK). */
export function petakList(sk: string): ListConfig {
  return {
    doctype: 'Petak',
    fields: ['name', 'kode', 'blok', 'jenis_tanaman', 'luasan_ha', 'jumlah_tanaman'],
    columns: [
      { key: 'kode', label: 'Kode', sortable: true },
      { key: 'blok', label: 'Blok' },
      { key: 'jenis_tanaman', label: 'Jenis Tanaman', sortable: true },
      { key: 'luasan_ha', label: 'Luas', format: 'area', align: 'end', sortable: true, width: '120px' },
      {
        key: 'jumlah_tanaman',
        label: 'Jumlah',
        format: 'number',
        align: 'end',
        sortable: true,
        width: '110px',
      },
    ],
    filters: [['blok', 'like', `${sk}%`]],
    orderBy: 'kode asc',
    searchFields: ['kode', 'jenis_tanaman'],
  }
}

/** Jenis Tanaman = master global (tanpa filter parent). */
export const JENIS_TANAMAN_LIST_CONFIG: ListConfig = {
  doctype: 'Jenis Tanaman',
  fields: ['name', 'nama', 'kode', 'kategori'],
  columns: [
    { key: 'nama', label: 'Nama', sortable: true },
    { key: 'kode', label: 'Kode', sortable: true, width: '120px' },
    { key: 'kategori', label: 'Kategori', sortable: true },
  ],
  orderBy: 'nama asc',
  searchFields: ['nama', 'kode', 'kategori'],
}

/** Kegiatan milik satu SK. */
export function kegiatanList(sk: string): ListConfig {
  return {
    doctype: 'Kegiatan',
    fields: ['name', 'nama', 'periode', 'target', 'realisasi'],
    columns: [
      { key: 'nama', label: 'Nama', sortable: true },
      { key: 'periode', label: 'Periode' },
      { key: 'target', label: 'Target', format: 'number', align: 'end', sortable: true, width: '110px' },
      {
        key: 'realisasi',
        label: 'Realisasi',
        format: 'number',
        align: 'end',
        sortable: true,
        width: '110px',
      },
    ],
    filters: [['sk_rehab_das', '=', sk]],
    orderBy: 'nama asc',
    searchFields: ['nama', 'periode'],
  }
}

/** Tanaman milik satu SK; `sk_rehab_das` WAJIB selalu ikut. */
export function tanamanList(sk: string, opts: { blok?: string; petak?: string } = {}): ListConfig {
  const filters: ListFilter[] = [['sk_rehab_das', '=', sk]]
  if (opts.blok) filters.push(['blok', '=', opts.blok])
  if (opts.petak) filters.push(['petak', '=', opts.petak])

  return {
    doctype: 'Tanaman',
    fields: ['name', 'kode', 'petak', 'blok', 'jenis_tanaman', 'kondisi', 'status_validasi'],
    columns: [
      { key: 'kode', label: 'Kode', sortable: true },
      { key: 'petak', label: 'Petak' },
      { key: 'jenis_tanaman', label: 'Jenis', sortable: true },
      { key: 'kondisi', label: 'Kondisi', sortable: true, width: '120px' },
      { key: 'status_validasi', label: 'Validasi', sortable: true, width: '140px' },
    ],
    filters,
    orderBy: 'kode asc',
    searchFields: ['kode', 'petak', 'jenis_tanaman'],
    selects: [
      {
        field: 'kondisi',
        label: 'Kondisi',
        options: ['Baik', 'Tumbuh', 'Sedang', 'Mati'].map((value) => ({ value, label: value })),
      },
      {
        field: 'status_validasi',
        label: 'Validasi',
        options: ['Perlu Review', 'Disetujui', 'Ditolak'].map((value) => ({ value, label: value })),
      },
    ],
    pageLength: 25,
  }
}

/** Waypoint bersifat nasional (tanpa field parent di mock). */
export const WAYPOINT_LIST_CONFIG: ListConfig = {
  doctype: 'Waypoint',
  fields: ['name', 'kode', 'nama', 'tipe', 'catatan'],
  columns: [
    { key: 'kode', label: 'Kode', sortable: true, width: '140px' },
    { key: 'nama', label: 'Nama', sortable: true },
    { key: 'tipe', label: 'Tipe', sortable: true, width: '140px' },
    { key: 'catatan', label: 'Catatan' },
  ],
  orderBy: 'kode asc',
  searchFields: ['kode', 'nama', 'catatan'],
}

/**
 * Resource pencarian SK untuk kotak cari di peta. Pemanggil mengisi kueri
 * lewat `.update({ orFilters })` lalu `.reload()`.
 */
export function searchSkList(): ReturnType<typeof listResource> {
  return listResource(SK_REHAB_LIST)
}

/** Bbox gabungan blok sebuah SK (untuk memusatkan peta); `null` bila kosong. */
export async function skExtent(sk: string): Promise<BboxTuple | null> {
  const config = blokList(sk)
  const rows = await fetchAllRows(config, {
    filters: config.filters ?? [],
    orFilters: [],
    orderBy: config.orderBy ?? 'kode asc',
  })
  const boxes = rows
    .map((row) => row.bbox)
    .filter(
      (bbox): bbox is BboxTuple =>
        Array.isArray(bbox) && bbox.length === 4 && bbox.every((n) => Number.isFinite(n)),
    )
  return unionBboxes(boxes)
}

/** Opsi `{ value, label }` untuk Select SK Rehab DAS (value = name). */
export async function skSelectOptions(): Promise<{ value: string; label: string }[]> {
  const rows = await fetchAllRows(SK_REHAB_LIST, {
    filters: [],
    orFilters: [],
    orderBy: 'nomor_sk asc',
  })
  return rows.map((row) => ({
    value: String(row.name),
    label: String(row.nomor_sk ?? row.name),
  }))
}

/** Field wilayah/DAS pada SK Rehab DAS yang boleh difilter. */
export type SkRegionField = 'provinsi' | 'kabupaten' | 'kecamatan' | 'desa' | 'nama_das' | 'sub_das'

/** Baris ringkas SK untuk mengisi opsi filter wilayah/DAS. */
export interface SkRegionRow {
  name: string
  provinsi: string
  kabupaten: string
  kecamatan: string
  desa: string
  nama_das: string
  sub_das: string
}

export async function skRegionRows(): Promise<SkRegionRow[]> {
  const rows = await fetchAllRows(SK_REHAB_LIST, {
    filters: [],
    orFilters: [],
    orderBy: 'nomor_sk asc',
  })
  return rows.map((row) => ({
    name: String(row.name ?? ''),
    provinsi: String(row.provinsi ?? ''),
    kabupaten: String(row.kabupaten ?? ''),
    kecamatan: String(row.kecamatan ?? ''),
    desa: String(row.desa ?? ''),
    nama_das: String(row.nama_das ?? ''),
    sub_das: String(row.sub_das ?? ''),
  }))
}

/** Nilai unik non-kosong dari sebuah field wilayah, terurut. */
export function distinctValues(rows: SkRegionRow[], key: SkRegionField): string[] {
  const set = new Set<string>()
  for (const row of rows) {
    const value = row[key]
    if (value) set.add(value)
  }
  return [...set].sort((a, b) => a.localeCompare(b))
}

/** Nama SK yang cocok dengan seluruh filter wilayah/DAS yang diberikan. */
export async function skNamesMatching(filters: ListFilter[]): Promise<string[]> {
  if (!filters.length) return []
  const rows = await fetchAllRows(SK_REHAB_LIST, {
    filters,
    orFilters: [],
    orderBy: 'nomor_sk asc',
  })
  return rows.map((row) => String(row.name ?? '')).filter(Boolean)
}

/** Opsi jenis tanaman (name → nama) untuk filter peta. */
export async function jenisTanamanOptions(): Promise<{ value: string; label: string }[]> {
  const rows = await fetchAllRows(JENIS_TANAMAN_LIST_CONFIG, {
    filters: [],
    orFilters: [],
    orderBy: 'nama asc',
  })
  return rows.map((row) => ({
    value: String(row.name),
    label: String(row.nama ?? row.name),
  }))
}

/** Konfigurasi ringan untuk mengambil nilai unik pelaksana pada Blok. */
const BLOK_PELAKSANA_CONFIG: ListConfig = {
  doctype: 'Blok',
  fields: ['name', 'pelaksana'],
  columns: [],
  orderBy: 'kode asc',
}

/** Nilai unik non-kosong pelaksana pada seluruh Blok, terurut. */
export async function blokPelaksanaOptions(): Promise<{ value: string; label: string }[]> {
  const rows = await fetchAllRows(BLOK_PELAKSANA_CONFIG, {
    filters: [],
    orFilters: [],
    orderBy: 'kode asc',
  })
  const set = new Set<string>()
  for (const row of rows) {
    const value = String(row.pelaksana ?? '').trim()
    if (value) set.add(value)
  }
  return [...set].sort((a, b) => a.localeCompare(b)).map((value) => ({ value, label: value }))
}
