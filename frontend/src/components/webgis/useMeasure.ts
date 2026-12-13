import { computed, ref, type ComputedRef, type Ref } from 'vue'
import { pathLengthMeters, polygonAreaHa, type LngLat } from '@/utils/geo'
import type { MeasureResult } from './types'

export interface UseMeasure {
  active: Ref<boolean>
  points: Ref<LngLat[]>
  result: ComputedRef<MeasureResult | null>
  toggle(): void
  addPoint(point: LngLat): void
  clear(): void
}

/**
 * Alat ukur jarak/luas: 2 titik → jarak, 3+ titik → luas poligon (ditutup).
 * Perhitungan memakai util geospasial lokal (tanpa turf).
 */
export function useMeasure(): UseMeasure {
  const active = ref(false)
  const points = ref<LngLat[]>([])

  const result = computed<MeasureResult | null>(() => {
    if (points.value.length < 2) return null
    if (points.value.length === 2) {
      return { type: 'distance', distance_m: pathLengthMeters(points.value) }
    }
    const ring = [...points.value, points.value[0]]
    return {
      type: 'area',
      area_ha: polygonAreaHa(ring),
      perimeter_m: pathLengthMeters(ring),
    }
  })

  function clear(): void {
    points.value = []
    active.value = false
  }

  function toggle(): void {
    if (active.value) clear()
    else active.value = true
  }

  function addPoint(point: LngLat): void {
    points.value = [...points.value, point]
  }

  return { active, points, result, toggle, addPoint, clear }
}