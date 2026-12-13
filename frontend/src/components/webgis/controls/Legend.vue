<script setup lang="ts">
withDefaults(
  defineProps<{
    items: Array<{ label: string; color: string }>
    selectable?: boolean
    activeLabel?: string | null
  }>(),
  {
    selectable: false,
    activeLabel: null,
  },
)

const emit = defineEmits<{ select: [label: string] }>()
</script>

<template>
  <ul v-if="items.length" class="space-y-1">
    <li v-for="item in items" :key="item.label">
      <button
        v-if="selectable"
        type="button"
        class="flex w-full items-center gap-2 rounded px-1 py-0.5 text-left text-xs text-gray-700 hover:bg-gray-50"
        :class="activeLabel === item.label ? 'font-medium ring-1 ring-gray-900' : ''"
        :aria-pressed="activeLabel === item.label"
        @click="emit('select', item.label)"
      >
        <span
          class="inline-block size-3 shrink-0 rounded-sm"
          :style="{ backgroundColor: item.color }"
        />
        <span>{{ item.label }}</span>
      </button>
      <span v-else class="flex items-center gap-2 text-xs text-gray-700">
        <span
          class="inline-block size-3 shrink-0 rounded-sm"
          :style="{ backgroundColor: item.color }"
        />
        <span>{{ item.label }}</span>
      </span>
    </li>
  </ul>
</template>