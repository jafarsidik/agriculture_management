export interface Session {
  user: string
  full_name: string
  roles: string[]
}

export type ListFilterValue = string | number | boolean | null

export interface ListFilters {
  [field: string]: ListFilterValue
}

export type FilterOperator =
  | '='
  | '!='
  | 'like'
  | 'not like'
  | 'in'
  | '>'
  | '<'
  | '>='
  | '<='

/** Bentuk filter frappe: `[field, operator, value]`. */
export type ListFilter = [string, FilterOperator, unknown]

export type CellFormat = 'text' | 'number' | 'date' | 'area'

export interface TableColumn {
  key: string
  label: string
  align?: 'start' | 'end'
  sortable?: boolean
  format?: CellFormat
  /** Lebar track CSS grid; default `minmax(0,1fr)`. */
  width?: string
}

export interface FilterOption {
  value: string
  label: string
}

export interface FilterSelect {
  field: string
  label: string
  options: FilterOption[]
}

/**
 * Konfigurasi tabel generik. Pengetahuan API (doctype, field, kolom, filter)
 * hidup di modul `src/api/*.ts`; `DataTable` hanya mengonsumsi objek ini.
 */
export interface ListConfig {
  doctype: string
  fields: string[]
  columns: TableColumn[]
  /** `field asc|desc`; default key kolom pertama. */
  orderBy?: string
  /** Filter tetap yang selalu dipasang. */
  filters?: ListFilter[]
  /** Field untuk kotak cari (`or_filters` like). */
  searchFields?: string[]
  /** Dropdown filter di FilterBar. */
  selects?: FilterSelect[]
  pageLength?: number
  /** Batas baris saat ekspor CSV; default 100000. */
  exportLimit?: number
  cache?: string | (() => string)
}

export interface GeoJsonFeature<Props = Record<string, unknown>> {
  type: 'Feature'
  geometry: {
    type: string
    coordinates: unknown
  }
  properties: Props
}

export interface GeoJsonFeatureCollection<Props = Record<string, unknown>> {
  type: 'FeatureCollection'
  features: Array<GeoJsonFeature<Props>>
}
