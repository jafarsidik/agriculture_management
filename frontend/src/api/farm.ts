import type { ListConfig, ListFilter } from './types'
import { fetchAllRows, listResource } from './resource'
import { unionBboxes, type BboxTuple } from '@/utils/geo'

/** Daftar Farm untuk kotak cari & filter peta. */
export const FARM_LIST: ListConfig = {
  doctype: 'Farm',
  fields: ['name', 'farm_name', 'farm_code', 'province', 'location', 'status', 'total_area', 'owner_name'],
  columns: [
    { key: 'farm_name', label: 'Farm', sortable: true },
    { key: 'farm_code', label: 'Kode', sortable: true, width: '120px' },
    { key: 'province', label: 'Provinsi', sortable: true },
    { key: 'location', label: 'Lokasi' },
    { key: 'status', label: 'Status', sortable: true, width: '120px' },
  ],
  orderBy: 'farm_name asc',
  searchFields: ['farm_name', 'farm_code', 'province', 'location'],
}

/** Resource pencarian Farm untuk kotak cari di peta. */
export function searchFarm(): ReturnType<typeof listResource> {
  return listResource(FARM_LIST)
}

const PLOT_BBOX_LIST: ListConfig = {
  doctype: 'Farm Plot',
  fields: ['name', 'bbox'],
  columns: [],
  orderBy: 'name asc',
}

/** Bbox gabungan semua Farm Plot milik satu Farm; `null` bila kosong. */
export async function farmExtent(farm: string): Promise<BboxTuple | null> {
  const filters: ListFilter[] = [['farm', '=', farm]]
  const rows = await fetchAllRows(PLOT_BBOX_LIST, {
    filters,
    orFilters: [],
    orderBy: 'name asc',
  })
  const boxes = rows
    .map((row) => row.bbox)
    .filter(
      (bbox): bbox is BboxTuple =>
        Array.isArray(bbox) && bbox.length === 4 && bbox.every((n) => Number.isFinite(n)),
    )
  return unionBboxes(boxes)
}

/** Field Farm yang boleh difilter (provinsi/lokasi/status). */
export type FarmRegionField = 'province' | 'location' | 'status'

export interface FarmRegionRow {
  name: string
  province: string
  location: string
  status: string
}

export async function farmRegionRows(): Promise<FarmRegionRow[]> {
  const rows = await fetchAllRows(FARM_LIST, {
    filters: [],
    orFilters: [],
    orderBy: 'farm_name asc',
  })
  return rows.map((row) => ({
    name: String(row.name ?? ''),
    province: String(row.province ?? ''),
    location: String(row.location ?? ''),
    status: String(row.status ?? ''),
  }))
}

/** Nilai unik non-kosong dari sebuah field Farm, terurut. */
export function distinctValues(rows: FarmRegionRow[], key: FarmRegionField): string[] {
  const set = new Set<string>()
  for (const row of rows) {
    const value = row[key]
    if (value) set.add(value)
  }
  return [...set].sort((a, b) => a.localeCompare(b))
}

/** Nama Farm yang cocok dengan seluruh filter yang diberikan. */
export async function farmNamesMatching(filters: ListFilter[]): Promise<string[]> {
  if (!filters.length) return []
  const rows = await fetchAllRows(FARM_LIST, {
    filters,
    orFilters: [],
    orderBy: 'farm_name asc',
  })
  return rows.map((row) => String(row.name ?? '')).filter(Boolean)
}

const CROP_LIST: ListConfig = {
  doctype: 'Crop',
  fields: ['name', 'crop_name'],
  columns: [],
  orderBy: 'crop_name asc',
}

/** Opsi Crop (name → crop_name) untuk filter peta. */
export async function cropOptions(): Promise<{ value: string; label: string }[]> {
  const rows = await fetchAllRows(CROP_LIST, {
    filters: [],
    orFilters: [],
    orderBy: 'crop_name asc',
  })
  return rows.map((row) => ({
    value: String(row.name),
    label: String(row.crop_name ?? row.name),
  }))
}

/** Nilai unik non-kosong owner Farm, terurut. */
export async function farmOwnerOptions(): Promise<{ value: string; label: string }[]> {
  const rows = await fetchAllRows(FARM_LIST, {
    filters: [],
    orFilters: [],
    orderBy: 'farm_name asc',
  })
  const set = new Set<string>()
  for (const row of rows) {
    const value = String(row.owner_name ?? '').trim()
    if (value) set.add(value)
  }
  return [...set].sort((a, b) => a.localeCompare(b)).map((value) => ({ value, label: value }))
}