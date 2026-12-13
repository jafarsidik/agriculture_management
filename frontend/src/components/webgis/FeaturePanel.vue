<script setup lang="ts">
import { computed } from 'vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ErrorState from '@/components/common/ErrorState.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import type { FeatureDetail, MapPhoto } from '@/api/gis'
import { formatArea, formatDate, formatNumber } from '@/utils/format'
import type { MapSelection } from './types'

const props = withDefaults(
  defineProps<{
    detail: FeatureDetail | null
    loading: boolean
    error: string | null
    canWrite?: boolean
    canReview?: boolean
    /** Seleksi peta aktif; sumber doctype bila detail Tanaman tidak membawanya. */
    target?: MapSelection | null
  }>(),
  {
    canWrite: false,
    canReview: false,
    target: null,
  },
)

const emit = defineEmits<{
  review: [decision: 'setujui' | 'tolak']
  'move-waypoint': []
}>()

interface DetailRow {
  label: string
  value: string
}

type FieldFormat = 'text' | 'area' | 'number'

/** Field agregat yang sudah punya label & format Indonesia. */
const KNOWN_FIELDS: Array<[field: string, label: string, format: FieldFormat]> = [
  ['pemilik', 'Pemilik', 'text'],
  ['luas_ha', 'Luas', 'area'],
  ['luas_kewajiban_ha', 'Luas kewajiban', 'area'],
  ['jumlah_tanaman', 'Jumlah tanaman', 'number'],
  ['jumlah_blok', 'Jumlah blok', 'number'],
  ['jumlah_petak', 'Jumlah petak', 'number'],
  ['status_validasi', 'Validasi', 'text'],
  ['kondisi', 'Kondisi', 'text'],
  ['jenis_tanaman', 'Jenis tanaman', 'text'],
  ['petak', 'Petak', 'text'],
  ['blok', 'Blok', 'text'],
  ['sk_rehab_das', 'SK Rehab DAS', 'text'],
]

/** Field teknis yang tidak ditampilkan sebagai baris. */
const RESERVED_FIELDS = new Set(['name', 'doctype', 'foto', 'boundary', 'bbox', 'posisi'])

function formatField(value: unknown, format: FieldFormat): string | null {
  if (value === null || value === undefined || value === '') return null
  if (format === 'area') return typeof value === 'number' ? formatArea(value) : null
  if (format === 'number') return typeof value === 'number' ? formatNumber(value) : null
  return typeof value === 'object' ? null : String(value)
}

/** Baris ringkasan detail; field mentah ditampilkan bila agregat belum ada. */
const rows = computed<DetailRow[]>(() => {
  const detail = props.detail
  if (!detail) return []
  const out: DetailRow[] = []
  const seen = new Set(RESERVED_FIELDS)

  if (detail.doctype) out.push({ label: 'Tipe', value: String(detail.doctype) })

  for (const [field, label, format] of KNOWN_FIELDS) {
    seen.add(field)
    const value = formatField(detail[field], format)
    if (value !== null) out.push({ label, value })
  }

  // Detail tanpa agregat (mock lama/backend belum siap): tampilkan field
  // skalar mentah lain, jangan sampai panel kosong/error.
  for (const [field, value] of Object.entries(detail)) {
    if (seen.has(field)) continue
    const formatted = typeof value === 'number' ? formatNumber(value) : formatField(value, 'text')
    if (formatted !== null) out.push({ label: field, value: formatted })
  }
  return out
})

const photos = computed<MapPhoto[]>(() => {
  const foto = props.detail?.foto
  return Array.isArray(foto) ? (foto as MapPhoto[]) : []
})

/** Detail Tanaman tidak membawa `doctype`; seleksi peta menjadi sumber utamanya. */
const gatingDoctype = computed(() => props.target?.doctype ?? props.detail?.doctype)

const showReview = computed(
  () => props.canReview && gatingDoctype.value === 'Tanaman' && !!props.detail,
)
const showMove = computed(
  () => props.canWrite && gatingDoctype.value === 'Waypoint' && !!props.detail,
)
</script>

<template>
  <div>
    <LoadingState v-if="props.loading" label="Memuat detail..." />
    <ErrorState v-else-if="props.error" :message="props.error" />
    <EmptyState
      v-else-if="!props.detail"
      title="Belum ada fitur dipilih"
      note="Klik salah satu fitur di peta untuk melihat detailnya."
    />
    <div v-else class="space-y-3">
      <div>
        <p class="text-sm font-semibold text-gray-900">{{ props.detail.name }}</p>
        <p v-if="props.detail.doctype" class="text-xs text-gray-500">
          {{ props.detail.doctype }}
        </p>
      </div>

      <dl v-if="rows.length" class="space-y-1.5">
        <div v-for="row in rows" :key="row.label" class="flex justify-between gap-3 text-sm">
          <dt class="shrink-0 text-gray-500">{{ row.label }}</dt>
          <dd class="text-right text-gray-900">{{ row.value }}</dd>
        </div>
      </dl>

      <div v-if="showReview || showMove" class="flex flex-wrap gap-2 border-t border-gray-100 pt-3">
        <button
          v-if="showReview"
          type="button"
          class="rounded bg-green-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-green-700"
          @click="emit('review', 'setujui')"
        >
          Setujui
        </button>
        <button
          v-if="showReview"
          type="button"
          class="rounded bg-red-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-700"
          @click="emit('review', 'tolak')"
        >
          Tolak
        </button>
        <button
          v-if="showMove"
          type="button"
          class="rounded bg-violet-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-violet-700"
          @click="emit('move-waypoint')"
        >
          Pindahkan
        </button>
      </div>

      <div v-if="photos.length">
        <p class="text-xs font-medium text-gray-700">Foto</p>
        <div class="mt-1 grid grid-cols-3 gap-2">
          <figure
            v-for="(photo, index) in photos"
            :key="`${photo.url}-${index}`"
            class="rounded-md border border-dashed border-gray-300 bg-gray-50 p-2 text-center"
          >
            <div
              class="flex h-12 items-center justify-center rounded bg-gray-200 text-[10px] text-gray-500"
              aria-hidden="true"
            >
              foto
            </div>
            <figcaption class="mt-1 text-[10px] text-gray-500">
              contoh<span v-if="photo.tanggal"> · {{ formatDate(photo.tanggal) }}</span>
            </figcaption>
          </figure>
        </div>
      </div>
    </div>
  </div>
</template>