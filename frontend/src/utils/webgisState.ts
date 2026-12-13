/** State WebGIS yang bisa dibagikan lewat URL (filter, tanggal, layer). */
export interface WebgisUrlState {
  sk: string
  provinsi: string
  kabupaten: string
  status: string
  kondisi: string
  validasi: string
  crop: string
  dateFrom: string
  dateTo: string
  layers: string[]
}

const TEXT_KEYS = [
  'sk',
  'provinsi',
  'kabupaten',
  'status',
  'kondisi',
  'validasi',
  'crop',
  'dateFrom',
  'dateTo',
] as const

export const EMPTY_WEBGIS_STATE: WebgisUrlState = {
  sk: '',
  provinsi: '',
  kabupaten: '',
  status: '',
  kondisi: '',
  validasi: '',
  crop: '',
  dateFrom: '',
  dateTo: '',
  layers: [],
}

/** Serialisasi state ke query string (tanpa `?`); nilai kosong dilewati. */
export function encodeState(state: Partial<WebgisUrlState>): string {
  const params = new URLSearchParams()
  for (const key of TEXT_KEYS) {
    const value = state[key]
    if (typeof value === 'string' && value) params.set(key, value)
  }
  if (Array.isArray(state.layers) && state.layers.length > 0) {
    params.set('layers', state.layers.join(','))
  }
  return params.toString()
}

/** Baca state dari query string; nilai yang tidak ada jatuh ke default kosong. */
export function decodeState(search: string): WebgisUrlState {
  const normalized = search.startsWith('?') ? search.slice(1) : search
  const params = new URLSearchParams(normalized)
  const out: WebgisUrlState = { ...EMPTY_WEBGIS_STATE }
  for (const key of TEXT_KEYS) out[key] = params.get(key) ?? ''
  const layers = params.get('layers')
  out.layers = layers ? layers.split(',').filter(Boolean) : []
  return out
}