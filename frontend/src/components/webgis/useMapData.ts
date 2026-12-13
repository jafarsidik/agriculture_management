import { markRaw, ref, type Ref } from 'vue'
import { getDevices, getFeatures } from '@/api/gis'
import type { DevicePoint, FeatureQuery, MapFeatureCollection, MapLayerId } from '@/api/gis'
import type { ListFilter } from '@/api/types'
import { BboxCache, bboxCacheKey } from '@/utils/bboxCache'
import { friendlyError } from '@/utils/errors'
import { collectionBbox, collectionStats, type CollectionStats } from '@/utils/geojson'
import type { BboxTuple } from '@/utils/geo'
import { LAYER_DEFS, dateFieldFor, type LayerDef } from './layers'
import type { MapLayerState } from './types'

/** Resource minimal yang dipakai `useMapData` (memudahkan pengetesan). */
interface FeatureResource {
  submit: () => Promise<unknown>
  abort: () => void
}

export interface UseMapDataOptions {
  defs?: LayerDef[]
  cache?: BboxCache<MapFeatureCollection>
  loader?: (query: FeatureQuery) => FeatureResource
  /** Loader khusus layer Device (posisi perangkat), terpisah dari getFeatures. */
  deviceLoader?: () => FeatureResource
}

export interface UseMapData {
  layers: Ref<MapLayerState[]>
  sk: Ref<string | null>
  /** Cakupan SK hasil filter wilayah/DAS; `null` = tanpa cakupan, `[]` = kosong. */
  skScope: Ref<string[] | null>
  extraFilters: Ref<Record<string, string>>
  dateFrom: Ref<string>
  dateTo: Ref<string>
  loading: Ref<boolean>
  error: Ref<string | null>
  load(bbox: BboxTuple, zoom: number): Promise<void>
  /** Bersihkan cache lalu muat ulang bbox/zoom terakhir (setelah aksi tulis). */
  reload(): Promise<void>
  setSk(sk: string | null): void
  setSkScope(names: string[] | null): void
  setExtraFilter(field: string, value: string): void
  /** Rentang tanggal (YYYY-MM-DD); string kosong = batas itu tidak dipakai. */
  setDateRange(from: string, to: string): void
  setVisible(id: MapLayerId, visible: boolean): void
  setOpacity(id: MapLayerId, opacity: number): void
  /** Bbox data layer yang termuat (untuk “zoom to layer”); `null` bila kosong. */
  layerBbox(id: MapLayerId): BboxTuple | null
  /** Ringkasan fitur + luas layer yang termuat; `null` bila belum ada data. */
  layerStats(id: MapLayerId): CollectionStats | null
}

function isAbortError(err: unknown): boolean {
  return typeof err === 'object' && err !== null && (err as { name?: string }).name === 'AbortError'
}

/** Loader default layer Device: posisi perangkat, baris tanpa koordinat dilewati. */
function defaultDeviceLoader(): FeatureResource {
  const resource = getDevices()
  return {
    abort: () => resource.abort(),
    submit: async () => {
      const rows = ((await resource.submit()) as DevicePoint[] | null) ?? []
      const features = rows
        .filter((row) => row.latitude !== null && row.longitude !== null)
        .map((row) => ({
          type: 'Feature' as const,
          properties: {
            device_id: row.device_id,
            surveyor: row.surveyor,
            status: row.status,
            last_seen: row.last_seen,
          },
          geometry: {
            type: 'Point' as const,
            coordinates: [row.longitude as number, row.latitude as number] as [number, number],
          },
        }))
      return { type: 'FeatureCollection' as const, features }
    },
  }
}

/**
 * Sisi halaman untuk data peta: memuat GeoJSON per layer dari `gis.getFeatures`
 * dengan pembatalan permintaan lama, cache bbox, dan filter parent per SK.
 * Hasilnya diturunkan ke `WebGisMap` lewat `layers[].data`.
 */
export function useMapData(options: UseMapDataOptions = {}): UseMapData {
  const defs = options.defs ?? LAYER_DEFS
  const cache = options.cache ?? new BboxCache<MapFeatureCollection>()
  const loader = options.loader ?? getFeatures
  const deviceLoader = options.deviceLoader ?? defaultDeviceLoader

  const layers = ref<MapLayerState[]>(
    defs.map((def) => ({
      id: def.id,
      label: def.label,
      visible: def.id === 'farm_plot' || def.id === 'plant_geotag' || def.id === 'farm_activity',
      opacity: 1,
      data: null,
    })),
  )
  const sk = ref<string | null>(null)
  const skScope = ref<string[] | null>(null)
  const extraFilters = ref<Record<string, string>>({})
  const dateFrom = ref('')
  const dateTo = ref('')
  const loading = ref(false)
  const error = ref<string | null>(null)

  /** Resource aktif per layer, untuk abort saat ada permintaan baru. */
  const pending = new Map<MapLayerId, FeatureResource>()
  /** Token per layer; hasil yang tokennya sudah usang diabaikan. */
  const tokens = new Map<MapLayerId, number>()
  let inFlight = 0
  /** Permintaan terakhir, dipakai `reload()` setelah aksi tulis. */
  let lastRequest: { bbox: BboxTuple; zoom: number } | null = null

  function stateFor(id: MapLayerId): MapLayerState | undefined {
    return layers.value.find((layer) => layer.id === id)
  }

  /** Filter cakupan Farm/Provinsi/Lokasi untuk layer yang punya konsep farm. */
  function scopeFilters(def: LayerDef): ListFilter[] {
    const scope = skScope.value
    if (scope === null) return []
    // Device tidak terikat farm; Waypoint tidak punya kolom farm.
    if (def.id === 'device' || def.id === 'waypoint') return []
    // Layer Farm difilter menurut namanya; layer lain menurut `farm` (Plant
    // Geotag diterjemahkan server menjadi farm_plot).
    if (def.id === 'farm') return [['name', 'in', scope]]
    return [['farm', 'in', scope]]
  }

  function filtersFor(def: LayerDef): ListFilter[] {
    let filters: ListFilter[]
    if (skScope.value !== null) {
      filters = scopeFilters(def)
    } else {
      filters = def.filters(sk.value)
    }
    for (const field of def.filterFields) {
      const value = extraFilters.value[field]
      if (value) filters.push([field, '=', value])
    }
    // Rentang waktu: batas atas + ' 23:59:59' agar seluruh hari terakhir ikut.
    const dateField = dateFieldFor(def.id)
    if (dateField) {
      if (dateFrom.value) filters.push([dateField, '>=', dateFrom.value])
      if (dateTo.value) filters.push([dateField, '<=', `${dateTo.value} 23:59:59`])
    }
    return filters
  }

  async function load(bbox: BboxTuple, zoom: number): Promise<void> {
    lastRequest = { bbox, zoom }
    error.value = null

    // Cakupan wilayah/DAS yang kosong: jangan memuat apa pun (dan buang data
    // lama) agar tidak menampilkan hasil yang sudah tidak relevan.
    if (skScope.value !== null && skScope.value.length === 0) {
      for (const layer of layers.value) {
        if (layer.visible) layer.data = null
      }
      return
    }

    const jobs: Promise<void>[] = []

    for (const def of defs) {
      const state = stateFor(def.id)
      if (!state || !state.visible) continue

      const filters = filtersFor(def)
      const key = bboxCacheKey(def.id, bbox, zoom, filters)
      const cached = cache.get(key)
      if (cached) {
        // Cache-hit adalah keadaan terbaru untuk layer ini: hentikan permintaan
        // lama dan naikkan token agar hasilnya tidak menimpa cache.
        pending.get(def.id)?.abort()
        pending.delete(def.id)
        tokens.set(def.id, (tokens.get(def.id) ?? 0) + 1)
        state.data = markRaw(cached)
        continue
      }

      pending.get(def.id)?.abort()
      const resource =
        def.id === 'device' ? deviceLoader() : loader({ layer: def.id, bbox, zoom, filters })
      pending.set(def.id, resource)
      const myToken = (tokens.get(def.id) ?? 0) + 1
      tokens.set(def.id, myToken)

      jobs.push(
        (async () => {
          try {
            const result = (await resource.submit()) as MapFeatureCollection | null
            if (tokens.get(def.id) !== myToken) return
            if (result) {
              const data = markRaw(result)
              state.data = data
              cache.set(key, data)
            }
          } catch (err) {
            if (isAbortError(err)) return
            if (tokens.get(def.id) === myToken) {
              error.value = friendlyError(err, 'Gagal memuat data peta')
            }
          } finally {
            if (pending.get(def.id) === resource) pending.delete(def.id)
          }
        })(),
      )
    }

    if (jobs.length === 0) return
    inFlight++
    loading.value = true
    await Promise.all(jobs)
    inFlight--
    if (inFlight <= 0) loading.value = false
  }

  async function reload(): Promise<void> {
    if (!lastRequest) return
    cache.clear()
    await load(lastRequest.bbox, lastRequest.zoom)
  }

  function setSk(value: string | null): void {
    sk.value = value
    // Memilih SK berarti "tampilkan seluruh data SK ini": semua layer dinyalakan
    // agar filter parent langsung terlihat.
    if (value) {
      for (const layer of layers.value) layer.visible = true
    }
  }

  /** Tetapkan cakupan SK (hasil filter wilayah/DAS). `null` = lepas cakupan. */
  function setSkScope(names: string[] | null): void {
    skScope.value = names
    if (names && names.length) {
      for (const layer of layers.value) layer.visible = true
    }
  }

  function setExtraFilter(field: string, value: string): void {
    if (value) extraFilters.value = { ...extraFilters.value, [field]: value }
    else {
      const next = { ...extraFilters.value }
      delete next[field]
      extraFilters.value = next
    }
  }

  function setDateRange(from: string, to: string): void {
    dateFrom.value = from
    dateTo.value = to
  }

  function setVisible(id: MapLayerId, visible: boolean): void {
    const state = stateFor(id)
    if (!state) return
    state.visible = visible
    if (!visible) state.data = null
  }

  function setOpacity(id: MapLayerId, opacity: number): void {
    const state = stateFor(id)
    if (state) state.opacity = opacity
  }

  // Memo per-objek data: menghindari menelusuri GeoJSON besar berulang kali
  // untuk bbox/jumlah/luas saat panel dirender.
  const bboxMemo = new WeakMap<MapFeatureCollection, BboxTuple | null>()
  const statsMemo = new WeakMap<MapFeatureCollection, CollectionStats>()

  function layerBbox(id: MapLayerId): BboxTuple | null {
    const data = stateFor(id)?.data
    if (!data) return null
    const cached = bboxMemo.get(data)
    if (cached !== undefined) return cached
    const bbox = collectionBbox(data)
    bboxMemo.set(data, bbox)
    return bbox
  }

  function layerStats(id: MapLayerId): CollectionStats | null {
    const data = stateFor(id)?.data
    if (!data) return null
    const cached = statsMemo.get(data)
    if (cached) return cached
    const stats = collectionStats(data)
    statsMemo.set(data, stats)
    return stats
  }

  return {
    layers,
    sk,
    skScope,
    extraFilters,
    dateFrom,
    dateTo,
    loading,
    error,
    load,
    reload,
    setSk,
    setSkScope,
    setExtraFilter,
    setDateRange,
    setVisible,
    setOpacity,
    layerBbox,
    layerStats,
  }
}
