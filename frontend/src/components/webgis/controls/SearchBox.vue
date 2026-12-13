<script setup lang="ts">
import { ref, watch } from 'vue'
import { TextInput } from 'frappe-ui'
import { searchSkList } from '@/api/sk'
import { friendlyError } from '@/utils/errors'

/** Hasil pencarian SK yang bisa dipilih untuk memusatkan peta. */
export interface SkSearchResult {
  name: string
  nomor_sk: string
  nama_das: string
}

const props = defineProps<{ modelValue: string }>()
const emit = defineEmits<{
  'update:modelValue': [value: string]
  select: [result: SkSearchResult]
}>()

const MIN_QUERY = 2

const query = ref(props.modelValue)
const results = ref<SkSearchResult[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
/** True setelah pencarian selesai untuk kueri yang cukup panjang. */
const searched = ref(false)
/** Token agar hasil kueri lama tidak menimpa hasil kueri terbaru. */
let token = 0

const resource = searchSkList()

watch(
  () => props.modelValue,
  (value) => {
    if (value !== query.value) query.value = value
  },
)

function toResult(row: Record<string, unknown>): SkSearchResult {
  return {
    name: String(row.name ?? ''),
    nomor_sk: String(row.nomor_sk ?? row.name ?? ''),
    nama_das: String(row.nama_das ?? ''),
  }
}

async function search(value: string): Promise<void> {
  const needle = value.trim()
  const myToken = ++token

  if (needle.length < MIN_QUERY) {
    results.value = []
    searched.value = false
    return
  }

  loading.value = true
  error.value = null
  try {
    resource.update({
      orFilters: [
        ['nomor_sk', 'like', `%${needle}%`],
        ['nama_das', 'like', `%${needle}%`],
      ],
    })
    const rows = (await resource.reload()) as Array<Record<string, unknown>> | null
    if (myToken !== token) return
    results.value = (Array.isArray(rows) ? rows : []).map(toResult)
    searched.value = true
  } catch (err) {
    if (myToken !== token) return
    error.value = friendlyError(err, 'Gagal mencari SK')
    results.value = []
  } finally {
    if (myToken === token) loading.value = false
  }
}

function onInput(value: string): void {
  query.value = value
  emit('update:modelValue', value)
  void search(value)
}

function choose(result: SkSearchResult): void {
  results.value = []
  searched.value = false
  emit('select', result)
}
</script>

<template>
  <div class="relative w-full">
    <TextInput
      :model-value="props.modelValue"
      aria-label="Cari SK"
      placeholder="Cari SK (nomor / DAS)"
      class="w-full"
      @update:model-value="onInput"
    />

    <p v-if="error" class="mt-1 text-xs text-red-600">{{ error }}</p>
    <p v-else-if="loading" class="mt-1 text-xs text-gray-500">Mencari…</p>

    <ul
      v-if="searched && results.length"
      class="absolute z-20 mt-1 max-h-64 w-full overflow-auto rounded-md border border-gray-200 bg-white py-1 shadow-lg"
    >
      <li v-for="item in results" :key="item.name">
        <button
          type="button"
          data-sk-result
          class="flex w-full flex-col items-start px-3 py-2 text-left text-sm hover:bg-gray-50"
          @click="choose(item)"
        >
          <span class="font-medium text-gray-900">{{ item.nomor_sk }}</span>
          <span class="text-xs text-gray-500">{{ item.nama_das }}</span>
        </button>
      </li>
    </ul>
    <p
      v-else-if="searched && !results.length"
      class="absolute z-20 mt-1 w-full rounded-md border border-gray-200 bg-white px-3 py-2 text-xs text-gray-500 shadow-lg"
    >
      Tidak ada SK cocok.
    </p>
  </div>
</template>