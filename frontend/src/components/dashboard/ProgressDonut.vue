<script setup lang="ts">
import { computed } from 'vue'
import { DonutChart } from 'frappe-ui/charts'
import type { DashboardDoughnut } from '@/api/dashboard'
import { formatNumber } from '@/utils/format'
import EmptyState from '@/components/common/EmptyState.vue'
import { DONUT_COLORS, toDonutRows } from './chartData'

const props = defineProps<{ doughnut: DashboardDoughnut }>()

const rows = computed(() => toDonutRows(props.doughnut))
</script>

<template>
  <div v-if="rows.length" data-chart-frame class="h-72 w-full">
    <DonutChart
      :data="rows"
      category="kategori"
      value="jumlah"
      title="Komposisi Kewajiban"
      center-label="Kewajiban"
      order="rows"
      :colors="DONUT_COLORS"
      :format="formatNumber"
    />
  </div>
  <EmptyState
    v-else
    title="Belum ada data kewajiban"
    note="Data kewajiban akan tampil setelah tanaman tercatat."
  />
</template>