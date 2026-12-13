<script setup lang="ts">
withDefaults(defineProps<{ label?: string }>(), { label: 'Memuat…' })
</script>

<template>
  <p role="status" class="flex items-center gap-2 px-1 py-6 text-sm text-gray-500">
    <span
      class="inline-block size-4 animate-spin rounded-full border-2 border-gray-300 border-t-gray-600"
      aria-hidden="true"
    />
    {{ label }}
  </p>
</template>
