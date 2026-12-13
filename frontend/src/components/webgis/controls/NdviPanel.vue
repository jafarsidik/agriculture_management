<script setup lang="ts">
import { DatePicker } from 'frappe-ui'
import { ref } from 'vue'

/**
 * Panel NDVI — **interface saja**. Sumber citra (Sentinel-2/GEE) dan pemrosesan
 * raster belum tersedia di environment ini, jadi seluruh kontrol dinonaktifkan
 * dan tidak ada nilai NDVI yang ditampilkan maupun dikarang (aturan spec §9).
 */
withDefaults(
  defineProps<{
    /** Alasan dependensi; ditampilkan apa adanya kepada pengguna. */
    reason?: string
  }>(),
  { reason: 'Butuh sumber citra (Sentinel-2/GEE) dan pemrosesan raster di server.' },
)

const sebelum = ref('')
const sesudah = ref('')
</script>

<template>
  <div class="rounded-md border border-dashed border-gray-300 bg-gray-50 p-3 text-xs">
    <div class="flex items-center justify-between gap-2">
      <h3 class="font-semibold text-gray-700">NDVI &amp; Indeks Vegetasi</h3>
      <span
        class="shrink-0 rounded-full border border-gray-300 bg-white px-2 py-0.5 text-[10px] font-medium text-gray-500"
      >
        Belum tersedia
      </span>
    </div>

    <p class="mt-1 leading-tight text-gray-500">
      Pilih dua tanggal untuk membandingkan sebelum/sesudah. Fitur ini
      dinonaktifkan: {{ reason }}
    </p>

    <div class="mt-3 grid grid-cols-2 gap-2">
      <div>
        <span class="block text-[11px] text-gray-500">Sebelum</span>
        <DatePicker v-model="sebelum" disabled label="Sebelum" />
      </div>
      <div>
        <span class="block text-[11px] text-gray-500">Sesudah</span>
        <DatePicker v-model="sesudah" disabled label="Sesudah" />
      </div>
    </div>

    <button
      type="button"
      class="mt-3 w-full cursor-not-allowed rounded-md border border-gray-300 px-3 py-1.5 font-medium text-gray-400"
      disabled
      aria-label="Bandingkan NDVI (belum tersedia)"
    >
      Bandingkan NDVI
    </button>

    <p class="mt-2 text-[11px] italic text-gray-400">
      Tidak ada nilai NDVI yang ditampilkan sampai sumber citra tersedia.
    </p>
  </div>
</template>
