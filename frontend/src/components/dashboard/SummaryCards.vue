<script setup lang="ts">
import { NumberCard } from 'frappe-ui/charts'
import type { SummaryCard } from './types'

defineProps<{ cards: SummaryCard[] }>()
</script>

<template>
  <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-5">
    <NumberCard
      v-for="card in cards"
      :key="card.key"
      :title="card.title"
      :value="card.value"
      :suffix="card.suffix"
      :format="card.format"
      :progress="card.progress"
    />
  </div>
</template>