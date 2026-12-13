<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import type { DashboardSkRow } from '@/api/dashboard'
import { formatHaNumber, formatNumber } from '@/utils/format'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatPercent } from './chartData'

const props = defineProps<{ rows: DashboardSkRow[] }>()

const sorted = computed(() =>
  [...props.rows].sort(
    (a, b) =>
      a.persen_realisasi - b.persen_realisasi ||
      a.nomor_sk.localeCompare(b.nomor_sk),
  ),
)

function statusClass(status: string): string {
  return status === 'Selesai'
    ? 'bg-green-100 text-green-700'
    : 'bg-amber-100 text-amber-700'
}
</script>

<template>
  <section class="space-y-2">
    <h2 class="text-base font-semibold text-gray-900">Progres per SK</h2>
    <p class="text-sm text-gray-500">Klik nomor SK untuk membuka dashboard SK.</p>

    <EmptyState v-if="!sorted.length" title="Belum ada SK" note="Belum ada SK Rehab DAS yang tercatat." />

    <div v-else class="overflow-x-auto">
      <table class="w-full border-collapse text-sm">
        <caption class="sr-only">Progres per SK</caption>
        <thead>
          <tr class="border-b border-gray-200 text-left text-gray-500">
            <th scope="col" class="py-2 pr-4 font-medium">Nomor SK</th>
            <th scope="col" class="py-2 pr-4 font-medium">Nama DAS</th>
            <th scope="col" class="py-2 pr-4 font-medium">Provinsi</th>
            <th scope="col" class="py-2 pr-4 font-medium">Status</th>
            <th scope="col" class="py-2 pr-4 text-right font-medium">Luas Kewajiban</th>
            <th scope="col" class="py-2 pr-4 text-right font-medium">Target</th>
            <th scope="col" class="py-2 pr-4 text-right font-medium">Realisasi</th>
            <th scope="col" class="py-2 text-right font-medium">Capaian</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in sorted" :key="row.name" class="border-b border-gray-100">
            <td class="py-2 pr-4">
              <RouterLink
                class="font-medium text-blue-600 hover:underline"
                :to="{
                  name: 'sk-rehab-detail',
                  params: { name: row.name },
                  query: { tab: 'dashboard' },
                }"
              >
                {{ row.nomor_sk }}
              </RouterLink>
            </td>
            <td class="py-2 pr-4 text-gray-700">{{ row.nama_das }}</td>
            <td class="py-2 pr-4 text-gray-700">{{ row.provinsi }}</td>
            <td class="py-2 pr-4">
              <span
                class="inline-block rounded-full px-2 py-0.5 text-xs font-medium"
                :class="statusClass(row.status)"
              >
                {{ row.status }}
              </span>
            </td>
            <td class="py-2 pr-4 text-right tabular-nums">{{ formatHaNumber(row.luas_kewajiban_ha) }} ha</td>
            <td class="py-2 pr-4 text-right tabular-nums">{{ formatNumber(row.target_tanaman) }}</td>
            <td class="py-2 pr-4 text-right tabular-nums">{{ formatNumber(row.realisasi_tanaman) }}</td>
            <td class="py-2 text-right tabular-nums">{{ formatPercent(row.persen_realisasi) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
