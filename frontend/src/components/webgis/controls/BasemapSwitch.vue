<script setup lang="ts">
import { Select } from 'frappe-ui'

type Basemap = 'osm' | 'satelit' | 'terrain' | 'topografi' | 'kosong'

const props = defineProps<{ modelValue: Basemap }>()
const emit = defineEmits<{ 'update:modelValue': [value: Basemap] }>()

const options = [
  { value: 'osm', label: 'OSM (jalan)' },
  { value: 'satelit', label: 'Satelit' },
  { value: 'terrain', label: 'Terrain' },
  { value: 'topografi', label: 'Topografi' },
  { value: 'kosong', label: 'Kosong' },
]

function onChange(value: unknown) {
  if (typeof value === 'string') emit('update:modelValue', value as Basemap)
}
</script>

<template>
  <Select
    :model-value="props.modelValue"
    :options="options"
    aria-label="Basemap"
    @update:model-value="onChange"
  />
</template>