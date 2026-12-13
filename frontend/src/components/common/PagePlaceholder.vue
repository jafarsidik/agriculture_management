<script setup lang="ts">
defineProps<{
  title: string
  note?: string
}>()
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold text-gray-900">{{ title }}</h1>
    <div
      class="flex flex-col items-center gap-3 rounded-lg border border-dashed border-gray-200 bg-white px-4 py-14 text-center"
    >
      <span
        class="flex size-12 items-center justify-center rounded-full bg-gray-100 text-gray-400"
        aria-hidden="true"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="size-6">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </span>
      <p class="text-sm font-medium text-gray-700">Segera hadir</p>
      <p class="max-w-md text-sm text-gray-500">{{ note ?? 'Fitur ini sedang disiapkan.' }}</p>
    </div>
  </section>
</template>
