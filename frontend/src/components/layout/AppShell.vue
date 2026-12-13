<script setup lang="ts">
import Sidebar from './Sidebar.vue'
import Topbar from './Topbar.vue'
</script>

<template>
  <div class="flex h-full">
    <Sidebar />
    <div class="flex flex-1 flex-col overflow-hidden">
      <Topbar />
      <main class="flex-1 overflow-auto bg-gray-50">
        <div class="mx-auto w-full max-w-7xl p-6">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>
