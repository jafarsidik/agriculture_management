import { describe, it, expect, vi, beforeEach } from 'vitest'

// `vi.mock` di-hoist ke atas impor, jadi factory tidak boleh menutup binding
// yang dideklarasikan setelahnya — pakai `vi.hoisted`.
const mocks = vi.hoisted(() => ({
  createListResource: vi.fn((_options?: unknown) => ({ kind: 'list' })),
  createResource: vi.fn((_options?: unknown) => ({
    reload: vi.fn(async () => []),
    submit: vi.fn(),
  })),
}))

vi.mock('frappe-ui', () => ({
  createListResource: mocks.createListResource,
  createResource: mocks.createResource,
}))

import {
  listResource,
  fetchAllRows,
  insertResource,
  setValueResource,
  deleteResource,
} from './resource'
import type { ListConfig } from './types'

const config: ListConfig = {
  doctype: 'Entitas Perusahaan',
  fields: ['name', 'nama'],
  columns: [{ key: 'nama', label: 'Nama' }],
  orderBy: 'nama asc',
  filters: [['nama', 'like', '%PT%']],
  exportLimit: 500,
}

type ResourceOptions = { makeParams: (v: unknown) => unknown }

function lastCreateResourceOptions(): ResourceOptions {
  return mocks.createResource.mock.calls.at(-1)![0] as unknown as ResourceOptions
}

describe('api/resource', () => {
  beforeEach(() => {
    mocks.createListResource.mockClear()
    mocks.createResource.mockClear()
  })

  it('listResource meneruskan doctype/fields/filters/orderBy', () => {
    listResource(config)
    expect(mocks.createListResource).toHaveBeenCalledWith({
      doctype: 'Entitas Perusahaan',
      fields: ['name', 'nama'],
      filters: [['nama', 'like', '%PT%']],
      orderBy: 'nama asc',
      pageLength: undefined,
      cache: undefined,
    })
  })

  it('fetchAllRows memakai limit_page_length besar + filter/sort aktif', async () => {
    await fetchAllRows(config, {
      filters: [['status', '=', 'Aktif']],
      orFilters: [['nama', 'like', '%PT%']],
      orderBy: 'nama desc',
    })
    expect(mocks.createResource).toHaveBeenCalledWith({
      url: 'frappe.client.get_list',
      params: {
        doctype: 'Entitas Perusahaan',
        fields: ['name', 'nama'],
        filters: [['status', '=', 'Aktif']],
        or_filters: [['nama', 'like', '%PT%']],
        order_by: 'nama desc',
        limit_page_length: 500,
      },
    })
  })

  it('insertResource mengirim doc ber-doctype', () => {
    insertResource('Penugasan')
    const options = lastCreateResourceOptions()
    expect(options.makeParams({ surveyor: 'SRV-001' })).toEqual({
      doc: { doctype: 'Penugasan', surveyor: 'SRV-001' },
    })
  })

  it('setValueResource mengirim fieldname sebagai dict', () => {
    setValueResource('Device')
    const options = lastCreateResourceOptions()
    expect(options.makeParams({ name: 'AND-7f3a91', status: 'blocked' })).toEqual({
      doctype: 'Device',
      name: 'AND-7f3a91',
      fieldname: { status: 'blocked' },
    })
  })

  it('deleteResource mengirim name tunggal', () => {
    deleteResource('Penugasan')
    const options = lastCreateResourceOptions()
    expect(options.makeParams('TGS-001')).toEqual({ doctype: 'Penugasan', name: 'TGS-001' })
  })
})
