import { createListResource, createResource } from 'frappe-ui'
import type { ListConfig, ListFilter } from './types'

type Resource = ReturnType<typeof createResource>

/** Filter + sort yang sedang aktif di sebuah tabel. */
export interface ListQuery {
  filters: ListFilter[]
  orFilters: ListFilter[]
  orderBy: string
}

/**
 * Resource list frappe-ui untuk sebuah `ListConfig`. Ini satu-satunya tempat
 * `createListResource` dipanggil; halaman tidak pernah menyentuhnya langsung.
 */
export function listResource(config: ListConfig): ReturnType<typeof createListResource> {
  return createListResource({
    doctype: config.doctype,
    fields: config.fields,
    filters: config.filters,
    orderBy: config.orderBy,
    pageLength: config.pageLength,
    cache: config.cache,
  })
}

/** Semua baris yang cocok (untuk ekspor CSV), tanpa pagination. */
export async function fetchAllRows(
  config: ListConfig,
  query: ListQuery,
): Promise<Array<Record<string, unknown>>> {
  const resource = createResource({
    url: 'frappe.client.get_list',
    params: {
      doctype: config.doctype,
      fields: config.fields,
      filters: query.filters,
      or_filters: query.orFilters,
      order_by: query.orderBy,
      limit_page_length: config.exportLimit ?? 100000,
    },
  })
  const rows = await resource.reload()
  return (rows as Array<Record<string, unknown>>) ?? []
}

/** Resource satu dokumen (`frappe.client.get`); ambil datanya via `.reload()`. */
export function docResource(doctype: string, name: string): Resource {
  return createResource({
    url: 'frappe.client.get',
    params: { doctype, name },
  })
}

/** Resource insert; `.submit(values)` mengirim `{doc:{doctype,...values}}`. */
export function insertResource(doctype: string): Resource {
  return createResource({
    url: 'frappe.client.insert',
    makeParams(values: Record<string, unknown>) {
      return { doc: { doctype, ...values } }
    },
  })
}

/** Resource set_value; `.submit({name, ...values})` mengirim `fieldname` (dict). */
export function setValueResource(doctype: string): Resource {
  return createResource({
    url: 'frappe.client.set_value',
    makeParams({ name, ...values }: Record<string, unknown>) {
      return { doctype, name, fieldname: values }
    },
  })
}

/** Resource delete; `.submit(name)`. */
export function deleteResource(doctype: string): Resource {
  return createResource({
    url: 'frappe.client.delete',
    makeParams(name: string) {
      return { doctype, name }
    },
  })
}

/** Resource untuk method kustom `url`; `.submit(params)`. */
export function methodResource(
  url: string,
  makeParams?: (params: unknown) => unknown,
): Resource {
  return createResource(makeParams ? { url, makeParams } : { url })
}
