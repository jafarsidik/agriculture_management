import { apiMethod } from './transport'
import { methodResource } from './resource'

/** Kunci irisan doughnut, dalam urutan tampilnya. */
export const DASHBOARD_SLICES = [
  'p0',
  'p1',
  'p2',
  'sisa_kewajiban',
  'serah_terima',
] as const

export type DashboardSliceKey = (typeof DASHBOARD_SLICES)[number]

export type DashboardDoughnut = Record<DashboardSliceKey, number>

export interface DashboardSCurve {
  periode: string[]
  rencana: number[]
  realisasi: number[]
}

export interface DashboardRingkasan {
  luas_kewajiban: number
  jumlah_blok: number
  jumlah_petak: number
  jumlah_tanaman: number
  jumlah_kegiatan: number
}

export interface DashboardProgress {
  doughnut: DashboardDoughnut
  s_curve: DashboardSCurve
  ringkasan: DashboardRingkasan
}

export interface DashboardOverviewRingkasan {
  jumlah_sk: number
  luas_kewajiban_ha: number
  jumlah_blok: number
  jumlah_petak: number
  jumlah_tanaman: number
  jumlah_kegiatan: number
  target_tanaman: number
  realisasi_tanaman: number
  persen_realisasi: number
}

export interface DashboardSkRow {
  name: string
  nomor_sk: string
  nama_das: string
  provinsi: string
  status: string
  luas_kewajiban_ha: number
  target_tanaman: number
  realisasi_tanaman: number
  persen_realisasi: number
}

export interface DashboardOverview {
  ringkasan: DashboardOverviewRingkasan
  doughnut: DashboardDoughnut
  s_curve: DashboardSCurve
  sk: DashboardSkRow[]
}

/** Progres satu SK (`dashboard.get_progress`). */
export async function getProgress(sk: string): Promise<DashboardProgress> {
  const data = await methodResource(apiMethod('dashboard', 'get_progress')).submit({
    sk_rehab_das: sk,
  })
  return data as DashboardProgress
}

/** Agregat lintas SK (`dashboard.get_overview`), read-only. */
export async function getOverview(): Promise<DashboardOverview> {
  const data = await methodResource(apiMethod('dashboard', 'get_overview')).submit()
  return data as DashboardOverview
}