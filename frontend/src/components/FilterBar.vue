<script setup lang="ts">
import { Select, TextInput } from 'frappe-ui'
import type { FilterSelect } from '@/api/types'

interface Props {
  /** Nilai filter terpilih: `{ [field]: value }`. */
  modelValue: Record<string, string>
  selects?: FilterSelect[]
  searchPlaceholder?: string
  /** Nilai kotak cari. */
  search?: string
  showExport?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  selects: () => [],
  searchPlaceholder: 'Cari...',
  search: '',
  showExport: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: Record<string, string>]
  'update:search': [value: string]
  export: []
}>()

function onSelectChange(field: string, value: string) {
  emit('update:modelValue', { ...props.modelValue, [field]: value })
}

function optionsFor(select: FilterSelect) {
  return [{ value: '', label: 'Semua' }, ...select.options]
}
</script>

<template>
  <div class="flex flex-wrap items-center gap-2">
    <TextInput
      class="w-56"
      :model-value="props.search"
      :placeholder="props.searchPlaceholder"
      @update:model-value="emit('update:search', $event)"
    />

    <Select
      v-for="select in props.selects"
      :key="select.field"
      :model-value="props.modelValue[select.field] ?? ''"
      :label="select.label"
      :aria-label="select.label"
      :options="optionsFor(select)"
      @update:model-value="onSelectChange(select.field, String($event))"
    />

    <button
      v-if="props.showExport"
      type="button"
      class="ml-auto rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
      @click="emit('export')"
    >
      Ekspor CSV
    </button>
  </div>
</template>
