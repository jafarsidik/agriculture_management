<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Button, Dialog } from 'frappe-ui'
import {
  bulkReviewValidation,
  getDataQuality,
  type DataQuality,
  type QualityItem,
  type ReviewDecision,
} from '@/api/gis'
import { friendlyError } from '@/utils/errors'

const props = withDefaults(
  defineProps<{ modelValue: boolean; canReview?: boolean }>(),
  { canReview: false },
)

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  done: [updated: number]
}>()

const quality = ref<DataQuality | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const saving = ref(false)
const selected = ref<Set<string>>(new Set())

const reviewItems = computed<QualityItem[]>(() => quality.value?.perlu_review.items ?? [])

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    selected.value = new Set()
    void load()
  },
  { immediate: true },
)

async function load(): Promise<void> {
  loading.value = true
  error.value = null
  try {
    quality.value = await getDataQuality()
  } catch (err) {
    error.value = friendlyError(err, 'Gagal memuat kualitas data')
  } finally {
    loading.value = false
  }
}

function toggle(name: string): void {
  const next = new Set(selected.value)
  if (next.has(name)) next.delete(name)
  else next.add(name)
  selected.value = next
}

function toggleAll(): void {
  if (selected.value.size === reviewItems.value.length) selected.value = new Set()
  else selected.value = new Set(reviewItems.value.map((item) => item.name))
}

async function apply(decision: ReviewDecision): Promise<void> {
  if (!props.canReview || selected.value.size === 0) return
  saving.value = true
  error.value = null
  try {
    const result = await bulkReviewValidation([...selected.value], decision)
    emit('done', result.updated)
    selected.value = new Set()
    await load()
  } catch (err) {
    error.value = friendlyError(err, 'Gagal memperbarui validasi')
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
    title="Kualitas data"
    size="lg"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-4">
      <p v-if="loading" class="text-sm text-gray-500">Memuat…</p>
      <p v-else-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>

      <div v-else-if="quality" class="grid grid-cols-3 gap-2 text-center">
        <div class="rounded border border-gray-200 p-2">
          <p class="text-lg font-semibold text-gray-900">{{ quality.perlu_review.count }}</p>
          <p class="text-[11px] text-gray-500">Perlu review</p>
        </div>
        <div class="rounded border border-gray-200 p-2">
          <p class="text-lg font-semibold text-gray-900">{{ quality.outside_plot.count }}</p>
          <p class="text-[11px] text-gray-500">Di luar plot</p>
        </div>
        <div class="rounded border border-gray-200 p-2">
          <p class="text-lg font-semibold text-gray-900">{{ quality.empty_plot.count }}</p>
          <p class="text-[11px] text-gray-500">Plot tanpa tanaman</p>
        </div>
      </div>

      <section v-if="quality && reviewItems.length" class="space-y-2">
        <div class="flex items-center justify-between">
          <h3 class="text-sm font-semibold text-gray-800">Perlu review</h3>
          <button type="button" class="text-xs text-gray-600 hover:underline" @click="toggleAll">
            {{ selected.size === reviewItems.length ? 'Batal pilih semua' : 'Pilih semua' }}
          </button>
        </div>
        <ul class="max-h-56 space-y-1 overflow-y-auto">
          <li v-for="item in reviewItems" :key="item.name">
            <label class="flex items-center gap-2 text-sm text-gray-800">
              <input
                type="checkbox"
                :checked="selected.has(item.name)"
                @change="toggle(item.name)"
              />
              <span class="font-medium">{{ item.label }}</span>
              <span class="text-xs text-gray-500">{{ item.farm_plot }}</span>
            </label>
          </li>
        </ul>
      </section>

      <p v-if="quality && quality.outside_plot.count === 0 && quality.empty_plot.count === 0 && reviewItems.length === 0" class="text-sm text-green-700">
        Tidak ada masalah kualitas data yang terdeteksi.
      </p>
    </div>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button variant="subtle" label="Tutup" @click="close" />
        <template v-if="props.canReview">
          <Button
            variant="subtle"
            label="Tolak terpilih"
            :disabled="saving || selected.size === 0"
            @click="apply('tolak')"
          />
          <Button
            variant="solid"
            label="Setujui terpilih"
            :loading="saving"
            :disabled="saving || selected.size === 0"
            @click="apply('setujui')"
          />
        </template>
      </div>
    </template>
  </Dialog>
</template>