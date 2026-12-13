<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useSlots, watch } from 'vue'
import type { RouteLocationRaw } from 'vue-router'
import {
  List,
  ListCell,
  ListHeader,
  ListHeaderCell,
  ListHeaderCellSort,
  ListRow,
  ListRows,
} from 'frappe-ui/list'
import type { ListConfig, ListFilter, TableColumn } from '@/api/types'
import { fetchAllRows, listResource } from '@/api/resource'
import { downloadCsv, toCsv } from '@/utils/csv'
import { friendlyError } from '@/utils/errors'
import { formatArea, formatDate, formatNumber } from '@/utils/format'
import EmptyState from './common/EmptyState.vue'
import ErrorState from './common/ErrorState.vue'
import LoadingState from './common/LoadingState.vue'
import FilterBar from './FilterBar.vue'

interface Props {
  /** Konfigurasi tabel dari modul API (`src/api/*.ts`). */
  config: ListConfig
  /** Filter tetap tambahan (mis. parent `sk_rehab_das`). */
  baseFilters?: ListFilter[]
  /** Bila diisi, tiap baris jadi tautan ke route ini. */
  rowRoute?: (row: Record<string, unknown>) => RouteLocationRaw
  /** Sembunyikan tombol ekspor (mis. tabel bantu). */
  hideExport?: boolean
  /** Judul opsional di atas tabel. */
  title?: string
}

const props = defineProps<Props>()
const emit = defineEmits<{ 'row-click': [row: Record<string, unknown>] }>()
const slots = useSlots()
const hasRowActions = computed(() => Boolean(slots['row-actions']))

const resource = listResource(props.config)

const columns = computed(() => props.config.columns)
const rows = computed<Array<Record<string, unknown>>>(
  () => (resource.data as Array<Record<string, unknown>> | null) ?? [],
)
const loading = computed(() => resource.list.loading as boolean)
const error = computed(() => resource.list.error as unknown)
const fetched = computed(() => resource.list.fetched as boolean)

/** Ukuran track CSS grid mengikuti lebar kolom (default `minmax(0,1fr)`). */
const gridColumns = computed(() => {
  const tracks = props.config.columns.map((column) => column.width ?? 'minmax(0,1fr)')
  // Track ekstra untuk slot `row-actions` (aksi per baris).
  if (hasRowActions.value) tracks.push('auto')
  return tracks
})

function parseOrderBy(orderBy?: string): { field: string; dir: 'asc' | 'desc' } {
  const fallback = props.config.columns[0]?.key ?? ''
  if (!orderBy) return { field: fallback, dir: 'asc' }
  const [field, dir] = orderBy.trim().split(/\s+/)
  return { field: field || fallback, dir: dir === 'desc' ? 'desc' : 'asc' }
}

const initial = parseOrderBy(props.config.orderBy)
const sortField = ref(initial.field)
const sortDir = ref<'asc' | 'desc'>(initial.dir)
/** Sort aktif — dipakai juga oleh ekspor CSV (Task 6) agar konsisten. */
const currentOrderBy = ref(`${initial.field} ${initial.dir}`)

function directionFor(key: string): 'asc' | 'desc' | null {
  return sortField.value === key ? sortDir.value : null
}

function toggleSort(key: string) {
  if (sortField.value === key) {
    sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortField.value = key
    sortDir.value = 'asc'
  }
  applySort()
}

/**
 * frappe-ui `onSuccess` **menyambung** halaman saat `start > 0`
 * (`originalData.concat(data)`), jadi `next()`/`previous()` bawaan menumpuk
 * semua baris yang pernah dimuat. Kita ambil satu halaman saja dengan
 * mengosongkan buffer (`setData([])`) sebelum fetch, sehingga tabel benar-benar
 * terpaginasi server-side.
 */
const paging = ref(false)

async function fetchPage(start: number) {
  paging.value = true
  resource.update({ start: Math.max(0, start) })
  resource.setData([])
  try {
    await resource.list.fetch()
  } finally {
    paging.value = false
  }
}

function applySort() {
  currentOrderBy.value = `${sortField.value} ${sortDir.value}`
  resource.update({ orderBy: currentOrderBy.value })
  void fetchPage(0)
}

function formatCell(column: TableColumn, row: Record<string, unknown>): string {
  const value = row[column.key]
  if (value === null || value === undefined || value === '') return '—'
  switch (column.format) {
    case 'number':
      return formatNumber(Number(value))
    case 'date':
      return formatDate(String(value))
    case 'area':
      return formatArea(Number(value))
    default:
      return String(value)
  }
}

/** Muat ulang halaman yang sedang aktif (bukan `resource.reload()`, yang
 *  untuk `start > 0` justru menarik ulang dari offset 0). */
function reload() {
  void fetchPage(resource.start as number)
}

function goPrevious() {
  void fetchPage((resource.start as number) - (resource.pageLength as number))
}

function goNext() {
  void fetchPage((resource.start as number) + (resource.pageLength as number))
}

// --- Pencarian, filter, dan ekspor -----------------------------------------

const search = ref('')
const filterValues = ref<Record<string, string>>({})

/** Filter dropdown terpilih → tuple `[field, '=', value]`. */
const selectFilters = computed<ListFilter[]>(() =>
  Object.entries(filterValues.value)
    .filter(([, value]) => value !== '')
    .map(([field, value]) => [field, '=', value]),
)

/** Filter final = filter config + filter parent (baseFilters) + dropdown. */
const activeFilters = computed<ListFilter[]>(() => [
  ...(props.config.filters ?? []),
  ...(props.baseFilters ?? []),
  ...selectFilters.value,
])

/** Kotak cari → `or_filters` `like` pada `config.searchFields`. */
const activeOrFilters = computed<ListFilter[]>(() => {
  const needle = search.value.trim()
  if (!needle) return []
  return (props.config.searchFields ?? []).map((field) => [field, 'like', `%${needle}%`])
})

function applyFilters() {
  resource.update({
    filters: activeFilters.value,
    orFilters: activeOrFilters.value,
  })
  void fetchPage(0)
}

let searchTimer: ReturnType<typeof setTimeout> | undefined

function onSearch(value: string) {
  search.value = value
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => applyFilters(), 300)
}

function onFilterValues(value: Record<string, string>) {
  filterValues.value = value
  applyFilters()
}

function doctypeSlug(): string {
  return props.config.doctype.trim().toLowerCase().replace(/\s+/g, '-')
}

const exportError = ref<string | null>(null)

async function exportCsv() {
  exportError.value = null
  try {
    const rows = await fetchAllRows(props.config, {
      filters: activeFilters.value,
      orFilters: activeOrFilters.value,
      orderBy: currentOrderBy.value,
    })
    downloadCsv(`${doctypeSlug()}.csv`, toCsv(rows, props.config.columns))
  } catch (err) {
    exportError.value = friendlyError(err, 'Gagal mengekspor CSV')
  }
}

onBeforeUnmount(() => {
  if (searchTimer) clearTimeout(searchTimer)
})

// Konfigurasi berganti (mis. pindah tab di halaman detail) → resource, halaman,
// dan filter di-reset agar tabel tab baru tidak mewarisi state tab lama.
watch(
  () => props.config,
  (next) => {
    const nextOrder = parseOrderBy(next.orderBy)
    sortField.value = nextOrder.field
    sortDir.value = nextOrder.dir
    currentOrderBy.value = `${nextOrder.field} ${nextOrder.dir}`
    search.value = ''
    filterValues.value = {}
    resource.update({
      doctype: next.doctype,
      fields: next.fields,
      orderBy: currentOrderBy.value,
      pageLength: next.pageLength ?? 20,
      // Sertakan filter config baru + baseFilters (mis. parent SK).
      filters: activeFilters.value,
      orFilters: [],
    })
    void fetchPage(0)
  },
)

onMounted(() => {
  resource.update({
    filters: activeFilters.value,
    orFilters: activeOrFilters.value,
  })
  void fetchPage(0)
})

defineExpose({ resource, reload })

</script>

<template>
  <section class="space-y-3">
    <header v-if="title || $slots.actions" class="flex items-center justify-between gap-2">
      <h2 v-if="title" class="text-base font-semibold text-gray-900">{{ title }}</h2>
      <div class="ml-auto flex items-center gap-2">
        <slot name="actions" />
      </div>
    </header>

    <FilterBar
      :model-value="filterValues"
      :search="search"
      :selects="props.config.selects"
      :show-export="!props.hideExport"
      @update:search="onSearch"
      @update:model-value="onFilterValues"
      @export="exportCsv"
    />

    <List :columns="gridColumns" divider="full">
      <ListHeader>
        <template v-for="column in columns" :key="column.key">
          <ListHeaderCellSort
            v-if="column.sortable"
            :direction="directionFor(column.key)"
            :align="column.align"
            @click="toggleSort(column.key)"
          >
            {{ column.label }}
          </ListHeaderCellSort>
          <ListHeaderCell v-else>{{ column.label }}</ListHeaderCell>
        </template>
        <ListHeaderCell v-if="hasRowActions" />
      </ListHeader>

      <ListRows :items="rows">
        <template #default="{ item }">
          <ListRow
            :route="rowRoute ? rowRoute(item) : undefined"
            @click="emit('row-click', item)"
          >
            <ListCell
              v-for="column in columns"
              :key="column.key"
              :class="column.align === 'end' ? 'justify-end' : undefined"
            >
              <slot :name="`cell-${column.key}`" :row="item" :value="item[column.key]">
                <span class="truncate">{{ formatCell(column, item) }}</span>
              </slot>
            </ListCell>
            <ListCell v-if="hasRowActions" class="justify-end gap-1">
              <slot name="row-actions" :row="item" />
            </ListCell>
          </ListRow>
        </template>
      </ListRows>
    </List>

    <ErrorState v-if="error" :message="friendlyError(error)" @retry="reload" />
    <LoadingState v-else-if="(loading && !fetched) || paging" />
    <EmptyState v-else-if="fetched && !rows.length" />
    <p v-if="exportError" class="text-sm text-red-600">{{ exportError }}</p>

    <footer
      v-if="rows.length"
      class="flex items-center justify-between gap-2 pt-1 text-sm text-gray-600"
    >
      <span>Menampilkan {{ resource.start + 1 }}–{{ resource.start + rows.length }}</span>
      <div class="flex gap-2">
        <button
          type="button"
          class="rounded-md border border-gray-300 px-3 py-1.5 font-medium text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          :disabled="!resource.hasPreviousPage"
          @click="goPrevious"
        >
          Sebelumnya
        </button>
        <button
          type="button"
          class="rounded-md border border-gray-300 px-3 py-1.5 font-medium text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          :disabled="!resource.hasNextPage"
          @click="goNext"
        >
          Berikutnya
        </button>
      </div>
    </footer>
  </section>
</template>
