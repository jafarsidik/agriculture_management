<script setup lang="ts">
import { ref, watch } from 'vue'
import { Button, Dialog } from 'frappe-ui'
import { reviewValidation } from '@/api/gis'
import type { ReviewDecision } from '@/api/gis'
import { friendlyError } from '@/utils/errors'

interface Props {
  modelValue: boolean
  target: { doctype: string; name: string } | null
  defaultDecision?: ReviewDecision | null
}

const props = withDefaults(defineProps<Props>(), {
  defaultDecision: null,
})

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  done: [result: { doctype: string; name: string; status_validasi: string }]
}>()

const decision = ref<ReviewDecision | null>(null)
const catatan = ref('')
const error = ref<string | null>(null)
const saving = ref(false)

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    decision.value = props.defaultDecision ?? null
    catatan.value = ''
    error.value = null
    saving.value = false
  },
  { immediate: true },
)

function close(): void {
  emit('update:modelValue', false)
}

async function submit(): Promise<void> {
  error.value = null
  if (!props.target || !decision.value) {
    error.value = 'Pilih keputusan validasi.'
    return
  }
  saving.value = true
  try {
    const result = await reviewValidation(
      props.target.doctype,
      props.target.name,
      decision.value,
      catatan.value,
    )
    emit('done', result)
    emit('update:modelValue', false)
  } catch (err) {
    error.value = friendlyError(err, 'Gagal menyimpan review validasi')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog
    :model-value="props.modelValue"
    title="Review validasi"
    size="md"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-4">
      <p v-if="props.target" class="text-sm text-gray-600">
        {{ props.target.doctype }}
        <span class="font-medium text-gray-900">{{ props.target.name }}</span>
      </p>

      <fieldset class="space-y-2">
        <legend class="text-sm font-medium text-gray-700">Keputusan</legend>
        <label class="flex items-center gap-2 text-sm text-gray-800">
          <input v-model="decision" type="radio" value="setujui" />
          Setujui
        </label>
        <label class="flex items-center gap-2 text-sm text-gray-800">
          <input v-model="decision" type="radio" value="tolak" />
          Tolak
        </label>
      </fieldset>

      <label class="block space-y-1 text-sm">
        <span class="font-medium text-gray-700">Catatan (opsional)</span>
        <textarea
          v-model="catatan"
          aria-label="Catatan review"
          maxlength="500"
          rows="3"
          class="block w-full rounded border border-gray-300 px-2 py-1 text-sm text-gray-900"
        />
      </label>

      <p v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>
    </div>

    <template #actions>
      <div class="flex justify-end gap-2">
        <Button variant="subtle" label="Batal" @click="close" />
        <Button variant="solid" label="Simpan" :loading="saving" :disabled="saving" @click="submit" />
      </div>
    </template>
  </Dialog>
</template>