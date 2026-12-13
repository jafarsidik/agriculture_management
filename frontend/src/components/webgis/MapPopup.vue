<script setup lang="ts">
import { computed } from 'vue'
import type { FeatureDetail, MapPhoto } from '@/api/gis'
import { formatArea, formatNumber } from '@/utils/format'
import type { MapSelection } from './types'

const props = withDefaults(
  defineProps<{
    target: MapSelection | null
    detail: FeatureDetail | null
    loading: boolean
    error: string | null
    anchor: { x: number; y: number } | null
    canWrite?: boolean
    canReview?: boolean
  }>(),
  {
    canWrite: false,
    canReview: false,
  },
)

const emit = defineEmits<{
  close: []
  retry: []
  review: [decision: 'setujui' | 'tolak']
  'move-waypoint': []
}>()

interface PopupRow {
  label: string
  value: string
}

const MAX_ROWS = 5

const FIELDS: Array<[field: string, label: string, format: 'text' | 'area' | 'number']> = [
  ['farm_name', 'Farm', 'text'],
  ['area', 'Luas', 'area'],
  ['total_area', 'Luas total', 'area'],
  ['plant_count', 'Jumlah tanaman', 'number'],
  ['jumlah_tanaman', 'Jumlah tanaman', 'number'],
  ['kondisi', 'Kondisi', 'text'],
  ['status_validasi', 'Validasi', 'text'],
  ['crop', 'Crop', 'text'],
  ['farm_plot', 'Farm Plot', 'text'],
  ['tipe', 'Tipe', 'text'],
  ['catatan', 'Catatan', 'text'],
]

function formatValue(value: unknown, format: 'text' | 'area' | 'number'): string | null {
  if (value === null || value === undefined || value === '') return null
  if (format === 'area') return typeof value === 'number' ? formatArea(value) : null
  if (format === 'number') return typeof value === 'number' ? formatNumber(value) : null
  return typeof value === 'object' ? null : String(value)
}

const rows = computed<PopupRow[]>(() => {
  if (!props.detail) return []
  const out: PopupRow[] = []
  for (const [field, label, format] of FIELDS) {
    const value = formatValue(props.detail[field], format)
    if (value !== null) out.push({ label, value })
    if (out.length === MAX_ROWS) break
  }
  return out
})

const photos = computed<MapPhoto[]>(() => {
  const foto = props.detail?.foto
  return Array.isArray(foto) ? (foto as MapPhoto[]) : []
})

const isTanaman = computed(() => props.target?.doctype === 'Plant Geotag')
const isWaypoint = computed(() => props.target?.doctype === 'Waypoint')
const showReview = computed(() => props.canReview && isTanaman.value && !!props.detail)
const showMove = computed(() => props.canWrite && isWaypoint.value && !!props.detail)
</script>

<template>
  <div
    v-if="target && anchor"
    role="dialog"
    :aria-label="`Detail ${target.name}`"
    class="absolute z-20 w-[280px] max-w-[calc(100%-1rem)] -translate-x-1/2 rounded-lg border border-gray-200 bg-white p-3 shadow-lg"
    :style="{ left: `${anchor.x}px`, top: `${anchor.y}px`, transform: 'translate(-50%, calc(-100% - 12px))' }"
  >
    <div class="flex items-start justify-between gap-2">
      <div class="min-w-0">
        <p class="truncate text-sm font-semibold text-gray-900">{{ target.name }}</p>
        <p class="text-xs text-gray-500">{{ target.doctype }}</p>
      </div>
      <button
        type="button"
        aria-label="Tutup detail"
        class="-mr-1 -mt-1 rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700"
        @click="emit('close')"
      >
        ×
      </button>
    </div>

    <div class="mt-2 max-h-60 space-y-2 overflow-y-auto">
      <p v-if="loading" class="text-sm text-gray-500">Memuat detail...</p>

      <div v-else-if="error" class="space-y-2">
        <p class="text-sm text-red-600">{{ error }}</p>
        <button
          type="button"
          class="rounded border border-gray-300 px-2 py-1 text-xs text-gray-700 hover:bg-gray-50"
          @click="emit('retry')"
        >
          Coba lagi
        </button>
      </div>

      <template v-else-if="detail">
        <dl v-if="rows.length" class="space-y-1">
          <div v-for="row in rows" :key="row.label" class="flex justify-between gap-3 text-xs">
            <dt class="shrink-0 text-gray-500">{{ row.label }}</dt>
            <dd class="text-right text-gray-900">{{ row.value }}</dd>
          </div>
        </dl>
        <p v-if="photos.length" class="text-xs text-gray-500">{{ photos.length }} foto</p>

        <div v-if="showReview || showMove" class="flex flex-wrap gap-2 border-t border-gray-100 pt-2">
          <button
            v-if="showReview"
            type="button"
            class="rounded bg-green-600 px-2 py-1 text-xs font-medium text-white hover:bg-green-700"
            @click="emit('review', 'setujui')"
          >
            Setujui
          </button>
          <button
            v-if="showReview"
            type="button"
            class="rounded bg-red-600 px-2 py-1 text-xs font-medium text-white hover:bg-red-700"
            @click="emit('review', 'tolak')"
          >
            Tolak
          </button>
          <button
            v-if="showMove"
            type="button"
            class="rounded bg-violet-600 px-2 py-1 text-xs font-medium text-white hover:bg-violet-700"
            @click="emit('move-waypoint')"
          >
            Pindahkan
          </button>
        </div>
      </template>
    </div>
  </div>
</template>