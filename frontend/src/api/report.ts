import type { ListConfig } from './types'
import { apiMethod } from './transport'
import { insertResource, methodResource } from './resource'

/** Tipe berkas ekspor geospasial. */
export type ExportType = 'Shapefile' | 'File GDB' | 'GeoPDF'
/** Status siklus hidup job ekspor. */
export type ExportJobStatus = 'Menunggu' | 'Diproses' | 'Selesai' | 'Gagal'

export interface ExportJobInput {
  tipe: ExportType
  sk_rehab_das: string
  periode: string
}

export const EXPORT_TYPE_OPTIONS: { value: ExportType; label: string }[] = [
  { value: 'Shapefile', label: 'Shapefile' },
  { value: 'File GDB', label: 'File GDB' },
  { value: 'GeoPDF', label: 'GeoPDF' },
]

export const PERIODE_OPTIONS: { value: string; label: string }[] = [
  { value: 'Semester I 2026', label: 'Semester I 2026' },
  { value: 'Semester II 2026', label: 'Semester II 2026' },
]

/** Riwayat job ekspor (DocType nyata `Export Job`). */
export const EXPORT_JOB_LIST: ListConfig = {
  doctype: 'Export Job',
  fields: [
    'name',
    'sk_rehab_das',
    'periode',
    'tipe',
    'status',
    'progress',
    'total',
    'creation',
  ],
  columns: [
    { key: 'name', label: 'Job', sortable: true, width: '110px' },
    { key: 'sk_rehab_das', label: 'SK', sortable: true },
    { key: 'periode', label: 'Periode' },
    { key: 'tipe', label: 'Tipe', width: '120px' },
    { key: 'status', label: 'Status', sortable: true, width: '120px' },
    { key: 'progress', label: 'Progres', align: 'end', width: '100px' },
    { key: 'creation', label: 'Waktu', format: 'date', width: '150px' },
  ],
  orderBy: 'creation desc',
  searchFields: ['name', 'sk_rehab_das', 'periode', 'tipe', 'status'],
  selects: [
    {
      field: 'status',
      label: 'Status',
      options: ['Menunggu', 'Diproses', 'Selesai', 'Gagal'].map((value) => ({ value, label: value })),
    },
    { field: 'tipe', label: 'Tipe', options: EXPORT_TYPE_OPTIONS },
  ],
  pageLength: 20,
}

/**
 * Buat job ekspor lewat insert DocType (bekerja di mock & backend nyata).
 * `file_url` diisi backend/mock saat job selesai.
 */
export function createExport(input: ExportJobInput): Promise<unknown> {
  return insertResource('Export Job').submit({
    tipe: input.tipe,
    sk_rehab_das: input.sk_rehab_das,
    periode: input.periode,
    status: 'Menunggu',
    progress: 0,
    total: 4,
  }) as Promise<unknown>
}

/** Polling status job (mock; `report.export_status`). */
export function exportStatus(jobId: string): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('report', 'export_status'), () => ({ job_id: jobId }))
}