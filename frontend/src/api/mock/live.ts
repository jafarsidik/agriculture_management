import type { SurveyorLive } from '../monitoring'

const RADIUS_DEG = 0.0009

const round6 = (value: number): number => Number(value.toFixed(6))
const round1 = (value: number): number => Number(value.toFixed(1))

/**
 * Satu langkah simulasi posisi surveyor untuk mode mock. Fungsi murni:
 * hasilnya deterministik untuk `(items, tick, nowIso)` yang sama dan tidak
 * memutasi input. Hanya surveyor online yang bergerak.
 */
export function simulateLiveTick(
  items: SurveyorLive[],
  tick: number,
  nowIso: string,
): SurveyorLive[] {
  return items.map((item, index) => {
    if (!item.status_online || item.posisi === null) return { ...item }

    const phase = (tick + index * 2) / 4
    const [lng, lat] = item.posisi
    return {
      ...item,
      posisi: [
        round6(lng + Math.cos(phase) * RADIUS_DEG),
        round6(lat + Math.sin(phase) * RADIUS_DEG),
      ],
      kecepatan: round1(3 + (Math.sin(phase) + 1) * 8),
      waktu: nowIso,
    }
  })
}
