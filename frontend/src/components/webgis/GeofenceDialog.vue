<script setup lang="ts">
import { ref, watch } from 'vue'
import { Button, Dialog } from 'frappe-ui'
import { getGeofenceAlerts, type GeofenceAlert } from '@/api/gis'
import { friendlyError } from '@/utils/errors'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

const alerts = ref<GeofenceAlert[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

watch(
  () => props.modelValue,
  (open) => {
    if (open) void load()
  },
  { immediate: true },
)

async function load(): Promise<void> {
  loading.value = true
  error.value = null
  try {
    const result = await getGeofenceAlerts()
    alerts.value = result.alerts
  } catch (err) {
    error.value = friendlyError(err, 'Gagal memuat peringatan geofence')
  } finally {
    loading.value = false
  }
}

function close(): void {
  emit('update:modelValue', false)
}
</script>

<template>
  <Dialog
    :model-value="props.modelValue"
    title="Geofence surveyor"
    size="md"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-3">
      <p v-if="loading" class="text-sm text-gray-500">Memuat…</p>
      <p v-else-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>
      <p v-else-if="alerts.length === 0" class="text-sm text-green-700">
        Tidak ada surveyor di luar area penugasan.
      </p>
      <ul v-else class="space-y-2">
        <li
          v-for="alert in alerts"
          :key="`${alert.surveyor}-${alert.waktu}`"
          class="rounded border border-red-200 bg-red-50 p-2 text-sm"
        >
          <p class="font-medium text-red-800">{{ alert.nama || alert.surveyor }}</p>
          <p class="text-xs text-red-700">
            {{ alert.message }} · {{ alert.waktu }}
          </p>
          <p class="text-xs text-gray-600">
            {{ alert.latitude.toFixed(5) }}, {{ alert.longitude.toFixed(5) }} · Farm:
            {{ alert.farms.join(', ') }}
          </p>
        </li>
      </ul>
    </div>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button variant="subtle" label="Muat ulang" :loading="loading" @click="load" />
        <Button variant="solid" label="Tutup" @click="close" />
      </div>
    </template>
  </Dialog>
</template>