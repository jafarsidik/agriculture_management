<script setup lang="ts">
import { ref, watch } from 'vue'
import { Button, Dialog, Select } from 'frappe-ui'
import { listResource } from '@/api/resource'
import { SURVEYOR_LIST, insertPenugasan } from '@/api/surveyor'
import { friendlyError } from '@/utils/errors'

const props = withDefaults(
  defineProps<{ modelValue: boolean; farm: string; wilayah?: string }>(),
  { wilayah: '' },
)

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  done: []
}>()

const surveyors = listResource(SURVEYOR_LIST)
const surveyorOptions = ref<{ value: string; label: string }[]>([])
const surveyor = ref('')
const periode = ref(String(new Date().getFullYear()))
const wilayah = ref('')
const error = ref<string | null>(null)
const saving = ref(false)

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    surveyor.value = ''
    periode.value = String(new Date().getFullYear())
    wilayah.value = props.wilayah
    error.value = null
    saving.value = false
    void loadSurveyors()
  },
  { immediate: true },
)

async function loadSurveyors(): Promise<void> {
  try {
    const rows = (await surveyors.reload()) as Array<Record<string, unknown>> | null
    surveyorOptions.value = (rows ?? []).map((row) => ({
      value: String(row.name ?? ''),
      label: String(row.nama ?? row.name ?? ''),
    }))
  } catch {
    surveyorOptions.value = []
  }
}

async function submit(): Promise<void> {
  error.value = null
  if (!surveyor.value || !props.farm) {
    error.value = 'Pilih surveyor dulu.'
    return
  }
  saving.value = true
  try {
    await insertPenugasan().submit({
      surveyor: surveyor.value,
      farm: props.farm,
      wilayah: wilayah.value,
      periode: periode.value,
      status: 'Berjalan',
    })
    emit('done')
    emit('update:modelValue', false)
  } catch (err) {
    error.value = friendlyError(err, 'Gagal membuat penugasan')
  } finally {
    saving.value = false
  }
}

function close(): void {
  emit('update:modelValue', false)
}
</script>

<template>
  <Dialog
    :model-value="props.modelValue"
    title="Buat Penugasan"
    size="md"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-3">
      <p class="text-sm text-gray-600">
        Farm: <span class="font-medium text-gray-900">{{ props.farm || '—' }}</span>
      </p>

      <label class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Surveyor</span>
        <Select
          :model-value="surveyor"
          :options="surveyorOptions"
          aria-label="Surveyor"
          @update:model-value="surveyor = String($event)"
        />
      </label>

      <label class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Wilayah</span>
        <input
          v-model="wilayah"
          type="text"
          class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          aria-label="Wilayah"
        />
      </label>

      <label class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Periode</span>
        <input
          v-model="periode"
          type="text"
          class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          aria-label="Periode"
        />
      </label>

      <p v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>
    </div>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button variant="subtle" label="Batal" @click="close" />
        <Button
          variant="solid"
          label="Buat"
          :loading="saving"
          :disabled="saving || !props.farm"
          @click="submit"
        />
      </div>
    </template>
  </Dialog>
</template>