<script setup lang="ts">
import { Select } from 'frappe-ui'
import type { SpatialHit, SpatialMode } from '../types'

withDefaults(
  defineProps<{
    /** Mode kueri yang sedang aktif; `null` = tidak aktif. */
    active: SpatialMode | null
    radius: number
    results: SpatialHit[]
    queryPoint: [number, number] | null
    hint?: string | null
  }>(),
  { hint: null },
)

const emit = defineEmits<{
  'set-mode': [mode: SpatialMode | null]
  'update:radius': [radius: number]
  select: [hit: SpatialHit]
  clear: []
}>()

const radiusOptions = [100, 250, 500, 1000, 2000].map((value) => ({
  value,
  label: value >= 1000 ? `${value / 1000} km` : `${value} m`,
}))

function onRadius(value: unknown) {
  const meters = Number(value)
  if (Number.isFinite(meters)) emit('update:radius', meters)
}
</script>

<template>
  <div class="flex flex-col gap-2 text-xs">
    <div class="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        class="rounded-md border px-2.5 py-1 font-medium"
        :class="
          active === 'identify'
            ? 'border-blue-500 bg-blue-50 text-blue-700'
            : 'border-gray-300 text-gray-700 hover:bg-gray-50'
        "
        :aria-pressed="active === 'identify'"
        @click="emit('set-mode', active === 'identify' ? null : 'identify')"
      >
        Identifikasi titik
      </button>
      <button
        type="button"
        class="rounded-md border px-2.5 py-1 font-medium"
        :class="
          active === 'nearby'
            ? 'border-blue-500 bg-blue-50 text-blue-700'
            : 'border-gray-300 text-gray-700 hover:bg-gray-50'
        "
        :aria-pressed="active === 'nearby'"
        @click="emit('set-mode', active === 'nearby' ? null : 'nearby')"
      >
        Sekitar titik
      </button>
      <button
        v-if="active"
        type="button"
        class="rounded-md border border-gray-300 px-2.5 py-1 font-medium text-gray-700 hover:bg-gray-50"
        aria-label="Tutup kueri spasial"
        @click="emit('clear')"
      >
        Selesai
      </button>
    </div>

    <div v-if="active === 'nearby'" class="flex items-center gap-2">
      <span class="text-gray-500">Radius</span>
      <Select
        :model-value="radius"
        :options="radiusOptions"
        aria-label="Radius kueri (meter)"
        @update:model-value="onRadius"
      />
    </div>

    <p v-if="active" class="text-[11px] text-gray-500">
      <template v-if="hint">{{ hint }}</template>
      <template v-else-if="queryPoint">
        Titik acuan: {{ queryPoint[0].toFixed(5) }}, {{ queryPoint[1].toFixed(5) }}
      </template>
      <template v-else>Klik pada peta untuk memilih titik acuan.</template>
    </p>

    <ul v-if="active && results.length" class="max-h-48 space-y-1 overflow-y-auto">
      <li v-for="hit in results" :key="`${hit.layer}:${hit.name}`">
        <button
          type="button"
          class="flex w-full items-center justify-between gap-2 rounded px-1.5 py-1 text-left text-gray-700 hover:bg-gray-50"
          @click="emit('select', hit)"
        >
          <span class="truncate">
            <span class="font-medium">{{ hit.name }}</span>
            <span class="text-gray-500"> · {{ hit.doctype }}</span>
          </span>
          <span v-if="hit.distanceMeters != null" class="shrink-0 tabular-nums text-gray-500">
            {{ Math.round(hit.distanceMeters) }} m
          </span>
        </button>
      </li>
    </ul>

    <p v-else-if="active && queryPoint" class="text-[11px] text-gray-500">
      Tidak ada fitur termuat pada titik ini.
    </p>
  </div>
</template>
