<script setup lang="ts">
defineEmits<{ png: []; geojson: []; csv: []; print: [] }>()

const buttonClass =
  'rounded-md border border-gray-300 px-2.5 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50'
</script>

<template>
  <div class="flex items-center gap-1" role="group" aria-label="Ekspor peta">
    <button type="button" :class="buttonClass" aria-label="Unduh peta PNG" @click="$emit('png')">
      PNG
    </button>
    <button
      type="button"
      :class="buttonClass"
      aria-label="Unduh data GeoJSON"
      @click="$emit('geojson')"
    >
      GeoJSON
    </button>
    <button type="button" :class="buttonClass" aria-label="Unduh data CSV" @click="$emit('csv')">
      CSV
    </button>
    <button type="button" :class="buttonClass" aria-label="Cetak peta" @click="$emit('print')">
      Cetak
    </button>
  </div>
</template>