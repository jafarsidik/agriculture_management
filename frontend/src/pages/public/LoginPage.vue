<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
const redirectTo = () => {
  const target = route.query['redirect-to']
  return typeof target === 'string' ? target : '/geotag-das'
}
const loginHref = () => `/login?redirect-to=${encodeURIComponent(redirectTo())}`
</script>

<template>
  <section class="mx-auto mt-16 max-w-md space-y-3 text-center">
    <h1 class="text-xl font-semibold text-gray-900">Sesi tidak ditemukan</h1>
    <p class="text-sm text-gray-600">
      Silakan masuk lewat akun Frappe Anda, lalu buka kembali
      <code>{{ redirectTo() }}</code>.
    </p>
    <a class="inline-block text-sm font-medium text-blue-600 hover:underline" :href="loginHref()">
      Halaman masuk
    </a>
  </section>
</template>
