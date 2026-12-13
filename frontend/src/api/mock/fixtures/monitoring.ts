import type { LngLat } from '@/utils/geo'
import { pathLengthMeters } from '@/utils/geo'
import { addDaysIso, isIsoDate } from '@/utils/date'
import type {
  SessionQuery,
  SurveyorDailyCoverage,
  SurveyorRoute,
  SurveyorSession,
  SurveyorSessionsResult,
} from '../../monitoring'
import { hashSeed, mulberry32 } from '../prng'
import { DAS_AREAS } from './das'
import { makeSurveyor } from './master'

const MAX_RANGE_DAYS = 31
const ROUTE_RADIUS = 0.08

const round1 = (value: number): number => Number(value.toFixed(1))
const round6 = (value: number): number => Number(value.toFixed(6))
const pad = (value: number): string => String(value).padStart(2, '0')
const clamp = (value: number, min: number, max: number): number =>
  Math.min(Math.max(value, min), max)

function surveyorRow(name: string): Record<string, unknown> {
  const row = makeSurveyor().find((item) => item.name === name)
  if (!row) throw new Error(`mock: Surveyor ${name} tidak ditemukan`)
  return row
}

function surveyorIndex(name: string): number {
  return makeSurveyor().findIndex((item) => item.name === name)
}

/** Titik acak deterministik untuk satu surveyor pada satu tanggal. */
function pointsForDate(name: string, tanggal: string): LngLat[] {
  const rnd = mulberry32(hashSeed(`rute:${name}:${tanggal}`))
  const das = DAS_AREAS[surveyorIndex(name) % DAS_AREAS.length]
  const count = 40 + Math.floor(rnd() * 50)
  let lng = das.lng + (rnd() - 0.5) * 0.02
  let lat = das.lat + (rnd() - 0.5) * 0.02
  const points: LngLat[] = []

  for (let index = 0; index < count; index++) {
    const bearing = rnd() * Math.PI * 2
    const step = 0.0008 + rnd() * 0.0022
    lng = clamp(lng + Math.cos(bearing) * step, das.lng - ROUTE_RADIUS, das.lng + ROUTE_RADIUS)
    lat = clamp(lat + Math.sin(bearing) * step, das.lat - ROUTE_RADIUS, das.lat + ROUTE_RADIUS)
    points.push([round6(lng), round6(lat)])
  }

  while (points.length < 2) points.push([round6(lng), round6(lat)])
  return points
}

/** Tambah menit ke timestamp `YYYY-MM-DD HH:mm:ss` (diperlakukan sebagai UTC). */
function addMinutes(start: string, minutes: number): string {
  const date = new Date(`${start.replace(' ', 'T')}Z`)
  const next = new Date(date.getTime() + minutes * 60_000)
  return `${next.getUTCFullYear()}-${pad(next.getUTCMonth() + 1)}-${pad(next.getUTCDate())} ${pad(next.getUTCHours())}:${pad(next.getUTCMinutes())}:${pad(next.getUTCSeconds())}`
}

/** Sesi kerja deterministik untuk satu surveyor pada satu tanggal. */
function sessionsForDate(name: string, tanggal: string): SurveyorSession[] {
  const row = surveyorRow(name)
  if (row.status === 'Libur') return []

  const points = pointsForDate(name, tanggal)
  const rnd = mulberry32(hashSeed(`sesi:${name}:${tanggal}`))
  const segments: LngLat[][] = []

  if (rnd() < 0.65 && points.length >= 2) {
    const split = clamp(
      Math.round(points.length * (0.45 + rnd() * 0.15)),
      1,
      points.length - 1,
    )
    segments.push(points.slice(0, split), points.slice(split))
  } else {
    segments.push(points)
  }

  return segments.map((segment, index) => {
    const start = index === 0 ? '07:30:00' : '13:00:00'
    const duration =
      index === 0 ? 150 + Math.round(rnd() * 120) : 90 + Math.round(rnd() * 90)
    const mulai = `${tanggal} ${start}`
    return {
      name: `SES-${name}-${tanggal}-${index + 1}`,
      surveyor: name,
      tanggal,
      mulai,
      selesai: addMinutes(mulai, duration),
      durasi_menit: duration,
      jarak_km: round1(pathLengthMeters(segment) / 1000),
      jumlah_titik: segment.length,
      status: 'Selesai',
    }
  })
}

function utcDay(iso: string): number {
  const [year, month, day] = iso.split('-').map(Number)
  return Date.UTC(year, month - 1, day)
}

export function makeSurveyorRoute(surveyor: string, tanggal: string): SurveyorRoute {
  const row = surveyorRow(surveyor)
  if (!isIsoDate(tanggal)) throw new Error(`mock: tanggal tidak valid: ${tanggal}`)

  const nama = String(row.nama ?? surveyor)
  const sessions = sessionsForDate(surveyor, tanggal)

  if (sessions.length === 0) {
    return {
      surveyor,
      nama,
      tanggal,
      geojson: { type: 'FeatureCollection', features: [] },
      ringkasan: {
        jarak_km: 0,
        durasi_menit: 0,
        jumlah_titik: 0,
        mulai: null,
        selesai: null,
      },
    }
  }

  const points = pointsForDate(surveyor, tanggal)
  return {
    surveyor,
    nama,
    tanggal,
    geojson: {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: { surveyor, tanggal },
          geometry: { type: 'LineString', coordinates: points },
        },
      ],
    },
    ringkasan: {
      jarak_km: round1(sessions.reduce((total, item) => total + item.jarak_km, 0)),
      durasi_menit: sessions.reduce((total, item) => total + item.durasi_menit, 0),
      jumlah_titik: sessions.reduce((total, item) => total + item.jumlah_titik, 0),
      mulai: sessions[0].mulai,
      selesai: sessions[sessions.length - 1].selesai,
    },
  }
}

export function makeSurveyorSessions(query: SessionQuery): SurveyorSessionsResult {
  const { surveyor, dari, sampai } = query
  surveyorRow(surveyor)
  if (!isIsoDate(dari)) throw new Error(`mock: tanggal tidak valid: ${dari}`)
  if (!isIsoDate(sampai)) throw new Error(`mock: tanggal tidak valid: ${sampai}`)

  const span = (utcDay(sampai) - utcDay(dari)) / 86_400_000
  if (span < 0) throw new Error(`mock: rentang tanggal terbalik: ${dari} > ${sampai}`)
  if (span + 1 > MAX_RANGE_DAYS) {
    throw new Error(`mock: rentang tanggal maksimum ${MAX_RANGE_DAYS} hari`)
  }

  const dates: string[] = []
  let cursor = dari
  while (cursor <= sampai) {
    dates.push(cursor)
    cursor = addDaysIso(cursor, 1)
  }

  const sesi = dates
    .flatMap((tanggal) => sessionsForDate(surveyor, tanggal))
    .sort((a, b) => b.mulai.localeCompare(a.mulai))

  const cakupan: SurveyorDailyCoverage[] = dates.map((tanggal) => {
    const items = sesi.filter((item) => item.tanggal === tanggal)
    return {
      tanggal,
      sesi: items.length,
      jarak_km: round1(items.reduce((total, item) => total + item.jarak_km, 0)),
      durasi_menit: items.reduce((total, item) => total + item.durasi_menit, 0),
      jumlah_titik: items.reduce((total, item) => total + item.jumlah_titik, 0),
    }
  })

  return { sesi, cakupan }
}
