import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { reactive } from 'vue'
import type { ListConfig } from '@/api/types'

const ALL = Array.from({ length: 40 }, (_, i) => ({
  name: `n${i}`,
  nama: `N${i}`,
  kode: 'X',
}))

const resource = reactive({
  data: [] as Array<Record<string, unknown>>,
  originalData: [] as unknown[],
  hasNextPage: false,
  hasPreviousPage: false,
  start: 0,
  pageLength: 20,
  update: vi.fn((options: Record<string, unknown>) => Object.assign(resource, options)),
  setData: vi.fn((next: unknown) => {
    const page = (next as Array<Record<string, unknown>>) ?? []
    resource.originalData = page
    resource.data = page
  }),
  reload: vi.fn(),
  next: vi.fn(),
  previous: vi.fn(),
  list: {
    loading: false,
    error: null as string | null,
    fetched: true,
    // Meniru satu halaman server-side: satu fetch = satu halaman saja.
    fetch: vi.fn(async () => {
      const start = resource.start as number
      const length = resource.pageLength as number
      resource.hasPreviousPage = start > 0
      resource.hasNextPage = start + length < ALL.length
      resource.setData(ALL.slice(start, start + length))
    }),
  },
})

vi.mock('@/api/resource', () => ({
  listResource: vi.fn(() => resource),
  fetchAllRows: vi.fn(async () => []),
}))

vi.mock('@/utils/csv', () => ({
  toCsv: vi.fn(() => 'x'),
  downloadCsv: vi.fn(),
}))

import { fetchAllRows } from '@/api/resource'
import { downloadCsv } from '@/utils/csv'
import DataTable from './DataTable.vue'

const config: ListConfig = {
  doctype: 'Entitas Perusahaan',
  fields: ['name', 'nama', 'kode'],
  columns: [
    { key: 'nama', label: 'Nama', sortable: true },
    { key: 'kode', label: 'Kode' },
  ],
  orderBy: 'nama asc',
  searchFields: ['nama'],
}

const listStubs = {
  List: { template: '<div><slot /></div>' },
  ListHeader: { template: '<div><slot /></div>' },
  ListHeaderCellSort: {
    props: ['direction'],
    template: '<button class="sort" @click="$emit(\'click\')"><slot /></button>',
  },
  ListRows: {
    props: ['items'],
    template: '<div><slot v-for="(item, i) in items" :item="item" :index="i" /></div>',
  },
  ListRow: { template: '<div><slot /></div>' },
  ListCell: { template: '<div><slot /></div>' },
  FilterBar: {
    name: 'FilterBar',
    props: ['modelValue', 'search', 'selects', 'showExport'],
    emits: ['update:search', 'update:modelValue', 'export'],
    template: '<div />',
  },
}

function mountTable() {
  return mount(DataTable, { props: { config }, global: { stubs: listStubs } })
}

describe('components/DataTable', () => {
  beforeEach(() => {
    resource.data = []
    resource.originalData = []
    resource.list.loading = false
    resource.list.error = null
    resource.list.fetched = true
    resource.hasNextPage = false
    resource.hasPreviousPage = false
    resource.start = 0
    vi.clearAllMocks()
  })

  it('menampilkan label kolom dari config', () => {
    const w = mountTable()
    expect(w.text()).toContain('Nama')
    expect(w.text()).toContain('Kode')
  })

  it('menampilkan baris data', () => {
    resource.data = [{ name: 'A', nama: 'PT Hutan', kode: 'HLN' }]
    const w = mountTable()
    expect(w.text()).toContain('PT Hutan')
    expect(w.text()).toContain('HLN')
  })

  it('state kosong saat fetched & tanpa baris', async () => {
    const w = mountTable()
    await flushPromises()
    // onMounted sempat mengisi satu halaman; kosongkan untuk menguji EmptyState.
    resource.setData([])
    resource.list.fetched = true
    await w.vm.$nextTick()
    expect(w.text()).toContain('Belum ada data')
  })

  it('state loading saat pengambilan pertama', () => {
    resource.list.loading = true
    resource.list.fetched = false
    const w = mountTable()
    expect(w.find('[role="status"]').exists()).toBe(true)
  })

  it('state error + retry memuat ulang', async () => {
    resource.list.error = 'gagal'
    const w = mountTable()
    expect(w.text()).toContain('gagal')
    const retry = w.findAll('button').find((b) => b.text().includes('Coba lagi'))!
    await retry.trigger('click')
    await flushPromises()
    expect(resource.update).toHaveBeenCalledWith(expect.objectContaining({ start: 0 }))
    expect(resource.list.fetch).toHaveBeenCalled()
  })

  it('klik header sortable mengubah orderBy dan reset ke halaman 0', async () => {
    const w = mountTable()
    await w.get('button.sort').trigger('click')
    await flushPromises()
    expect(resource.update).toHaveBeenCalledWith(
      expect.objectContaining({ orderBy: expect.stringContaining('nama') }),
    )
    expect(resource.update).toHaveBeenCalledWith(expect.objectContaining({ start: 0 }))
    expect(resource.list.fetch).toHaveBeenCalled()
  })

  it('paginasi hanya menampilkan satu halaman (tidak menumpuk baris)', async () => {
    const w = mountTable()
    await flushPromises()
    // Halaman 1.
    expect(w.text()).toContain('N0')
    expect(w.text()).not.toContain('N20')

    const next = w.findAll('button').find((b) => b.text().includes('Berikutnya'))!
    await next.trigger('click')
    await flushPromises()

    // Halaman 2 saja: bukan gabungan halaman 1 + 2.
    expect(resource.start).toBe(20)
    expect(w.text()).toContain('N20')
    expect(w.text()).not.toContain('N0')
    expect(w.text()).toContain('Menampilkan 21–40')

    const prev = w.findAll('button').find((b) => b.text().includes('Sebelumnya'))!
    await prev.trigger('click')
    await flushPromises()
    expect(resource.start).toBe(0)
    expect(w.text()).toContain('N0')
    expect(w.text()).not.toContain('N20')
  })

  it('mengirim filter + pencarian ke resource dan reset halaman', async () => {
    const w = mountTable()
    await w.findComponent({ name: 'FilterBar' }).vm.$emit('update:search', 'hutan')
    await new Promise((resolve) => setTimeout(resolve, 350))
    expect(resource.update).toHaveBeenCalledWith(
      expect.objectContaining({ orFilters: [['nama', 'like', '%hutan%']] }),
    )
    expect(resource.update).toHaveBeenCalledWith(expect.objectContaining({ start: 0 }))
    expect(resource.list.fetch).toHaveBeenCalled()
  })

  it('ekspor memakai filter/sort aktif', async () => {
    const w = mountTable()
    await w.findComponent({ name: 'FilterBar' }).vm.$emit('export')
    await flushPromises()
    expect(fetchAllRows).toHaveBeenCalledWith(
      config,
      expect.objectContaining({ orderBy: 'nama asc' }),
    )
    expect(downloadCsv).toHaveBeenCalled()
  })

  it('slot cell-<key> menimpa render sel default', () => {
    resource.data = [{ name: 'A', nama: 'PT Hutan', kode: 'HLN' }]
    resource.list.fetched = true
    const w = mount(DataTable, {
      props: { config },
      global: { stubs: listStubs },
      slots: { 'cell-kode': '<b class="custom-cell" />' },
    })
    expect(w.find('.custom-cell').exists()).toBe(true)
  })
})
