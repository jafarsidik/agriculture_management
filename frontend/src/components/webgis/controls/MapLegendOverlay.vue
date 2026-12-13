<script setup lang="ts">
import { computed, ref } from 'vue'
import { layerDef } from '../layers'
import type { MapLayerState } from '../types'

/**
 * Legenda mengambang di kanan peta: hanya layer yang sedang tampil, memakai
 * legenda yang sama dengan panel layer (`layerDef(...).legend`) agar warna di
 * peta dan legenda tidak pernah berbeda.
 */
const props = defineProps<{ layers: MapLayerState[] }>()

const collapsed = ref(false)

const items = computed(() =>
  props.layers
    .filter((layer) => layer.visible)
    .map((layer) => ({
      id: layer.id,
      label: layer.label,
      legend: layerDef(layer.id).legend,
    }))
    .filter((item) => item.legend.length > 0),
)
</script>

<template>
  <div
    class="absolute right-3 top-24 z-10 w-44 overflow-hidden rounded-md border border-gray-200 bg-white/95 text-xs shadow"
  >
    <button
      type="button"
      class="flex w-full items-center justify-between px-2 py-1.5 font-semibold text-gray-700 hover:bg-gray-50"
      :aria-expanded="!collapsed"
      aria-label="Legenda peta"
      @click="collapsed = !collapsed"
    >
      <span>Legenda</span>
      <span aria-hidden="true">{{ collapsed ? '+' : '−' }}</span>
    </button>
    <div v-if="!collapsed" class="max-h-64 space-y-2 overflow-y-auto px-2 pb-2">
      <p v-if="!items.length" class="py-1 text-[11px] text-gray-500">
        Tidak ada layer bertampilan.
      </p>
      <div v-for="item in items" :key="item.id">
        <p class="text-[11px] font-medium text-gray-700">{{ item.label }}</p>
        <ul class="mt-0.5 space-y-0.5">
          <li
            v-for="row in item.legend"
            :key="row.label"
            class="flex items-center gap-1.5 text-[11px] text-gray-600"
          >
            <span
              class="inline-block size-3 shrink-0 rounded-sm border border-black/10"
              :style="{ backgroundColor: row.color }"
            />
            <span>{{ row.label }}</span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>