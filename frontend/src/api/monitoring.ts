import type { MapFeatureCollection } from './gis'
import { io } from 'socket.io-client'
import { simulateLiveTick } from './mock/live'
import { methodResource } from './resource'
import { apiMethod, MOCK_ENABLED } from './transport'

/** Posisi terakhir seorang surveyor dari feed live. */
export interface SurveyorLive {
  /** `Surveyor.name`, mis. `SRV-001`. */
  surveyor: string
  /** Nama tampilan; fallback ke `surveyor` bila backend belum mengirim. */
  nama: string
  /** [longitude, latitude] posisi terakhir; `null` bila belum pernah ada ping. */
  posisi: [number, number] | null
  /** km/jam. */
  kecepatan: number
  status_online: boolean
  /** Timestamp server (`YYYY-MM-DD HH:mm:ss` atau ISO 8601). */
  waktu: string
}

/** Ringkasan satu rute harian. */
export interface SurveyorRouteSummary {
  jarak_km: number
  durasi_menit: number
  jumlah_titik: number
  mulai: string | null
  selesai: string | null
}

/** Rute perjalanan surveyor pada satu tanggal. */
export interface SurveyorRoute {
  surveyor: string
  nama: string
  tanggal: string
  /** Satu fitur LineString; koleksi kosong bila tidak ada perjalanan. */
  geojson: MapFeatureCollection
  ringkasan: SurveyorRouteSummary
}

export type SessionStatus = 'Selesai' | 'Berjalan'

/** Satu sesi kerja surveyor (read-only di web). */
export interface SurveyorSession {
  name: string
  surveyor: string
  tanggal: string
  /** `YYYY-MM-DD HH:mm:ss`. */
  mulai: string
  selesai: string | null
  durasi_menit: number
  jarak_km: number
  jumlah_titik: number
  status: SessionStatus
}

/** Aktivitas surveyor pada satu tanggal (bukan luas area). */
export interface SurveyorDailyCoverage {
  tanggal: string
  sesi: number
  jarak_km: number
  durasi_menit: number
  jumlah_titik: number
}

export interface SurveyorSessionsResult {
  /** Urut `mulai` menurun. */
  sesi: SurveyorSession[]
  /** Satu entri per tanggal dalam rentang, urut menaik; hari kosong = 0. */
  cakupan: SurveyorDailyCoverage[]
}

export interface SessionQuery {
  surveyor: string
  /** `YYYY-MM-DD`, inklusif. */
  dari: string
  /** `YYYY-MM-DD`, inklusif. */
  sampai: string
}

/** Posisi terakhir semua surveyor. */
export function getSurveyorLive(): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('gis', 'get_surveyor_live'))
}

/** Rute surveyor pada tanggal `YYYY-MM-DD`. */
export function getSurveyorRoute(
  surveyor: string,
  tanggal: string,
): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('gis', 'get_surveyor_route'), () => ({ surveyor, tanggal }))
}

/** Sesi + cakupan harian surveyor dalam rentang tanggal. */
export function getSurveyorSessions(
  query: SessionQuery,
): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('gis', 'get_surveyor_sessions'), () => ({ ...query }))
}

export const SURVEYOR_LIVE_EVENT = 'geotag_das_surveyor_live'

export type LiveStatus = 'connected' | 'polling' | 'error'

/** Permukaan socket.io yang dipakai feed; memudahkan test tanpa jaringan. */
export interface SocketLike {
  on(event: string, handler: (...args: unknown[]) => void): void
  off?(event: string, handler?: (...args: unknown[]) => void): void
  disconnect(): void
}

export interface SurveyorLiveHandlers {
  onSnapshot(items: SurveyorLive[]): void
  onStatus(status: LiveStatus): void
}

export interface SurveyorLiveOptions {
  /** Default: `MOCK_ENABLED ? 'mock' : 'live'`. */
  mode?: 'mock' | 'live'
  /** Default: `getSurveyorLive().submit()`. */
  fetcher?: () => Promise<SurveyorLive[]>
  /** Default: `io(socketUrl(), { withCredentials: true })`. */
  socketFactory?: () => SocketLike
  /** Default 20.000 ms. */
  pollIntervalMs?: number
  /** Default 5.000 ms. */
  mockIntervalMs?: number
}

export interface LiveSubscription {
  stop(): void
}

/** URL socket: env `VITE_SOCKET_URL`, selain itu origin halaman. */
export function socketUrl(): string {
  return import.meta.env.VITE_SOCKET_URL || window.location.origin
}

/** Payload minimal yang wajib ada pada event live. */
function isLivePayload(value: unknown): value is SurveyorLive {
  if (typeof value !== 'object' || value === null) return false
  const item = value as Record<string, unknown>
  const posisi = item.posisi
  const posisiValid =
    posisi === null ||
    (Array.isArray(posisi) &&
      posisi.length === 2 &&
      posisi.every((part) => typeof part === 'number'))
  return (
    typeof item.surveyor === 'string' &&
    typeof item.status_online === 'boolean' &&
    posisiValid
  )
}

/**
 * Berlangganan posisi surveyor: socket + polling fallback di mode nyata,
 * simulasi deterministik di mode mock. `stop()` idempotent dan menghentikan
 * semua timer/listener/socket.
 */
export function subscribeSurveyorLive(
  handlers: SurveyorLiveHandlers,
  options: SurveyorLiveOptions = {},
): LiveSubscription {
  const mode = options.mode ?? (MOCK_ENABLED ? 'mock' : 'live')
  const fetcher =
    options.fetcher ??
    (async () => (await getSurveyorLive().submit()) as SurveyorLive[])
  const pollIntervalMs = options.pollIntervalMs ?? 20_000
  const mockIntervalMs = options.mockIntervalMs ?? 5_000
  const socketFactory =
    options.socketFactory ??
    (() => io(socketUrl(), { withCredentials: true }) as unknown as SocketLike)

  let stopped = false
  let latest: SurveyorLive[] = []
  let timer: ReturnType<typeof setInterval> | undefined
  let socket: SocketLike | null = null
  let socketConnected = false
  let lastStatus: LiveStatus | null = null
  let polling = false
  let tick = 0
  const registered: Array<[string, (...args: unknown[]) => void]> = []

  function setStatus(next: LiveStatus): void {
    if (stopped || lastStatus === next) return
    lastStatus = next
    handlers.onStatus(next)
  }

  function emit(items: SurveyorLive[]): void {
    if (stopped) return
    handlers.onSnapshot(items)
  }

  function merge(payload: unknown): void {
    const items = Array.isArray(payload) ? payload : [payload]
    let changed = false

    for (const raw of items) {
      if (!isLivePayload(raw)) continue
      const next = latest.slice()
      const index = next.findIndex((item) => item.surveyor === raw.surveyor)
      const merged: SurveyorLive = {
        surveyor: raw.surveyor,
        nama: raw.nama ?? raw.surveyor,
        posisi: raw.posisi,
        kecepatan: raw.kecepatan ?? 0,
        status_online: raw.status_online,
        waktu: raw.waktu ?? '',
      }
      if (index >= 0) next[index] = merged
      else next.push(merged)
      latest = next
      changed = true
    }

    if (changed) emit(latest.slice())
  }

  async function poll(): Promise<void> {
    if (stopped || polling) return
    polling = true
    try {
      const items = await fetcher()
      if (stopped) return
      latest = Array.isArray(items) ? items : []
      emit(latest.slice())
      if (!socketConnected) setStatus('polling')
    } catch {
      if (!stopped && !socketConnected) setStatus('error')
    } finally {
      polling = false
    }
  }

  async function mockTick(): Promise<void> {
    if (stopped) return
    try {
      const items = await fetcher()
      if (stopped) return
      tick += 1
      latest = simulateLiveTick(items, tick, new Date().toISOString())
      emit(latest.slice())
      setStatus('connected')
    } catch {
      if (!stopped) setStatus('error')
    }
  }

  function register(event: string, handler: (...args: unknown[]) => void): void {
    socket?.on(event, handler)
    registered.push([event, handler])
  }

  function stop(): void {
    if (stopped) return
    stopped = true
    if (timer) {
      clearInterval(timer)
      timer = undefined
    }
    if (socket) {
      for (const [event, handler] of registered) socket.off?.(event, handler)
      socket.disconnect()
      socket = null
    }
  }

  if (mode === 'mock') {
    setStatus('connected')
    void mockTick()
    timer = setInterval(() => {
      void mockTick()
    }, mockIntervalMs)
    return { stop }
  }

  setStatus('polling')
  socket = socketFactory()
  register('connect', () => {
    socketConnected = true
    setStatus('connected')
    void poll()
  })
  register('disconnect', () => {
    socketConnected = false
    setStatus('polling')
  })
  register('connect_error', () => {
    socketConnected = false
    setStatus('polling')
  })
  register(SURVEYOR_LIVE_EVENT, (payload) => merge(payload))

  void poll()
  timer = setInterval(() => {
    void poll()
  }, pollIntervalMs)

  return { stop }
}
