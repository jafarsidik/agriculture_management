import { describe, it, expect } from 'vitest'
import { friendlyError } from './errors'

describe('utils/errors', () => {
  it('menerjemahkan doctype yang tidak ada', () => {
    expect(friendlyError(new Error('frappe.client.get_list DoesNotExistError'))).toBe(
      'Data belum tersedia di server ini.',
    )
  })

  it('menerjemahkan endpoint kustom yang belum ada', () => {
    expect(friendlyError(new Error('geotag_das.api.gis.get_features ValidationError'))).toBe(
      'Fitur ini belum tersedia di server. Coba mode mock untuk melihat data contoh.',
    )
  })

  it('mempertahankan pesan biasa', () => {
    expect(friendlyError(new Error('Server sibuk'))).toBe('Server sibuk')
    expect(friendlyError('Jaringan terputus')).toBe('Jaringan terputus')
  })

  it('memakai fallback untuk masukan kosong', () => {
    expect(friendlyError(null, 'Gagal memuat.')).toBe('Gagal memuat.')
    expect(friendlyError(new Error(''), 'Gagal memuat.')).toBe('Gagal memuat.')
  })
})
