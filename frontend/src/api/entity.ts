import type { ListConfig } from './types'

/** Tabel Entitas Perusahaan (read-only di Fase 2; CRUD bukan deliverable §10.2). */
export const ENTITAS_LIST: ListConfig = {
  doctype: 'Entitas Perusahaan',
  fields: ['name', 'nama', 'kode', 'alamat'],
  columns: [
    { key: 'nama', label: 'Nama', sortable: true },
    { key: 'kode', label: 'Kode', sortable: true, width: '120px' },
    { key: 'alamat', label: 'Alamat' },
  ],
  orderBy: 'nama asc',
  searchFields: ['nama', 'kode', 'alamat'],
}
