<script setup lang="ts">
import { Checkbox, Slider } from 'frappe-ui'
import type { MapLayerId } from '@/api/gis'
import type { CollectionStats } from '@/utils/geojson'
import { layerDef } from './layers'
import { LAYER_GROUPS, isCatalogAvailable } from './layerCatalog'
import type { MapLayerState } from './types'
import Legend from './controls/Legend.vue'

const props = withDefaults(
  defineProps<{
    layers: MapLayerState[]
    /** Ringkasan fitur/luas per layer data (key = MapLayerId). */
    statsById?: Record<string, CollectionStats | null>
    /** Overlay posisi surveyor menyala? */
    surveyorLive?: boolean
    /** Ada permintaan layer yang sedang berjalan. */
    loading?: boolean
    /** Mode ringkas: sembunyikan deskripsi agar lebih banyak layer muat. */
    compact?: boolean
  }>(),
  { statsById: () => ({}), surveyorLive: false, loading: false, compact: false },
)

const emit = defineEmits<{
  'toggle-layer': [id: MapLayerId, value: boolean]
  'opacity-layer': [id: MapLayerId, value: number]
  'zoom-layer': [id: MapLayerId]
  'legend-select': [id: MapLayerId, label: string]
  'toggle-overlay': [overlay: 'surveyor', value: boolean]
}>()

function stateFor(id: MapLayerId): MapLayerState | undefined {
  return props.layers.find((layer) => layer.id === id)
}

function statsFor(id: MapLayerId): CollectionStats | null {
  return props.statsById[id] ?? null
}

function formatArea(ha: number): string {
  if (ha >= 100) return `${Math.round(ha).toLocaleString('id-ID')} ha`
  return `${ha.toLocaleString('id-ID', { maximumFractionDigits: 2 })} ha`
}

function onOpacity(id: MapLayerId, value: unknown): void {
  const raw = Array.isArray(value) ? value[0] : value
  const percent = Number(raw)
  if (Number.isFinite(percent)) emit('opacity-layer', id, percent)
}
</script>

<template>
  <div class="space-y-4">
    <section v-for="group in LAYER_GROUPS" :key="group.id">
      <h3
        class="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-gray-500"
      >
        {{ group.label }}
      </h3>
      <ul class="mt-2 space-y-3">
        <li v-for="entry in group.entries" :key="entry.id">
          <!-- Layer nyata yang bisa ditampilkan -->
          <template v-if="isCatalogAvailable(entry) && entry.layer && stateFor(entry.layer)">
            <div class="flex items-center justify-between gap-2">
              <Checkbox
                :model-value="stateFor(entry.layer)!.visible"
                :label="entry.label"
                @update:model-value="emit('toggle-layer', entry.layer!, Boolean($event))"
              />
              <span class="text-xs tabular-nums text-gray-500">
                {{ Math.round(stateFor(entry.layer)!.opacity * 100) }}%
              </span>
            </div>

            <p v-if="!compact" class="pl-6 text-[11px] leading-tight text-gray-500">{{ entry.description }}</p>

            <div v-if="stateFor(entry.layer)!.visible" class="mt-1 pl-6">
              <p class="text-[11px] text-gray-500">
                <template v-if="statsFor(entry.layer)">
                  {{ statsFor(entry.layer)!.count.toLocaleString('id-ID') }} fitur
                  <template v-if="statsFor(entry.layer)!.areaHa > 0">
                    · {{ formatArea(statsFor(entry.layer)!.areaHa) }}
                  </template>
                </template>
                <template v-else-if="loading">Memuat...</template>
                <template v-else>Belum ada data pada tampilan ini.</template>
              </p>
              <Slider
                class="mt-1"
                :model-value="[Math.round(stateFor(entry.layer)!.opacity * 100)]"
                :min="0"
                :max="100"
                :step="5"
                :aria-label="`Opasitas ${entry.label}`"
                @update:model-value="onOpacity(entry.layer!, $event)"
              />
              <div class="mt-1 flex items-center justify-between gap-2">
                <Legend
                  :items="layerDef(entry.layer).legend"
                  :selectable="layerDef(entry.layer).colorField !== null"
                  @select="emit('legend-select', entry.layer!, $event)"
                />
                <button
                  type="button"
                  class="shrink-0 rounded border border-gray-300 px-1.5 py-0.5 text-[11px] font-medium text-gray-600 hover:bg-gray-50"
                  :title="`Zoom ke ${entry.label}`"
                  @click="emit('zoom-layer', entry.layer!)"
                >
                  Zoom
                </button>
              </div>
            </div>
          </template>

          <!-- Overlay nyata (posisi surveyor live) -->
          <template v-else-if="isCatalogAvailable(entry) && entry.overlay">
            <Checkbox
              :model-value="surveyorLive"
              :label="entry.label"
              @update:model-value="emit('toggle-overlay', 'surveyor', Boolean($event))"
            />
            <p v-if="!compact" class="pl-6 text-[11px] leading-tight text-gray-500">{{ entry.description }}</p>
          </template>

          <!-- Layer belum tersedia: jangan tampilkan seolah aktif -->
          <template v-else>
            <div class="flex items-center justify-between gap-2" :title="entry.unavailable">
              <span class="text-sm text-gray-400">{{ entry.label }}</span>
              <span
                class="shrink-0 rounded-full border border-gray-200 bg-gray-50 px-2 py-0.5 text-[10px] font-medium text-gray-500"
                :title="entry.unavailable"
              >
                Belum tersedia
              </span>
            </div>
            <p class="pl-0 text-[11px] leading-tight text-gray-400">
              {{ entry.description }} — {{ entry.unavailable }}
            </p>
          </template>
        </li>
      </ul>
    </section>
  </div>
</template>
