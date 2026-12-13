import type { DashboardDoughnut, DashboardSCurve, DashboardSliceKey } from '@/api/dashboard'

interface DonutSlice {
  key: DashboardSliceKey
  label: string
  color: string
}

/** Urutan, label, dan warna irisan doughnut — satu sumber untuk kedua dashboard. */
export const DONUT_SLICES: ReadonlyArray<DonutSlice> = [
  { key: 'p0', label: 'Disetujui', color: '#16a34a' },
  { key: 'p1', label: 'Perlu Review', color: '#d97706' },
  { key: 'p2', label: 'Ditolak', color: '#dc2626' },
  { key: 'sisa_kewajiban', label: 'Sisa Kewajiban', color: '#64748b' },
  { key: 'serah_terima', label: 'Serah Terima', color: '#2563eb' },
]

/** Peta label → warna, dipakai sebagai prop `colors` DonutChart. */
export const DONUT_COLORS: Record<string, string> = Object.fromEntries(
  DONUT_SLICES.map((slice) => [slice.label, slice.color]),
)

export interface DonutRow {
  kategori: string
  jumlah: number
}

export interface SCurveRow {
  periode: string
  rencana: number
  realisasi: number
}

/** Angka yang tidak finite (NaN/Infinity) menjadi 0 agar chart tidak rusak. */
function finiteNumber(value: unknown): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : 0
}

/**
 * Baris doughnut dengan urutan tetap; irisan bernilai 0 dibuang supaya legenda
 * tidak penuh entri kosong.
 */
export function toDonutRows(doughnut: DashboardDoughnut): DonutRow[] {
  return DONUT_SLICES.map((slice) => ({
    kategori: slice.label,
    jumlah: finiteNumber(doughnut[slice.key]),
  })).filter((row) => row.jumlah > 0)
}

/** Baris kurva S; nilai yang hilang di salah satu seri diisi 0. */
export function toSCurveRows(sCurve: DashboardSCurve): SCurveRow[] {
  return sCurve.periode.map((periode, index) => ({
    periode,
    rencana: finiteNumber(sCurve.rencana[index]),
    realisasi: finiteNumber(sCurve.realisasi[index]),
  }))
}

const percentFormat = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 })

export function formatPercent(value: number): string {
  if (!Number.isFinite(value)) return '-'
  return `${percentFormat.format(value)}%`
}