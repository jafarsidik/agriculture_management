<script setup lang="ts">
withDefaults(defineProps<{ fullscreen?: boolean; locating?: boolean }>(), {
  fullscreen: false,
  locating: false,
})

const emit = defineEmits<{ locate: []; 'toggle-fullscreen': [] }>()
</script>

<template>
  <div class="flex items-center gap-1.5">
    <button
      type="button"
      class="rounded-md border border-gray-300 px-2.5 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
      :disabled="locating"
      aria-label="Lokasi GPS saya"
      @click="emit('locate')"
    >
      {{ locating ? 'Mencari…' : 'Lokasi saya' }}
    </button>
    <button
      type="button"
      class="rounded-md border border-gray-300 px-2.5 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50"
      :aria-label="fullscreen ? 'Keluar layar penuh' : 'Layar penuh'"
      @click="emit('toggle-fullscreen')"
    >
      {{ fullscreen ? 'Keluar penuh' : 'Layar penuh' }}
    </button>
  </div>
</template>
