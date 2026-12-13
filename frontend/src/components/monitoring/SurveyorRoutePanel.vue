<script setup lang="ts">
import { computed } from 'vue'
import { DatePicker } from 'frappe-ui'
import type { SurveyorDailyCoverage, SurveyorRoute, SurveyorSession } from '@/api/monitoring'
import { formatDate, formatDuration, formatKm, formatTime } from '@/utils/format'
import { todayIso } from '@/utils/date'
import EmptyState from '@/components/common/EmptyState.vue'
import ErrorState from '@/components/common/ErrorState.vue'
import LoadingState from '@/components/common/LoadingState.vue'

const props = defineProps<{
  surveyorName: string | null
  tanggal: string
  route: SurveyorRoute | null
  sessions: SurveyorSession[]
  coverage: SurveyorDailyCoverage[]
  routeLoading: boolean
  routeError: string | null
  sessionsLoading: boolean
  sessionsError: string | null
}>()

const emit = defineEmits<{
  'update:tanggal': [value: string]
  retryRoute: []
  retrySessions: []
}>()

const routeEmpty = computed(
  () => props.route === null || props.route.ringkasan.jumlah_titik === 0,
)

const coverageEmpty = computed(
  () =>
    props.coverage.length === 0 ||
    props.coverage.every((row) => row.sesi === 0 && row.jumlah_titik === 0),
)

function onDateChange(value: unknown): void {
  if (typeof value === 'string' && value.length > 0) emit('update:tanggal', value)
}
</script>

<template>
  <section class="rounded-lg border border-gray-200 bg-white">
    <header class="border-b border-gray-200 px-4 py-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="text-sm font-semibold text-gray-900">Rute &amp; Sesi</h2>
          <p v-if="surveyorName" class="text-xs text-gray-500">{{ surveyorName }}</p>
        </div>
        <DatePicker
          v-if="surveyorName"
          :model-value="tanggal"
          :max="todayIso()"
          label="Tanggal"
          @update:model-value="onDateChange"
        />
      </div>
    </header>

    <EmptyState
      v-if="!surveyorName"
      title="Pilih surveyor untuk melihat rute dan sesi."
      note="Klik salah satu surveyor pada daftar di samping."
    />

    <div v-else class="space-y-6 px-4 py-4">
      <div>
        <h3 class="text-xs font-semibold uppercase tracking-wide text-gray-500">Rute</h3>
        <LoadingState v-if="routeLoading" label="Memuat rute…" />
        <ErrorState v-else-if="routeError" :message="routeError" @retry="$emit('retryRoute')" />
        <template v-else>
          <div v-if="!routeEmpty && route" class="mt-2 grid grid-cols-3 gap-2">
            <div class="rounded-md border border-gray-200 px-3 py-2">
              <p class="text-xs text-gray-500">Jarak</p>
              <p class="text-sm font-medium text-gray-900">
                {{ formatKm(route.ringkasan.jarak_km) }} km
              </p>
            </div>
            <div class="rounded-md border border-gray-200 px-3 py-2">
              <p class="text-xs text-gray-500">Durasi</p>
              <p class="text-sm font-medium text-gray-900">
                {{ formatDuration(route.ringkasan.durasi_menit) }}
              </p>
            </div>
            <div class="rounded-md border border-gray-200 px-3 py-2">
              <p class="text-xs text-gray-500">Titik</p>
              <p class="text-sm font-medium text-gray-900">{{ route.ringkasan.jumlah_titik }}</p>
            </div>
          </div>
          <p v-if="routeEmpty" class="mt-2 text-sm text-gray-500">
            Tidak ada perjalanan pada tanggal ini.
          </p>
        </template>
      </div>

      <div>
        <h3 class="text-xs font-semibold uppercase tracking-wide text-gray-500">Sesi</h3>
        <LoadingState v-if="sessionsLoading" label="Memuat sesi…" />
        <ErrorState
          v-else-if="sessionsError"
          :message="sessionsError"
          @retry="$emit('retrySessions')"
        />
        <p v-else-if="sessions.length === 0" class="mt-2 text-sm text-gray-500">
          Belum ada sesi pada tanggal ini.
        </p>
        <div v-else class="mt-2 overflow-x-auto">
          <table class="w-full text-left text-sm">
            <caption class="sr-only">
              Daftar sesi surveyor pada tanggal terpilih
            </caption>
            <thead class="text-xs uppercase text-gray-500">
              <tr>
                <th scope="col" class="py-1 pr-3 font-medium">Mulai</th>
                <th scope="col" class="py-1 pr-3 font-medium">Selesai</th>
                <th scope="col" class="py-1 pr-3 font-medium">Durasi</th>
                <th scope="col" class="py-1 pr-3 font-medium">Jarak</th>
                <th scope="col" class="py-1 pr-3 font-medium">Titik</th>
                <th scope="col" class="py-1 font-medium">Status</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-100">
              <tr v-for="item in sessions" :key="item.name">
                <td class="py-1.5 pr-3">{{ formatTime(item.mulai) }}</td>
                <td class="py-1.5 pr-3">{{ item.selesai ? formatTime(item.selesai) : '—' }}</td>
                <td class="py-1.5 pr-3">{{ formatDuration(item.durasi_menit) }}</td>
                <td class="py-1.5 pr-3">{{ formatKm(item.jarak_km) }} km</td>
                <td class="py-1.5 pr-3">{{ item.jumlah_titik }}</td>
                <td class="py-1.5">
                  <span
                    class="rounded-full px-2 py-0.5 text-xs font-medium"
                    :class="
                      item.status === 'Selesai'
                        ? 'bg-green-50 text-green-700'
                        : 'bg-amber-50 text-amber-700'
                    "
                  >
                    {{ item.status }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <h3 class="text-xs font-semibold uppercase tracking-wide text-gray-500">
          Cakupan Harian
        </h3>
        <p v-if="coverageEmpty" class="mt-2 text-sm text-gray-500">
          Belum ada sesi pada rentang ini.
        </p>
        <div v-else class="mt-2 overflow-x-auto">
          <table class="w-full text-left text-sm">
            <caption class="sr-only">
              Cakupan harian surveyor dalam rentang tanggal
            </caption>
            <thead class="text-xs uppercase text-gray-500">
              <tr>
                <th scope="col" class="py-1 pr-3 font-medium">Tanggal</th>
                <th scope="col" class="py-1 pr-3 font-medium">Sesi</th>
                <th scope="col" class="py-1 pr-3 font-medium">Jarak</th>
                <th scope="col" class="py-1 pr-3 font-medium">Durasi</th>
                <th scope="col" class="py-1 font-medium">Titik</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-100">
              <tr
                v-for="row in coverage"
                :key="row.tanggal"
                :class="row.tanggal === tanggal ? 'bg-blue-50' : undefined"
              >
                <td class="py-1.5 pr-3">{{ formatDate(row.tanggal) }}</td>
                <td class="py-1.5 pr-3">{{ row.sesi }}</td>
                <td class="py-1.5 pr-3">{{ formatKm(row.jarak_km) }} km</td>
                <td class="py-1.5 pr-3">{{ formatDuration(row.durasi_menit) }}</td>
                <td class="py-1.5">{{ row.jumlah_titik }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <p class="border-t border-gray-100 pt-3 text-xs text-gray-500">
        Halaman ini hanya untuk pemantauan. Sesi tidak dapat dimulai atau diakhiri dari sini.
      </p>
    </div>
  </section>
</template>
