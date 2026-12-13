<script setup lang="ts">
import { computed, ref } from 'vue'
import type { SurveyorLive } from '@/api/monitoring'
import { formatKm, formatTime } from '@/utils/format'
import EmptyState from '@/components/common/EmptyState.vue'

const props = defineProps<{
  items: SurveyorLive[]
  selected: string | null
}>()

defineEmits<{ select: [surveyor: string] }>()

const query = ref('')

const onlineCount = computed(() => props.items.filter((item) => item.status_online).length)

const filtered = computed(() => {
  const keyword = query.value.trim().toLowerCase()
  const rows = keyword
    ? props.items.filter(
        (item) =>
          item.nama.toLowerCase().includes(keyword) ||
          item.surveyor.toLowerCase().includes(keyword),
      )
    : props.items.slice()

  return rows.sort((a, b) => {
    if (a.status_online !== b.status_online) return a.status_online ? -1 : 1
    return a.nama.localeCompare(b.nama, 'id')
  })
})
</script>

<template>
  <section class="rounded-lg border border-gray-200 bg-white">
    <header class="flex items-center justify-between border-b border-gray-200 px-4 py-3">
      <h2 class="text-sm font-semibold text-gray-900">Surveyor</h2>
      <span class="text-xs text-gray-500">{{ onlineCount }}/{{ items.length }} online</span>
    </header>

    <div class="px-4 py-3">
      <input
        v-model="query"
        type="search"
        aria-label="Cari surveyor"
        placeholder="Cari nama atau kode…"
        class="w-full rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-800 placeholder:text-gray-400 focus:border-blue-500 focus:outline-none"
      />
    </div>

    <EmptyState
      v-if="items.length === 0"
      title="Belum ada data surveyor."
      note="Posisi surveyor akan tampil setelah perangkat mengirim data."
    />
    <EmptyState
      v-else-if="filtered.length === 0"
      title="Tidak ada surveyor yang cocok."
      note="Coba kata kunci lain."
    />
    <ul v-else class="divide-y divide-gray-100">
      <li v-for="item in filtered" :key="item.surveyor">
        <button
          type="button"
          data-surveyor
          :aria-pressed="item.surveyor === selected"
          class="flex w-full items-center gap-3 border-l-4 px-4 py-3 text-left transition-colors hover:bg-gray-50"
          :class="
            item.surveyor === selected
              ? 'border-l-blue-600 bg-gray-100'
              : 'border-l-transparent'
          "
          @click="$emit('select', item.surveyor)"
        >
          <span
            class="h-2.5 w-2.5 shrink-0 rounded-full"
            :class="item.status_online ? 'bg-green-500' : 'bg-gray-300'"
            aria-hidden="true"
          />
          <span class="min-w-0 flex-1">
            <span class="block truncate text-sm font-medium text-gray-900">{{ item.nama }}</span>
            <span class="block text-xs text-gray-500">{{ item.surveyor }}</span>
          </span>
          <span class="shrink-0 text-right">
            <span class="block text-sm text-gray-700">
              {{ item.status_online ? `${formatKm(item.kecepatan)} km/jam` : 'Offline' }}
            </span>
            <span class="block text-xs text-gray-400">{{ formatTime(item.waktu) }}</span>
          </span>
        </button>
      </li>
    </ul>
  </section>
</template>
