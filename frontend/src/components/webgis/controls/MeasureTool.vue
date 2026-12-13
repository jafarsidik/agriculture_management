<script setup lang="ts">
import { computed } from 'vue'
import { formatArea, formatKm, formatNumber } from '@/utils/format'
import type { MeasureResult } from '../types'

const props = defineProps<{ active: boolean; result?: MeasureResult | null }>()
const emit = defineEmits<{ toggle: []; clear: [] }>()

const readout = computed(() => {
  const result = props.result
  if (!result) return ''
  if (result.type === 'area') {
    const area = `Luas: ${formatArea(result.area_ha ?? 0)}`
    const perimeter =
      result.perimeter_m === undefined
        ? ''
        : ` · Keliling: ${formatNumber(result.perimeter_m)} m`
    return `${area}${perimeter}`
  }
  const meters = result.distance_m ?? 0
  return `Jarak: ${formatNumber(meters)} m (${formatKm(meters / 1000)} km)`
})
</script>

<template>
  <div class="flex items-center gap-2">
    <button
      type="button"
      class="rounded-md border px-2.5 py-1 text-xs font-medium"
      :class="props.active ? 'border-gray-900 bg-gray-900 text-white' : 'border-gray-300 text-gray-700 hover:bg-gray-50'"
      :aria-pressed="props.active"
      aria-label="Ukur jarak atau luas"
      @click="emit('toggle')"
    >
      {{ props.active ? 'Selesai ukur' : 'Ukur' }}
    </button>
    <button
      v-if="props.active"
      type="button"
      class="rounded-md border border-gray-300 px-2.5 py-1 text-xs text-gray-700 hover:bg-gray-50"
      aria-label="Bersihkan pengukuran"
      @click="emit('clear')"
    >
      Bersihkan
    </button>
    <span v-if="readout" class="text-xs tabular-nums text-gray-700">{{ readout }}</span>
  </div>
</template>