<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import WebGisMap from '@/components/webgis/WebGisMap.vue'
import { useMapData } from '@/components/webgis/useMapData'
import LoadingState from '@/components/common/LoadingState.vue'
import ErrorState from '@/components/common/ErrorState.vue'
import {
  DEFAULT_SHARE_BBOX,
  SHARE_LAYERS,
  getPublicFeatures,
  getPublicView,
  isShareActive,
  isShareExpired,
  type ShareView,
} from '@/api/share'
import type { MapLayerId } from '@/api/gis'
import type { MapMoveEvent } from '@/components/webgis/types'
import { friendlyError } from '@/utils/errors'
import { formatDate } from '@/utils/format'

/** Zoom awal: cukup rendah untuk klaster, peta akan memuat ulang saat digeser. */
const INITIAL_ZOOM = 9

const route = useRoute()
const token = computed(() => String(route.params.token ?? ''))

const view = ref<ShareView | null>(null)
const loading = ref(true)
const loadError = ref<string | null>(null)

const {
  layers,
  loading: mapLoading,
  error: mapError,
  load,
} = useMapData({
  // Guest tidak punya izin membaca DocType; endpoint publik memvalidasi token.
  loader: (query) => getPublicFeatures(token.value, query),
})

const active = computed(() => (view.value ? isShareActive(view.value) : false))
const expired = computed(() => (view.value ? isShareExpired(view.value) : false))
const activeLayers = computed(() =>
  view.value
    ? SHARE_LAYERS.filter((layer) => view.value!.layer_aktif.includes(layer.value))
    : [],
)

function applyLayers(ids: MapLayerId[]) {
  const wanted: MapLayerId[] = ids.length ? ids : ['farm_plot']
  for (const layer of layers.value) layer.visible = wanted.includes(layer.id)
}

async function loadShare() {
  loading.value = true
  loadError.value = null
  view.value = null

  try {
    const result = await getPublicView(token.value)
    view.value = result
    if (!isShareActive(result)) return
    applyLayers(result.layer_aktif)
    await load(result.bbox ?? DEFAULT_SHARE_BBOX, INITIAL_ZOOM)
  } catch (err) {
    const message = err instanceof Error ? err.message : ''
    const lower = message.toLowerCase()
    // Token share yang salah/terhapus bukan "data belum tersedia": beri pesan
    // yang sesuai konteks tautan.
    loadError.value =
      lower.includes('token') || lower.includes('tidak ditemukan') || lower.includes('not found')
        ? 'Tautan tidak ditemukan atau sudah tidak berlaku.'
        : friendlyError(err, 'Tautan tidak ditemukan atau sudah tidak berlaku.')
  } finally {
    loading.value = false
  }
}

function onMove(event: MapMoveEvent) {
  if (!active.value) return
  void load(event.bbox, event.zoom)
}

function onMapError(message: string) {
  mapError.value = message
}

onMounted(() => {
  void loadShare()
})

watch(token, () => {
  void loadShare()
})
</script>

<template>
  <section class="mx-auto max-w-6xl space-y-4 p-4 sm:p-6">
    <header class="flex flex-wrap items-end justify-between gap-2">
      <div class="min-w-0">
        <p class="text-xs font-semibold uppercase tracking-wide text-gray-500">Peta Publik</p>
        <h1 class="truncate text-xl font-semibold text-gray-900">
          {{ view?.judul ?? 'Geotag DAS' }}
        </h1>
      </div>
      <span
        v-if="view && active"
        class="rounded-full bg-green-100 px-2.5 py-1 text-xs font-medium text-green-700"
      >
        Hanya baca
      </span>
    </header>

    <LoadingState v-if="loading" label="Memuat tautan publik..." />

    <ErrorState
      v-else-if="loadError"
      :message="loadError"
      @retry="loadShare"
    />

    <div
      v-else-if="view && !active"
      class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-8 text-center"
      role="alert"
    >
      <p class="text-sm font-medium text-amber-800">Tautan ini sudah tidak aktif.</p>
      <p v-if="expired" class="mt-1 text-sm text-amber-700">
        Masa berlaku berakhir pada {{ view.kedaluwarsa ? formatDate(view.kedaluwarsa) : '—' }}.
      </p>
      <p v-else class="mt-1 text-sm text-amber-700">
        Tautan telah dicabut oleh pembuatnya.
      </p>
    </div>

    <template v-else-if="view">
      <div class="flex flex-wrap items-center gap-2 text-xs text-gray-600">
        <span v-for="layer in activeLayers" :key="layer.value" class="rounded-full bg-gray-100 px-2 py-0.5">
          {{ layer.label }}
        </span>
        <span v-if="view.kedaluwarsa" class="text-gray-500">
          Berlaku sampai {{ formatDate(view.kedaluwarsa) }}
        </span>
      </div>

      <div class="relative h-[70vh] min-h-80 overflow-hidden rounded-lg border border-gray-200">
        <WebGisMap
          class="h-full w-full"
          :layers="layers"
          :fit-bbox="view.bbox"
          @move="onMove"
          @error="onMapError"
        />

        <p
          v-if="mapLoading"
          role="status"
          class="absolute left-1/2 top-3 -translate-x-1/2 rounded-full bg-white/95 px-3 py-1 text-xs font-medium text-gray-600 shadow"
        >
          Memuat data peta...
        </p>
        <p
          v-if="mapError"
          class="absolute bottom-3 left-1/2 -translate-x-1/2 rounded-md bg-red-50 px-3 py-1.5 text-xs font-medium text-red-700 shadow"
        >
          {{ mapError }}
        </p>
      </div>

      <p class="text-xs text-gray-500">
        Peta ini bersifat hanya baca. Data ditampilkan sesuai tautan yang dibagikan.
      </p>
    </template>
  </section>
</template>