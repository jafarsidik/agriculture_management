<script setup lang="ts">
import { computed } from 'vue'
import { LineChart } from 'frappe-ui/charts'
import type { SeriesStyle } from 'frappe-ui/charts'
import type { DashboardSCurve } from '@/api/dashboard'
import { formatNumber } from '@/utils/format'
import EmptyState from '@/components/common/EmptyState.vue'
import { toSCurveRows } from './chartData'

const props = defineProps<{ sCurve: DashboardSCurve }>()

const rows = computed(() => toSCurveRows(props.sCurve))

const SERIES: Record<string, SeriesStyle> = {
  rencana: { label: 'Rencana', color: '#94a3b8', dashed: true },
  realisasi: { label: 'Realisasi', color: '#2563eb', showDataPoints: true },
}
</script>

<template>
  <div v-if="rows.length" data-chart-frame class="h-72 w-full">
    <LineChart
      :data="rows"
      x="periode"
      :y="['rencana', 'realisasi']"
      title="Kurva S — Rencana vs Realisasi"
      :y-axis="{ title: 'Tanaman', format: formatNumber }"
      :series-config="SERIES"
    />
  </div>
  <EmptyState
    v-else
    title="Belum ada rencana progres"
    note="Kurva S akan tampil setelah rencana progres diisi."
  />
</template>