import type { ListConfig } from './types'
import { apiMethod } from './transport'
import {
  deleteResource,
  insertResource,
  methodResource,
  setValueResource,
} from './resource'

/** Tabel Surveyor. */
export const SURVEYOR_LIST: ListConfig = {
  doctype: 'Surveyor',
  fields: ['name', 'nama', 'user', 'status', 'device_id'],
  columns: [
    { key: 'nama', label: 'Nama', sortable: true },
    { key: 'user', label: 'User', sortable: true, width: '140px' },
    { key: 'status', label: 'Status', sortable: true, width: '120px' },
    { key: 'device_id', label: 'Device', width: '150px' },
  ],
  orderBy: 'nama asc',
  searchFields: ['nama', 'user', 'device_id'],
  selects: [
    {
      field: 'status',
      label: 'Status',
      options: [
        { value: 'Aktif', label: 'Aktif' },
        { value: 'Libur', label: 'Libur' },
      ],
    },
  ],
}

/** Tabel Device (perangkat surveyor). */
export const DEVICE_LIST: ListConfig = {
  doctype: 'Device',
  fields: ['name', 'device_id', 'surveyor', 'status', 'info'],
  columns: [
    { key: 'device_id', label: 'Device', sortable: true, width: '160px' },
    { key: 'surveyor', label: 'Surveyor', sortable: true, width: '130px' },
    { key: 'status', label: 'Status', sortable: true, width: '130px' },
    { key: 'info', label: 'Info' },
  ],
  orderBy: 'device_id asc',
  searchFields: ['device_id', 'surveyor', 'info'],
  selects: [
    {
      field: 'status',
      label: 'Status',
      options: [
        { value: 'approved', label: 'Disetujui' },
        { value: 'blocked', label: 'Diblokir' },
        { value: 'pending', label: 'Menunggu' },
      ],
    },
  ],
}

/** Tabel Penugasan surveyor ke SK Rehab DAS. */
export const PENUGASAN_LIST: ListConfig = {
  doctype: 'Penugasan',
  fields: ['name', 'surveyor', 'sk_rehab_das', 'wilayah', 'periode', 'status'],
  columns: [
    { key: 'surveyor', label: 'Surveyor', sortable: true, width: '150px' },
    { key: 'sk_rehab_das', label: 'SK', sortable: true },
    { key: 'wilayah', label: 'Wilayah' },
    { key: 'periode', label: 'Periode', width: '130px' },
    { key: 'status', label: 'Status', sortable: true, width: '120px' },
  ],
  orderBy: 'name asc',
  searchFields: ['surveyor', 'sk_rehab_das', 'wilayah'],
  selects: [
    {
      field: 'status',
      label: 'Status',
      options: [
        { value: 'Berjalan', label: 'Berjalan' },
        { value: 'Selesai', label: 'Selesai' },
      ],
    },
  ],
}

/** Resource insert Penugasan; `.submit(values)`. */
export function insertPenugasan(): ReturnType<typeof insertResource> {
  return insertResource('Penugasan')
}

/** Resource ubah Penugasan; `.submit({ name, ...values })`. */
export function updatePenugasan(): ReturnType<typeof setValueResource> {
  return setValueResource('Penugasan')
}

/** Resource hapus Penugasan; `.submit(name)`. */
export function deletePenugasan(): ReturnType<typeof deleteResource> {
  return deleteResource('Penugasan')
}

export type DeviceAction = 'setujui' | 'blokir'

/**
 * Resource method kustom untuk memutuskan perangkat surveyor.
 * `submit({ device_id, aksi, catatan })`.
 */
export function decideDevice(
  deviceId: string,
  aksi: DeviceAction,
  catatan?: string,
): ReturnType<typeof methodResource> {
  return methodResource(apiMethod('surveyor', 'decide_device'), () => ({
    device_id: deviceId,
    aksi,
    catatan,
  }))
}