<script setup lang="ts">
import { computed } from 'vue'
import { menuForRoles } from '@/api/roles'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const menu = computed(() => menuForRoles(session.roles))
</script>

<template>
  <aside class="flex h-full w-64 shrink-0 flex-col border-r border-gray-200 bg-white">
    <div class="flex items-center gap-2.5 px-5 py-5">
      <span
        class="flex h-8 w-8 items-center justify-center rounded-lg bg-gray-900 text-sm font-bold text-white"
        aria-hidden="true"
      >
        G
      </span>
      <span class="text-base font-semibold text-gray-900">WebGIS Pertanian</span>
    </div>

    <nav class="flex-1 overflow-y-auto px-3 pb-4" aria-label="Navigasi utama">
      <ul class="space-y-1">
        <li v-for="item in menu" :key="item.route" class="text-gray-700">
          <router-link
            :to="item.route"
            class="block rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-gray-100"
            active-class="bg-gray-900 text-white hover:bg-gray-800"
          >
            {{ item.label }}
          </router-link>
        </li>
      </ul>
    </nav>
  </aside>
</template>
