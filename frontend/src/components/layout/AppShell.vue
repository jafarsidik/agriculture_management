<script setup lang="ts">
import Topbar from './Topbar.vue'
</script>

<template>
  <div class="flex h-full flex-col">
    <Topbar />
    <main class="flex-1 overflow-auto bg-gray-50">
      <div class="mx-auto w-full max-w-7xl p-6">
        <router-view />
      </div>
    </main>
  </div>
</template>