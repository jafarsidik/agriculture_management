import { API_MODULE_PREFIX, registerMockFetcher } from '../transport'
import { clusterPoints } from './cluster'
import type { MapFeature } from './cluster'
import { DAS_AREAS } from './fixtures/das'
import { makeSurveyorRoute, makeSurveyorSessions } from './fixtures/monitoring'
import { hashSeed, mulberry32 } from './prng'
import { rowsFor, store } from './store'

export interface MockRequest {
  url: string
  params?: Record<string, unknown>
  signal?: AbortSignal
}

type Handler = (params: Record<string, unknown>) => unknown
type FilterTuple = [string, string, unknown]

const KNOWN_LAYERS = ['tanaman', 'waypoint', 'blok', 'petak']

const round6 = (value: number) => Number(value.toFixed(6))

function abortError(): DOMException {
  return new DOMException('Permintaan dibatalkan', 'AbortError')
}

function defaultLatency(): number {
  return 120 + Math.floor(Math.random() * 180)
}

/** Tidur yang bisa dibatalkan; menolak `AbortError` bila signal sudah/akan abort. */
function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(abortError())
      return
    }
    const onAbort = () => {
      clearTimeout(timer)
      reject(abortError())
    }
    const timer = setTimeout(() => {
      // Lepas listener agar tidak menumpuk pada signal yang dipakai berulang.
      signal?.removeEventListener('abort', onAbort)
      if (signal?.aborted) {
        reject(abortError())
        return
      }
      resolve()
    }, ms)
    signal?.addEventListener('abort', onAbort, { once: true })
  })
}

function normalizeFilters(filters: unknown): FilterTuple[] {
  if (!filters) return []
  if (Array.isArray(filters)) {
    const tuples: FilterTuple[] = []
    for (const entry of filters) {
      if (!Array.isArray(entry) || entry.length === 0) continue
      if (entry.length >= 3) tuples.push([String(entry[0]), String(entry[1]), entry[2]])
      else tuples.push([String(entry[0]), '=', entry[1]])
    }
    return tuples
  }
  if (typeof filters === 'object') {
    return Object.entries(filters as Record<string, unknown>).map(([field, value]) => {
      // Frappe juga menerima bentuk objek ber-operator: `{ field: ['like', '%x%'] }`.
      if (Array.isArray(value) && value.length >= 2) {
        return [field, String(value[0]), value[1]] as FilterTuple
      }
      return [field, '=', value] as FilterTuple
    })
  }
  return []
}

function matchesFilter(row: Record<string, unknown>, [field, op, value]: FilterTuple): boolean {
  const actual = row[field]
  switch (op) {
    case '=':
    case '==':
      return String(actual) === String(value)
    case '!=':
      return String(actual) !== String(value)
    case 'like': {
      const needle = String(value).replace(/%/g, '').toLowerCase()
      return String(actual ?? '')
        .toLowerCase()
        .includes(needle)
    }
    case 'not like': {
      const needle = String(value).replace(/%/g, '').toLowerCase()
      return !String(actual ?? '')
        .toLowerCase()
        .includes(needle)
    }
    case 'in': {
      const list = Array.isArray(value) ? value.map(String) : [String(value)]
      return list.includes(String(actual))
    }
    case '>':
      return Number(actual) > Number(value)
    case '<':
      return Number(actual) < Number(value)
    case '>=':
      return Number(actual) >= Number(value)
    case '<=':
      return Number(actual) <= Number(value)
    default:
      return true
  }
}

/** Baris dataset untuk doctype yang dikenal, atau melempar bila tidak dikenal. */
function requireDoctype(doctype: string): Record<string, unknown>[] {
  if (!(doctype in store.datasets)) {
    throw new Error(`mock: doctype tidak dikenal: ${doctype}`)
  }
  return rowsFor(doctype)
}

function applyList(params: Record<string, unknown>): Record<string, unknown>[] {
  const doctype = String(params.doctype ?? '')
  let rows = [...requireDoctype(doctype)]

  const filters = normalizeFilters(params.filters)
  if (filters.length) {
    rows = rows.filter((row) => filters.every((filter) => matchesFilter(row, filter)))
  }

  // `or_filters` (dipakai kotak cari): minimal satu cocok. Diterapkan setelah
  // `filters` (AND), sehingga baris harus lolos keduanya.
  const orFilters = normalizeFilters(params.or_filters)
  if (orFilters.length) {
    rows = rows.filter((row) => orFilters.some((filter) => matchesFilter(row, filter)))
  }

  const orderBy = params.order_by ? String(params.order_by) : ''
  if (orderBy) {
    const parts = orderBy.trim().split(/\s+/)
    const field = parts[0].replace(/^`|`$/g, '')
    const dir = (parts[1] ?? 'asc').toLowerCase() === 'desc' ? -1 : 1
    rows.sort((a, b) => {
      const av = a[field]
      const bv = b[field]
      if (av === bv) return 0
      if (av == null) return -1 * dir
      if (bv == null) return 1 * dir
      if (typeof av === 'number' && typeof bv === 'number') return (av - bv) * dir
      return String(av).localeCompare(String(bv)) * dir
    })
  }

  const start = params.limit_start != null ? Number(params.limit_start) : 0
  const length =
    params.limit_page_length != null ? Number(params.limit_page_length) : rows.length
  const paged = rows.slice(start, start + length)

  const fields = params.fields
  if (Array.isArray(fields) && fields.length) {
    const names = fields.map((field) => String(field).replace(/^`|`$/g, ''))
    return paged.map((row) => {
      const out: Record<string, unknown> = {}
      for (const name of names) out[name] = row[name]
      return out
    })
  }
  return paged
}

const USER_ROLES: Record<string, string[]> = {
  administrator: ['Master Admin'],
  admin: ['Admin'],
  surveyor: ['Surveyor'],
  konsultan: ['Konsultan'],
}

const MOCK_USER_KEY = 'geotag_das.mock_user'
const DEFAULT_MOCK_USER = 'Administrator'

let overrideMockUser: string | null = null

/**
 * Pilih user mock (mis. `'Konsultan'`) agar seluruh role bisa didemokan tanpa
 * backend. `null` mengembalikan ke default. Berguna untuk demo read-only.
 */
export function setMockUser(name: string | null): void {
  overrideMockUser = name
}

/**
 * User aktif di mode mock: `setMockUser` > query `?mock_user=` > localStorage >
 * default `Administrator`.
 */
export function resolveMockUser(): string {
  if (overrideMockUser) return overrideMockUser
  if (typeof window !== 'undefined') {
    const fromQuery = new URLSearchParams(window.location.search).get('mock_user')
    if (fromQuery) return fromQuery
    const stored = window.localStorage?.getItem(MOCK_USER_KEY)
    if (stored) return stored
  }
  return DEFAULT_MOCK_USER
}

function titleCase(value: string): string {
  return value.replace(/\b\w/g, (char) => char.toUpperCase())
}

function userDoc(name: string): Record<string, unknown> {
  const roles = USER_ROLES[name.trim().toLowerCase()] ?? ['Konsultan']
  return {
    name,
    full_name: titleCase(name),
    enabled: 1,
    roles: roles.map((role) => ({ role })),
  }
}

function getDoc(params: Record<string, unknown>): Record<string, unknown> {
  const doctype = String(params.doctype ?? '')
  const name = String(params.name ?? '')
  if (doctype === 'User') return userDoc(name)
  const doc = rowsFor(doctype).find((row) => String(row.name) === name)
  if (!doc) throw new Error(`mock: ${doctype} ${name} tidak ditemukan`)
  return doc
}

let exportSeq = 0

/** Nama job ekspor berurutan `EXP-####`, melanjutkan nomor tertinggi yang ada. */
function nextExportJobName(): string {
  const used = rowsFor('Export Job')
    .map((row) => Number(String(row.name ?? '').replace(/^EXP-/, '')))
    .filter((value) => Number.isFinite(value))
  const next = Math.max(exportSeq, ...used) + 1
  exportSeq = next
  return `EXP-${String(next).padStart(4, '0')}`
}

let shareSeq = 0

/** Nama tautan publik berurutan `SHR-####`. */
function nextShareName(): string {
  const used = rowsFor('Share WebGIS')
    .map((row) => Number(String(row.name ?? '').replace(/^SHR-/, '')))
    .filter((value) => Number.isFinite(value))
  const next = Math.max(shareSeq, ...used) + 1
  shareSeq = next
  return `SHR-${String(next).padStart(4, '0')}`
}

function insertDoc(params: Record<string, unknown>): Record<string, unknown> {
  const doc = (params.doc as Record<string, unknown>) ?? {}
  const doctype = String(doc.doctype ?? params.doctype ?? '')
  const rows = requireDoctype(doctype)
  const fallback =
    doctype === 'Export Job'
      ? nextExportJobName()
      : doctype === 'Share WebGIS'
        ? nextShareName()
        : `${doctype || 'DOKUMEN'}-${Date.now()}`
  const name = String(doc.name ?? doc.nama ?? fallback)
  const created: Record<string, unknown> = { ...doc, name, doctype }
  if (
    (doctype === 'Export Job' || doctype === 'Share WebGIS') &&
    created.creation == null
  ) {
    created.creation = new Date().toISOString().slice(0, 19).replace('T', ' ')
  }
  rows.push(created)
  return created
}

function setValue(params: Record<string, unknown>): Record<string, unknown> {
  const doctype = String(params.doctype ?? '')
  const name = String(params.name ?? '')
  // `createListResource`/`setValueResource` mengirim `fieldname` sebagai dict;
  // `values` dipertahankan untuk kompatibilitas pemanggil lama.
  const values =
    (params.fieldname as Record<string, unknown>) ??
    (params.values as Record<string, unknown>) ??
    {}
  const doc = rowsFor(doctype).find((row) => String(row.name) === name)
  if (!doc) throw new Error(`mock: ${doctype} ${name} tidak ditemukan`)
  Object.assign(doc, values)
  return doc
}

function deleteDoc(params: Record<string, unknown>): { message: string } {
  const doctype = String(params.doctype ?? '')
  const name = String(params.name ?? '')
  const rows = rowsFor(doctype)
  const index = rows.findIndex((row) => String(row.name) === name)
  if (index >= 0) rows.splice(index, 1)
  return { message: 'ok' }
}

function getFeatures(params: Record<string, unknown>): unknown {
  const layer = String(params.layer ?? 'tanaman')
  const zoom = params.zoom != null ? Number(params.zoom) : 12

  if (!KNOWN_LAYERS.includes(layer)) {
    throw new Error(`mock: layer tidak dikenal: ${layer}`)
  }

  if (layer === 'blok' || layer === 'petak') {
    const doctype = layer === 'blok' ? 'Blok' : 'Petak'
    let rows = rowsFor(doctype)

    const filters = normalizeFilters(params.filters)
    if (filters.length) {
      rows = rows.filter((row) => filters.every((filter) => matchesFilter(row, filter)))
    }

    const bbox = params.bbox as [number, number, number, number] | undefined
    if (Array.isArray(bbox) && bbox.length === 4) {
      const [west, south, east, north] = bbox
      rows = rows.filter((row) => {
        const box = row.bbox
        if (!Array.isArray(box) || box.length !== 4) return false
        const [w, s, e, n] = box as [number, number, number, number]
        return e >= west && w <= east && n >= south && s <= north
      })
    }

    const limit = params.limit != null ? Number(params.limit) : 50000
    const features = rows.slice(0, limit).map((row) => ({
      type: 'Feature' as const,
      geometry: row.boundary,
      properties: row,
    }))
    return { type: 'FeatureCollection', features }
  }

  let points: MapFeature[]
  if (layer === 'waypoint') {
    points = rowsFor('Waypoint').map((row) => {
      // DocType nyata menyimpan longitude/latitude; fixture seed memakai `posisi`.
      const coordinates =
        typeof row.longitude === 'number' && typeof row.latitude === 'number'
          ? ([row.longitude, row.latitude] as [number, number])
          : (row.posisi as [number, number])
      return {
        type: 'Feature' as const,
        geometry: { type: 'Point' as const, coordinates },
        properties: { ...row, posisi: coordinates },
      }
    })
  } else {
    points = store.tanamanFeatures
  }

  const bbox = params.bbox as [number, number, number, number] | undefined
  if (Array.isArray(bbox) && bbox.length === 4) {
    const [west, south, east, north] = bbox
    points = points.filter((feature) => {
      const [lng, lat] = feature.geometry.coordinates
      return lng >= west && lng <= east && lat >= south && lat <= north
    })
  }

  const filters = normalizeFilters(params.filters)
  if (filters.length) {
    points = points.filter((feature) =>
      filters.every((filter) => matchesFilter(feature.properties, filter)),
    )
  }

  const limit = params.limit != null ? Number(params.limit) : 50000
  return clusterPoints(points.slice(0, limit), zoom)
}

function getFeatureDetail(params: Record<string, unknown>): Record<string, unknown> {
  const doctype = String(params.doctype ?? '')
  const name = String(params.name ?? '')

  if (doctype === 'Tanaman') {
    const feature = store.tanamanFeatures.find(
      (item) => String(item.properties.name) === name || String(item.properties.kode) === name,
    )
    if (!feature) throw new Error(`mock: Tanaman ${name} tidak ditemukan`)
    return {
      name,
      ...feature.properties,
      posisi: feature.geometry.coordinates,
      foto: Array.from({ length: 3 }, (_, index) => ({
        url: `https://contoh.invalid/foto/${encodeURIComponent(name)}-${index + 1}.jpg`,
        tanggal: `2026-11-${String(10 + index).padStart(2, '0')}`,
        status_validasi: feature.properties.status_validasi,
        catatan: '',
      })),
    }
  }

  if (doctype === 'Blok') {
    const blok = rowsFor('Blok').find((row) => String(row.name) === name)
    if (!blok) throw new Error(`mock: Blok ${name} tidak ditemukan`)
    const tanaman = tanamanFor((props) => props.blok === name)
    return {
      name,
      doctype: 'Blok',
      sk_rehab_das: blok.sk_rehab_das,
      luas_ha: blok.luasan_ha,
      pemilik: blok.pemilik,
      jumlah_tanaman: tanaman.length,
      status_validasi: validasiSummary(tanaman),
      foto: [],
    }
  }

  if (doctype === 'Petak') {
    const petak = rowsFor('Petak').find((row) => String(row.name) === name)
    if (!petak) throw new Error(`mock: Petak ${name} tidak ditemukan`)
    const tanaman = tanamanFor((props) => props.petak === name)
    const parent = rowsFor('Blok').find((row) => String(row.name) === String(petak.blok))
    return {
      name,
      doctype: 'Petak',
      sk_rehab_das: parent?.sk_rehab_das ?? null,
      blok: petak.blok,
      luas_ha: petak.luasan_ha,
      pemilik: parent?.pemilik ?? '',
      jumlah_tanaman: tanaman.length,
      status_validasi: validasiSummary(tanaman),
      foto: [],
    }
  }

  if (doctype === 'SK Rehab DAS') {
    const sk = rowsFor('SK Rehab DAS').find((row) => String(row.name) === name)
    if (!sk) throw new Error(`mock: SK Rehab DAS ${name} tidak ditemukan`)
    const blokRows = rowsFor('Blok').filter((row) => String(row.sk_rehab_das) === name)
    const petakRows = rowsFor('Petak').filter((row) => String(row.blok).startsWith(name))
    const tanaman = tanamanFor((props) => props.sk_rehab_das === name)
    return {
      name,
      doctype: 'SK Rehab DAS',
      nama_das: sk.nama_das,
      luas_kewajiban_ha: sk.luas_kewajiban_ha,
      jumlah_blok: blokRows.length,
      jumlah_petak: petakRows.length,
      jumlah_tanaman: tanaman.length,
      status_validasi: validasiSummary(tanaman),
      foto: [],
    }
  }

  const doc = rowsFor(doctype).find((row) => String(row.name) === name)
  if (!doc) throw new Error(`mock: ${doctype} ${name} tidak ditemukan`)
  return { ...doc, doctype, foto: [] }
}

/** Fitur tanaman yang propertinya lolos predikat. */
function tanamanFor(
  predicate: (props: Record<string, unknown>) => boolean,
): MapFeature[] {
  return store.tanamanFeatures.filter((feature) => predicate(feature.properties))
}

/** Ringkasan validasi: Disetujui hanya bila ada tanaman dan semuanya disetujui. */
function validasiSummary(features: MapFeature[]): string {
  if (
    features.length > 0 &&
    features.every((feature) => feature.properties.status_validasi === 'Disetujui')
  ) {
    return 'Disetujui'
  }
  return 'Perlu Review'
}

function getSurveyorLive(): Array<Record<string, unknown>> {
  return rowsFor('Surveyor').map((surveyor, index) => {
    const das = DAS_AREAS[index % DAS_AREAS.length]
    const rnd = mulberry32(hashSeed(`live:${surveyor.name}`))
    return {
      surveyor: surveyor.name,
      nama: surveyor.nama,
      posisi: [
        round6(das.lng + (rnd() - 0.5) * 0.1),
        round6(das.lat + (rnd() - 0.5) * 0.1),
      ],
      kecepatan: Math.round(rnd() * 40) / 10,
      status_online: surveyor.status === 'Aktif' && index % 3 !== 2,
      waktu: '2026-11-18T09:30:00',
    }
  })
}

function getSurveyorRoute(params: Record<string, unknown>): unknown {
  return makeSurveyorRoute(String(params.surveyor ?? ''), String(params.tanggal ?? ''))
}

function getSurveyorSessions(params: Record<string, unknown>): unknown {
  return makeSurveyorSessions({
    surveyor: String(params.surveyor ?? ''),
    dari: String(params.dari ?? ''),
    sampai: String(params.sampai ?? ''),
  })
}

function getProgress(params: Record<string, unknown>): Record<string, unknown> {  const skName = String(params.sk_rehab_das ?? '')
  const sk = rowsFor('SK Rehab DAS').find((row) => String(row.name) === skName)
  if (!sk) throw new Error(`mock: SK Rehab DAS ${skName} tidak ditemukan`)

  const rencana = (sk.rencana_progres as Record<string, unknown>[]) ?? []
  const points = store.tanamanFeatures.filter(
    (feature) => feature.properties.sk_rehab_das === skName,
  )
  const countBy = (status: string) =>
    points.filter((feature) => feature.properties.status_validasi === status).length

  const disetujui = countBy('Disetujui')
  const review = countBy('Perlu Review')
  const ditolak = countBy('Ditolak')
  const total = points.length
  const targetTotal = rencana.length
    ? Number(rencana[rencana.length - 1].target_kumulatif_tanaman)
    : total

  // Realisasi kurva S berbeda per SK agar tabel global punya urutan bermakna:
  // SK `Selesai` berakhir di target, `Sedang Berjalan` di 45–85% target.
  const rnd = mulberry32(hashSeed(`realisasi:${skName}`))
  const finalRatio = sk.status === 'Selesai' ? 1 : 0.45 + rnd() * 0.4

  return {
    doughnut: {
      p0: disetujui,
      p1: review,
      p2: ditolak,
      sisa_kewajiban: Math.max(0, targetTotal - total),
      serah_terima: 0,
    },
    s_curve: {
      periode: rencana.map((row) => row.periode),
      rencana: rencana.map((row) => Number(row.target_kumulatif_tanaman)),
      realisasi: rencana.map((_, index) =>
        Math.round((targetTotal * finalRatio * (index + 1)) / rencana.length),
      ),
    },
    ringkasan: {
      luas_kewajiban: sk.luas_kewajiban_ha,
      jumlah_blok: rowsFor('Blok').filter((row) => row.sk_rehab_das === skName).length,
      jumlah_petak: rowsFor('Petak').filter((row) => String(row.blok).startsWith(skName)).length,
      jumlah_tanaman: total,
      jumlah_kegiatan: rowsFor('Kegiatan').filter((row) => row.sk_rehab_das === skName).length,
    },
  }
}

/** Bentuk respons `dashboard.get_progress` yang dipakai agregasi. */
interface ProgressShape {
  doughnut: Record<string, number>
  s_curve: { periode: string[]; rencana: number[]; realisasi: number[] }
  ringkasan: {
    luas_kewajiban: number
    jumlah_blok: number
    jumlah_petak: number
    jumlah_tanaman: number
    jumlah_kegiatan: number
  }
}

/** Agregat lintas SK untuk halaman `/dashboard` (read-only). */
function getOverview(): Record<string, unknown> {
  const skRows = rowsFor('SK Rehab DAS')
  const list = skRows.map((row) => ({
    row,
    progress: getProgress({
      sk_rehab_das: String(row.name),
    }) as unknown as ProgressShape,
  }))

  const periodeSet = new Set<string>()
  list.forEach(({ progress }) =>
    progress.s_curve.periode.forEach((periode) => periodeSet.add(periode)),
  )
  const periode = [...periodeSet].sort((a, b) => a.localeCompare(b))

  const sumAt = (key: 'rencana' | 'realisasi') =>
    periode.map((label) =>
      list.reduce((sum, { progress }) => {
        const index = progress.s_curve.periode.indexOf(label)
        return sum + (index >= 0 ? progress.s_curve[key][index] : 0)
      }, 0),
    )

  const sumDoughnut = (key: string) =>
    list.reduce((sum, { progress }) => sum + (progress.doughnut[key] ?? 0), 0)

  const sumRingkasan = (key: keyof ProgressShape['ringkasan']) =>
    list.reduce((sum, { progress }) => sum + progress.ringkasan[key], 0)

  const sk = list
    .map(({ row, progress }) => {
      const last = progress.s_curve.periode.length - 1
      const target = last >= 0 ? progress.s_curve.rencana[last] : 0
      const realisasi = last >= 0 ? progress.s_curve.realisasi[last] : 0
      return {
        name: String(row.name),
        nomor_sk: String(row.nomor_sk),
        nama_das: String(row.nama_das),
        provinsi: String(row.provinsi),
        status: String(row.status),
        luas_kewajiban_ha: Number(row.luas_kewajiban_ha),
        target_tanaman: target,
        realisasi_tanaman: realisasi,
        persen_realisasi: target > 0 ? Math.round((realisasi / target) * 100) : 0,
      }
    })
    .sort((a, b) => a.nomor_sk.localeCompare(b.nomor_sk))

  const targetTanaman = sk.reduce((sum, row) => sum + row.target_tanaman, 0)
  const realisasiTanaman = sk.reduce((sum, row) => sum + row.realisasi_tanaman, 0)

  return {
    ringkasan: {
      jumlah_sk: sk.length,
      luas_kewajiban_ha: sumRingkasan('luas_kewajiban'),
      jumlah_blok: sumRingkasan('jumlah_blok'),
      jumlah_petak: sumRingkasan('jumlah_petak'),
      jumlah_tanaman: sumRingkasan('jumlah_tanaman'),
      jumlah_kegiatan: sumRingkasan('jumlah_kegiatan'),
      target_tanaman: targetTanaman,
      realisasi_tanaman: realisasiTanaman,
      persen_realisasi:
        targetTanaman > 0 ? Math.round((realisasiTanaman / targetTanaman) * 100) : 0,
    },
    doughnut: {
      p0: sumDoughnut('p0'),
      p1: sumDoughnut('p1'),
      p2: sumDoughnut('p2'),
      sisa_kewajiban: sumDoughnut('sisa_kewajiban'),
      serah_terima: sumDoughnut('serah_terima'),
    },
    s_curve: {
      periode,
      rencana: sumAt('rencana'),
      realisasi: sumAt('realisasi'),
    },
    sk,
  }
}

/** Status keputusan device terhadap Surveyor (setujui/blokir). */
function decideDevice(params: Record<string, unknown>): Record<string, unknown> {
  const deviceId = String(params.device_id ?? '')
  const aksi = String(params.aksi ?? '')
  const doc = rowsFor('Device').find(
    (row) => String(row.device_id) === deviceId || String(row.name) === deviceId,
  )
  if (!doc) throw new Error(`mock: Device ${deviceId} tidak ditemukan`)
  if (aksi === 'setujui') doc.status = 'approved'
  else if (aksi === 'blokir') doc.status = 'blocked'
  else throw new Error(`mock: aksi device tidak dikenal: ${aksi}`)
  return doc
}

interface ImportJob {
  step: number
  total: number
  sk: string
}

const importJobs = new Map<string, ImportJob>()
let importSeq = 0

/** Mulai job impor boundary (mock: hanya metadata berkas yang diterima). */
function importBoundary(params: Record<string, unknown>): { job_id: string } {
  importSeq += 1
  const jobId = `IMP-${String(importSeq).padStart(3, '0')}`
  importJobs.set(jobId, { step: 0, total: 4, sk: String(params.sk ?? '') })
  return { job_id: jobId }
}

/** Polling status job impor; tiap panggilan memajukan satu langkah. */
function importStatus(params: Record<string, unknown>): Record<string, unknown> {
  const jobId = String(params.job_id ?? '')
  const job = importJobs.get(jobId)
  if (!job) throw new Error(`mock: job impor ${jobId} tidak ditemukan`)
  job.step = Math.min(job.step + 1, job.total)
  const done = job.step >= job.total
  return {
    job_id: jobId,
    status: done ? 'selesai' : 'proses',
    progress: job.step,
    total: job.total,
    pesan: done ? 'Impor boundary selesai.' : 'Memproses boundary...',
    ringkasan: done ? { fitur: 128, luas_ha: 512.4 } : undefined,
  }
}

/** Polling status job ekspor; tiap panggilan memajukan satu langkah. */
function exportStatus(params: Record<string, unknown>): Record<string, unknown> {
  const jobId = String(params.job_id ?? '')
  const row = rowsFor('Export Job').find((item) => String(item.name) === jobId)
  if (!row) throw new Error(`mock: Export Job ${jobId} tidak ditemukan`)

  const total = Number(row.total ?? 4)
  const progress = Math.min(Number(row.progress ?? 0) + 1, total)
  const done = progress >= total
  row.progress = progress
  row.status = done ? 'Selesai' : 'Diproses'
  if (done) {
    row.pesan = 'Ekspor selesai.'
    row.file_url = `data:text/plain;charset=utf-8,${encodeURIComponent(
      `Contoh ekspor ${row.tipe} untuk ${row.sk_rehab_das} (${row.periode}).`,
    )}`
  }
  return {
    job_id: jobId,
    status: row.status,
    progress,
    total,
    pesan: row.pesan ?? null,
    url: row.file_url ?? null,
  }
}

function getPublicView(params: Record<string, unknown>): Record<string, unknown> {
  const token = String(params.token ?? '')
  const share = rowsFor('Share WebGIS').find((row) => row.token === token)
  if (!share) throw new Error(`mock: token share tidak ditemukan: ${token}`)
  return {
    judul: share.judul,
    layer_aktif: share.layer_aktif,
    bbox: share.bbox,
    aktif: share.aktif,
    kedaluwarsa: share.kedaluwarsa,
  }
}

function getPublicFeatures(params: Record<string, unknown>): unknown {
  const token = String(params.token ?? '')
  const share = rowsFor('Share WebGIS').find((row) => row.token === token)
  if (!share) throw new Error(`mock: token share tidak ditemukan: ${token}`)
  if (!share.aktif) throw new Error('mock: tautan sudah tidak aktif')

  let layers: unknown = share.layer_aktif
  if (typeof layers === 'string') {
    try {
      layers = JSON.parse(layers)
    } catch {
      layers = []
    }
  }
  const allowed = Array.isArray(layers) ? layers.map(String) : []
  const layer = String(params.layer ?? 'blok')
  if (allowed.length && !allowed.includes(layer)) {
    throw new Error(`mock: layer ${layer} tidak dibagikan pada tautan ini`)
  }
  return getFeatures({ ...params, layer })
}

/** Review validasi Tanaman: perbarui fitur peta dan baris daftar sekaligus. */
function reviewValidation(params: Record<string, unknown>): Record<string, unknown> {
  const doctype = String(params.doctype ?? '')
  const name = String(params.name ?? '')
  const keputusan = String(params.keputusan ?? '')
  if (doctype !== 'Tanaman') throw new Error('mock: review validasi hanya untuk Tanaman')
  if (keputusan !== 'setujui' && keputusan !== 'tolak') {
    throw new Error(`mock: keputusan validasi tidak dikenal: ${keputusan}`)
  }
  const status = keputusan === 'setujui' ? 'Disetujui' : 'Ditolak'
  const feature = store.tanamanFeatures.find(
    (item) => String(item.properties.name) === name || String(item.properties.kode) === name,
  )
  if (!feature) throw new Error(`mock: Tanaman ${name} tidak ditemukan`)
  feature.properties.status_validasi = status
  const row = rowsFor('Tanaman').find(
    (item) => String(item.name) === name || String(item.kode) === name,
  )
  if (row) row.status_validasi = status
  return { doctype, name, status_validasi: status }
}

const handlers: Record<string, Handler> = {
  'frappe.auth.get_logged_user': () => resolveMockUser(),
  'frappe.client.get': (params) => getDoc(params),
  'frappe.client.get_list': (params) => applyList(params),
  'frappe.client.insert': (params) => insertDoc(params),
  'frappe.client.set_value': (params) => setValue(params),
  'frappe.client.delete': (params) => deleteDoc(params),
  [`${API_MODULE_PREFIX}.gis.get_features`]: (params) => getFeatures(params),
  [`${API_MODULE_PREFIX}.gis.get_feature_detail`]: (params) => getFeatureDetail(params),
  [`${API_MODULE_PREFIX}.gis.review_validation`]: (params) => reviewValidation(params),
  [`${API_MODULE_PREFIX}.gis.get_surveyor_live`]: () => getSurveyorLive(),
  [`${API_MODULE_PREFIX}.gis.get_surveyor_route`]: (params) => getSurveyorRoute(params),
  [`${API_MODULE_PREFIX}.gis.get_surveyor_sessions`]: (params) => getSurveyorSessions(params),
  [`${API_MODULE_PREFIX}.dashboard.get_progress`]: (params) => getProgress(params),
  [`${API_MODULE_PREFIX}.dashboard.get_overview`]: () => getOverview(),
  [`${API_MODULE_PREFIX}.surveyor.decide_device`]: (params) => decideDevice(params),
  [`${API_MODULE_PREFIX}.gis.import_boundary`]: (params) => importBoundary(params),
  [`${API_MODULE_PREFIX}.gis.import_status`]: (params) => importStatus(params),
  [`${API_MODULE_PREFIX}.report.export_status`]: (params) => exportStatus(params),
  [`${API_MODULE_PREFIX}.share.get_public_view`]: (params) => getPublicView(params),
  [`${API_MODULE_PREFIX}.share.get_public_features`]: (params) => getPublicFeatures(params),
}

/**
 * Mock server: titik masuk tunggal untuk seluruh permintaan mode mock. Meniru
 * bentuk respons `frappe.client.*` dan method kustom sehingga halaman memakai
 * `createResource`/`createListResource` yang sama seperti mode nyata.
 */
export async function handleMock(options: MockRequest): Promise<unknown> {
  const params = options.params ?? {}

  const handler = handlers[options.url]
  // Gagal cepat untuk method tak dikenal, sebelum latensi buatan.
  if (!handler) throw new Error(`mock: method tidak dikenal: ${options.url}`)

  const delayMs = typeof params._delayMs === 'number' ? params._delayMs : defaultLatency()
  await sleep(delayMs, options.signal)
  if (options.signal?.aborted) throw abortError()

  return handler(params)
}

// Daftarkan ke transport sebagai side-effect saat modul diimpor.
registerMockFetcher(handleMock)
