import { describe, it, expect } from 'vitest'
import {
  SURVEYOR_LIST,
  DEVICE_LIST,
  PENUGASAN_LIST,
  decideDevice,
  insertPenugasan,
  updatePenugasan,
  deletePenugasan,
} from './surveyor'

describe('api/surveyor', () => {
  it('konfigurasi surveyor & device', () => {
    expect(SURVEYOR_LIST.doctype).toBe('Surveyor')
    expect(DEVICE_LIST.doctype).toBe('Device')
    expect(DEVICE_LIST.selects?.[0].field).toBe('status')
  })
  it('decideDevice menunjuk endpoint kustom', () => {
    expect(decideDevice('AND-1', 'blokir').url).toBe('geotag_das.api.surveyor.decide_device')
  })

  it('konfigurasi daftar penugasan', () => {
    expect(PENUGASAN_LIST.doctype).toBe('Penugasan')
    expect(PENUGASAN_LIST.fields).toContain('farm')
    expect(PENUGASAN_LIST.fields).not.toContain('sk_rehab_das')
    expect(PENUGASAN_LIST.columns.map((c) => c.key)).toEqual([
      'surveyor',
      'farm',
      'wilayah',
      'periode',
      'status',
    ])
    expect(PENUGASAN_LIST.selects?.[0].field).toBe('status')
  })

  it('helper CRUD penugasan memakai endpoint standar', () => {
    expect(insertPenugasan().url).toBe('frappe.client.insert')
    expect(updatePenugasan().url).toBe('frappe.client.set_value')
    expect(deletePenugasan().url).toBe('frappe.client.delete')
  })
})