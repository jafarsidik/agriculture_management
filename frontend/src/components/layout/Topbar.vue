<script setup lang="ts">
import { computed } from 'vue'
import { roleSummary } from '@/api/roles'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()

const roleLabel = computed(() => roleSummary(session.roles))
/** Semua role tetap tersedia lewat tooltip agar tidak hilang. */
const roleTitle = computed(() => session.roles.join(', ') || 'Tanpa role')
const initials = computed(() => (session.fullName || session.user || '?').charAt(0).toUpperCase())
</script>

<template>
  <header
    class="flex h-14 shrink-0 items-center justify-between gap-4 border-b border-gray-200 bg-white px-6"
  >
    <span
      class="inline-flex max-w-[60%] items-center gap-1.5 truncate rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600"
      :title="roleTitle"
    >
      <span class="size-1.5 shrink-0 rounded-full bg-gray-400" aria-hidden="true" />
      {{ roleLabel }}
    </span>

    <div class="flex items-center gap-3">
      <span class="text-sm font-medium text-gray-900">{{ session.fullName || session.user }}</span>
      <span
        class="flex h-8 w-8 items-center justify-center rounded-full bg-gray-900 text-sm font-semibold text-white"
        aria-hidden="true"
      >
        {{ initials }}
      </span>
    </div>
  </header>
</template>
