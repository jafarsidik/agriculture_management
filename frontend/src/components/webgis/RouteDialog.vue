<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { Button, Dialog, Select } from 'frappe-ui'
import type { MapFeatureCollection } from '@/api/gis'
import { getSurveyorRoute, type SurveyorRoute } from '@/api/monitoring'
import { listResource } from '@/api/resource'
import { SURVEYOR_LIST } from '@/api/surveyor'
import { friendlyError } from '@/utils/errors'
import { lineCoordinates, type LngLat } from '@/utils/route'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  pick: [payload: { route: MapFeatureCollection | null; point: LngLat | null }]
}>()

function todayIso(): string {
  return new Date().toISOString().slice(0, 10)
}

const surveyors = listResource(SURVEYOR_LIST)
const surveyorOptions = ref<{ value: string; label: string }[]>([])
const surveyor = ref('')
const tanggal = ref(todayIso())
const route = ref<SurveyorRoute | null>(null)
const coords = ref<LngLat[]>([])
const index = ref(0)
const playing = ref(false)
const loading = ref(false)
const error = ref<string | null>(null)
let timer: ReturnType<typeof setInterval> | null = null

const canPlay = computed(() => coords.value.length >= 2)

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    error.value = null
    route.value = null
    coords.value = []
    index.value = 0
    playing.value = false
    tanggal.value = todayIso()
    void loadSurveyors()
  },
  { immediate: true },
)

async function loadSurveyors(): Promise<void> {
  try {
    const rows = (await surveyors.reload()) as Array<Record<string, unknown>> | null
    surveyorOptions.value = (rows ?? []).map((row) => ({
      value: String(row.name ?? ''),
      label: String(row.nama ?? row.name ?? ''),
    }))
  } catch {
    surveyorOptions.value = []
  }
}

function emitPick(): void {
  emit('pick', { route: route.value?.geojson ?? null, point: coords.value[index.value] ?? null })
}

async function loadRoute(): Promise<void> {
  error.value = null
  if (!surveyor.value) {
    error.value = 'Pilih surveyor dulu.'
    return
  }
  stop()
  loading.value = true
  try {
    const result = (await getSurveyorRoute(surveyor.value, tanggal.value).submit()) as SurveyorRoute
    route.value = result
    coords.value = lineCoordinates(result?.geojson)
    index.value = 0
    emitPick()
    if (coords.value.length === 0) error.value = 'Tidak ada titik rute pada tanggal ini.'
  } catch (err) {
    error.value = friendlyError(err, 'Gagal memuat rute')
  } finally {
    loading.value = false
  }
}

function stop(): void {
  playing.value = false
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
}

function play(): void {
  if (!canPlay.value) return
  stop()
  playing.value = true
  timer = setInterval(() => {
    index.value = (index.value + 1) % coords.value.length
    emitPick()
  }, 250)
}

function togglePlay(): void {
  if (playing.value) stop()
  else play()
}

function onSeek(event: Event): void {
  index.value = Number((event.target as HTMLInputElement).value)
  emitPick()
}

function close(): void {
  stop()
  emit('pick', { route: null, point: null })
  emit('update:modelValue', false)
}

onBeforeUnmount(() => {
  stop()
  emit('pick', { route: null, point: null })
})
</script>

<template>
  <Dialog
    :model-value="props.modelValue"
    title="Rute Surveyor"
    size="md"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-3">
      <label class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Surveyor</span>
        <Select
          :model-value="surveyor"
          :options="surveyorOptions"
          aria-label="Surveyor rute"
          @update:model-value="surveyor = String($event)"
        />
      </label>

      <label class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Tanggal</span>
        <input
          v-model="tanggal"
          type="date"
          class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          aria-label="Tanggal rute"
        />
      </label>

      <Button
        variant="subtle"
        label="Muat rute"
        :loading="loading"
        :disabled="loading"
        @click="loadRoute"
      />

      <div v-if="route" class="rounded border border-gray-200 p-2 text-xs text-gray-700">
        <p>
          {{ route.nama }} · {{ route.tanggal }} · {{ route.ringkasan?.jumlah_titik ?? coords.length }} titik
        </p>
        <p>
          Jarak {{ route.ringkasan?.jarak_km ?? 0 }} km · Durasi
          {{ route.ringkasan?.durasi_menit ?? 0 }} menit
        </p>
      </div>

      <div v-if="coords.length > 0" class="space-y-2">
        <input
          type="range"
          min="0"
          :max="Math.max(0, coords.length - 1)"
          :value="index"
          class="w-full"
          aria-label="Posisi playback"
          @input="onSeek"
        />
        <div class="flex items-center gap-2">
          <Button
            variant="solid"
            :label="playing ? 'Jeda' : 'Putar'"
            :disabled="!canPlay"
            @click="togglePlay"
          />
          <span class="text-xs tabular-nums text-gray-600">
            Titik {{ Math.min(index + 1, coords.length) }} / {{ coords.length }}
          </span>
        </div>
      </div>

      <p v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>
    </div>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button variant="subtle" label="Tutup" @click="close" />
      </div>
    </template>
  </Dialog>
</template>