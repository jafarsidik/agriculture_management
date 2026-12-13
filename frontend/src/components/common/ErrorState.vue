<script setup lang="ts">
withDefaults(defineProps<{ message?: string; retryLabel?: string }>(), {
  message: 'Gagal memuat data.',
  retryLabel: 'Coba lagi',
})
defineEmits<{ retry: [] }>()
</script>

<template>
  <div
    class="flex flex-col items-center gap-3 rounded-lg border border-red-100 bg-red-50 px-4 py-8 text-center"
  >
    <span
      class="flex size-9 items-center justify-center rounded-full bg-red-100 text-red-600"
      aria-hidden="true"
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="size-5">
        <path
          d="M12 8v5m0 3h.01M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </span>
    <p class="text-sm font-medium text-red-700">{{ message }}</p>
    <button
      type="button"
      class="rounded-md border border-red-200 bg-white px-3 py-1.5 text-sm font-medium text-red-700 hover:bg-red-100"
      @click="$emit('retry')"
    >
      {{ retryLabel }}
    </button>
  </div>
</template>
