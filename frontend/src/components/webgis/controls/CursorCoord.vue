<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ lngLat: [number, number] | null }>()

const copied = ref(false)
let resetTimer: ReturnType<typeof setTimeout> | undefined

/** Salin koordinat (6 desimal) ke papan klip; diam-diam gagal bila tak didukung. */
async function copy(): Promise<void> {
  if (!props.lngLat) return
  const text = `${props.lngLat[0].toFixed(6)}, ${props.lngLat[1].toFixed(6)}`
  try {
    await navigator.clipboard?.writeText(text)
    copied.value = true
    if (resetTimer) clearTimeout(resetTimer)
    resetTimer = setTimeout(() => {
      copied.value = false
    }, 1500)
  } catch {
    copied.value = false
  }
}
</script>

<template>
  <span class="inline-flex items-center gap-1.5">
    <span aria-label="Koordinat kursor" class="tabular-nums text-xs text-gray-600">
      {{ props.lngLat ? `${props.lngLat[0].toFixed(4)}, ${props.lngLat[1].toFixed(4)}` : '—' }}
    </span>
    <button
      v-if="props.lngLat"
      type="button"
      class="rounded border border-gray-300 px-1.5 py-0.5 text-[11px] font-medium text-gray-600 hover:bg-gray-50"
      :aria-label="'Salin koordinat'"
      @click="copy"
    >
      {{ copied ? 'Tersalin' : 'Salin' }}
    </button>
  </span>
</template>
