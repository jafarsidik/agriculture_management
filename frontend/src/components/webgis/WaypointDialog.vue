<script setup lang="ts">
import { ref, watch } from 'vue'
import { Button, Dialog } from 'frappe-ui'
import { createWaypoint, updateWaypointPosition } from '@/api/waypoint'
import { friendlyError } from '@/utils/errors'

interface Props {
  modelValue: boolean
  mode: 'create' | 'move'
  posisi: [number, number]
  name?: string
  /** Posisi sebelum dipindah (hanya mode move). */
  oldPosisi?: [number, number] | null
}

const props = withDefaults(defineProps<Props>(), {
  name: '',
  oldPosisi: null,
})

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  done: [record: Record<string, unknown>]
}>()

const TIPE_OPTIONS = ['Start', 'End', 'Patok', 'Lainnya']

const kode = ref('')
const nama = ref('')
const tipe = ref('Patok')
const catatan = ref('')
const lng = ref(0)
const lat = ref(0)
const error = ref<string | null>(null)
const saving = ref(false)

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    kode.value = ''
    nama.value = ''
    tipe.value = 'Patok'
    catatan.value = ''
    lng.value = props.posisi[0]
    lat.value = props.posisi[1]
    error.value = null
    saving.value = false
  },
  { immediate: true },
)

watch(
  () => props.posisi,
  (posisi) => {
    if (!props.modelValue) return
    lng.value = posisi[0]
    lat.value = posisi[1]
  },
)

function close(): void {
  if (saving.value) return
  emit('update:modelValue', false)
}

function onDialogUpdate(value: boolean): void {
  if (!value && saving.value) return
  emit('update:modelValue', value)
}

function validate(): string | null {
  if (props.mode === 'create') {
    if (!kode.value.trim()) return 'Kode wajib diisi'
    if (!nama.value.trim()) return 'Nama wajib diisi'
  } else if (!props.name) {
    return 'Waypoint wajib dipilih'
  }
  const longitude = Number(lng.value)
  const latitude = Number(lat.value)
  if (!Number.isFinite(longitude) || longitude < -180 || longitude > 180) {
    return 'Longitude harus antara -180 dan 180'
  }
  if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90) {
    return 'Latitude harus antara -90 dan 90'
  }
  return null
}

async function submit(): Promise<void> {
  error.value = null
  const message = validate()
  if (message) {
    error.value = message
    return
  }

  const posisi: [number, number] = [Number(lng.value), Number(lat.value)]
  saving.value = true
  try {
    const record =
      props.mode === 'create'
        ? await createWaypoint({
            kode: kode.value.trim(),
            nama: nama.value.trim(),
            tipe: tipe.value,
            posisi,
            catatan: catatan.value,
          })
        : await updateWaypointPosition(props.name, posisi)
    emit('done', record)
    emit('update:modelValue', false)
  } catch (err) {
    error.value = friendlyError(err, 'Gagal menyimpan waypoint')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog
    :model-value="props.modelValue"
    :title="props.mode === 'create' ? 'Tambah Waypoint' : 'Pindahkan Waypoint'"
    size="md"
    @update:model-value="onDialogUpdate"
  >
    <div class="space-y-3">
      <template v-if="props.mode === 'create'">
        <label class="block space-y-1 text-sm">
          <span class="font-medium text-gray-700">Kode</span>
          <input
            v-model="kode"
            data-testid="wp-kode"
            type="text"
            aria-label="Kode waypoint"
            :aria-invalid="error ? 'true' : 'false'"
            :aria-describedby="error ? 'wp-error' : undefined"
            class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          />
        </label>
        <label class="block space-y-1 text-sm">
          <span class="font-medium text-gray-700">Nama</span>
          <input
            v-model="nama"
            data-testid="wp-nama"
            type="text"
            aria-label="Nama waypoint"
            :aria-invalid="error ? 'true' : 'false'"
            :aria-describedby="error ? 'wp-error' : undefined"
            class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          />
        </label>
        <label class="block space-y-1 text-sm">
          <span class="font-medium text-gray-700">Tipe</span>
          <select
            v-model="tipe"
            data-testid="wp-tipe"
            aria-label="Tipe waypoint"
            class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          >
            <option v-for="option in TIPE_OPTIONS" :key="option" :value="option">
              {{ option }}
            </option>
          </select>
        </label>
      </template>

      <template v-else>
        <p class="text-sm text-gray-600">
          Waypoint <span class="font-medium text-gray-900">{{ props.name }}</span>
        </p>
        <p v-if="props.oldPosisi" class="text-xs text-gray-500">
          Posisi lama: {{ props.oldPosisi[0] }}, {{ props.oldPosisi[1] }}
        </p>
      </template>

      <div class="grid grid-cols-2 gap-2">
        <label class="block space-y-1 text-sm">
          <span class="font-medium text-gray-700">Longitude</span>
          <input
            v-model.number="lng"
            data-testid="wp-lng"
            type="number"
            step="any"
            aria-label="Longitude waypoint"
            :aria-invalid="error ? 'true' : 'false'"
            :aria-describedby="error ? 'wp-error' : undefined"
            class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          />
        </label>
        <label class="block space-y-1 text-sm">
          <span class="font-medium text-gray-700">Latitude</span>
          <input
            v-model.number="lat"
            data-testid="wp-lat"
            type="number"
            step="any"
            aria-label="Latitude waypoint"
            :aria-invalid="error ? 'true' : 'false'"
            :aria-describedby="error ? 'wp-error' : undefined"
            class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
          />
        </label>
      </div>

      <label v-if="props.mode === 'create'" class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Catatan (opsional)</span>
        <textarea
          v-model="catatan"
          data-testid="wp-catatan"
          rows="2"
          aria-label="Catatan waypoint"
          class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
        />
      </label>

      <p v-if="error" id="wp-error" class="text-sm text-red-600" role="alert">{{ error }}</p>
    </div>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button variant="subtle" label="Batal" :disabled="saving" @click="close" />
        <Button variant="solid" label="Simpan" :loading="saving" :disabled="saving" @click="submit" />
      </div>
    </template>
  </Dialog>
</template>