<script setup lang="ts">
withDefaults(defineProps<{ title?: string; note?: string }>(), {
  title: 'Belum ada data',
  note: 'Coba ubah filter atau kata kunci.',
})
</script>

<template>
  <div
    class="flex flex-col items-center gap-2 rounded-lg border border-dashed border-gray-200 bg-white px-4 py-10 text-center"
  >
    <span
      class="flex size-10 items-center justify-center rounded-full bg-gray-100 text-gray-400"
      aria-hidden="true"
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="size-5">
        <path d="M4 6h16M4 12h16M4 18h10" stroke-linecap="round" />
      </svg>
    </span>
    <p class="text-sm font-medium text-gray-700">{{ title }}</p>
    <p class="text-sm text-gray-500">{{ note }}</p>
  </div>
</template>
