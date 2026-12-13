import { describe, it, expect } from 'vitest'
import { ENTITAS_LIST } from './entity'

describe('api/entity', () => {
  it('konfigurasi list Entitas Perusahaan lengkap', () => {
    expect(ENTITAS_LIST.doctype).toBe('Entitas Perusahaan')
    expect(ENTITAS_LIST.columns.map((c) => c.key)).toEqual(['nama', 'kode', 'alamat'])
    expect(ENTITAS_LIST.searchFields).toContain('nama')
  })
})
