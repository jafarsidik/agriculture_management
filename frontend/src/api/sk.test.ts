import { describe, it, expect, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  listResource: vi.fn(() => ({ update: vi.fn(), reload: vi.fn(async () => []) })),
  fetchAllRows: vi.fn(async (): Promise<Array<Record<string, unknown>>> => [
    { name: 'B1', bbox: [99, -3, 100, -2] },
    { name: 'B2', bbox: [100, -2.5, 101, -1] },
  ]),
  docResource: vi.fn(),
}))

vi.mock('./resource', () => ({
  listResource: mocks.listResource,
  fetchAllRows: mocks.fetchAllRows,
  docResource: mocks.docResource,
}))

import {
  SK_IPPKH_LIST,
  SK_REHAB_LIST,
  blokList,
  petakList,
  tanamanList,
  kegiatanList,
  searchSkList,
  skExtent,
  skSelectOptions,
  distinctValues,
  skNamesMatching,
  blokPelaksanaOptions,
} from './sk'

describe('api/sk', () => {
  it('SK IPPKH punya kolom & orderBy', () => {
    expect(SK_IPPKH_LIST.doctype).toBe('SK IPPKH')
    expect(SK_IPPKH_LIST.orderBy).toBe('tanggal_sk desc')
  })
  it('SK Rehab DAS punya filter status', () => {
    expect(SK_REHAB_LIST.doctype).toBe('SK Rehab DAS')
    expect(SK_REHAB_LIST.selects?.[0].field).toBe('status')
  })

  it('blokList memfilter parent SK', () => {
    expect(blokList('SK-RKP-2026-001').filters).toEqual([['sk_rehab_das', '=', 'SK-RKP-2026-001']])
  })

  it('blokList menyertakan bbox untuk derivasi extent peta', () => {
    expect(blokList('SK-RKP-2026-001').fields).toContain('bbox')
  })

  it('petakList memfilter blok berawalan SK', () => {
    expect(petakList('SK-RKP-2026-001').filters).toEqual([['blok', 'like', 'SK-RKP-2026-001%']])
  })

  it('kegiatanList memfilter parent SK', () => {
    expect(kegiatanList('SK-RKP-2026-002').filters).toEqual([
      ['sk_rehab_das', '=', 'SK-RKP-2026-002'],
    ])
  })

  it('tanamanList SELALU memfilter sk_rehab_das', () => {
    const cfg = tanamanList('SK-RKP-2026-001', { blok: 'SK-RKP-2026-001-BLK-001' })
    expect(cfg.filters).toEqual([
      ['sk_rehab_das', '=', 'SK-RKP-2026-001'],
      ['blok', '=', 'SK-RKP-2026-001-BLK-001'],
    ])
  })
})

describe('api/sk peta', () => {
  it('searchSkList memakai konfigurasi SK Rehab DAS', () => {
    const resource = searchSkList()
    expect(resource).toHaveProperty('update')
    expect(mocks.listResource).toHaveBeenCalledWith(SK_REHAB_LIST)
  })

  it('skExtent menggabungkan bbox semua blok', async () => {
    expect(await skExtent('SK-1')).toEqual([99, -3, 101, -1])
    expect(mocks.fetchAllRows).toHaveBeenCalledWith(
      expect.objectContaining({ doctype: 'Blok', filters: [['sk_rehab_das', '=', 'SK-1']] }),
      expect.objectContaining({ orFilters: [] }),
    )
  })

  it('skExtent null bila SK tidak punya blok', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([])
    expect(await skExtent('SK-2')).toBeNull()
  })

  it('skExtent mengabaikan baris tanpa bbox', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([
      { name: 'B1', bbox: [99, -3, 100, -2] },
      { name: 'B2' },
      { name: 'B3', bbox: null },
    ])
    expect(await skExtent('SK-3')).toEqual([99, -3, 100, -2])
  })
})

describe('api/sk opsi select', () => {
  it('skSelectOptions memetakan name → label nomor_sk', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([
      { name: 'SK-RKP-2026-001', nomor_sk: 'SK-RKP-2026-001' },
      { name: 'SK-RKP-2026-002', nomor_sk: 'SK-RKP-2026-002' },
    ])
    const options = await skSelectOptions()
    expect(options).toEqual([
      { value: 'SK-RKP-2026-001', label: 'SK-RKP-2026-001' },
      { value: 'SK-RKP-2026-002', label: 'SK-RKP-2026-002' },
    ])
    expect(mocks.fetchAllRows).toHaveBeenCalledWith(
      expect.objectContaining({ doctype: 'SK Rehab DAS' }),
      expect.objectContaining({ orderBy: 'nomor_sk asc' }),
    )
  })

  it('skSelectOptions memakai name bila nomor_sk kosong', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([{ name: 'SK-X' }])
    expect(await skSelectOptions()).toEqual([{ value: 'SK-X', label: 'SK-X' }])
  })
})

describe('api/sk filter wilayah', () => {
  const rows = [
    { name: 'a', provinsi: 'Aceh', kabupaten: 'Pidie', kecamatan: 'Kec A', desa: 'Desa A', nama_das: 'DAS Krueng', sub_das: 'Sub Krueng Hulu' },
    { name: 'b', provinsi: 'Aceh', kabupaten: 'Bireuen', kecamatan: 'Kec B', desa: 'Desa B', nama_das: 'DAS Krueng', sub_das: 'Sub Krueng Hilir' },
    { name: 'c', provinsi: '', kabupaten: 'Bireuen', kecamatan: '', desa: '', nama_das: 'DAS Barito', sub_das: '' },
  ]

  it('distinctValues mengembalikan nilai unik terurut dan mengabaikan kosong', () => {
    expect(distinctValues(rows, 'provinsi')).toEqual(['Aceh'])
    expect(distinctValues(rows, 'kabupaten')).toEqual(['Bireuen', 'Pidie'])
    expect(distinctValues(rows, 'kecamatan')).toEqual(['Kec A', 'Kec B'])
    expect(distinctValues(rows, 'desa')).toEqual(['Desa A', 'Desa B'])
    expect(distinctValues(rows, 'nama_das')).toEqual(['DAS Barito', 'DAS Krueng'])
    expect(distinctValues(rows, 'sub_das')).toEqual(['Sub Krueng Hilir', 'Sub Krueng Hulu'])
  })

  it('skNamesMatching memakai filter dan mengembalikan nama SK', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([{ name: 'SK-1' }, { name: 'SK-2' }])
    const names = await skNamesMatching([['provinsi', '=', 'Aceh']])
    expect(names).toEqual(['SK-1', 'SK-2'])
    expect(mocks.fetchAllRows).toHaveBeenCalledWith(
      SK_REHAB_LIST,
      expect.objectContaining({ filters: [['provinsi', '=', 'Aceh']] }),
    )
  })

  it('skNamesMatching tanpa filter tidak memanggil API', async () => {
    mocks.fetchAllRows.mockClear()
    expect(await skNamesMatching([])).toEqual([])
    expect(mocks.fetchAllRows).not.toHaveBeenCalled()
  })

  it('blokPelaksanaOptions mengembalikan nilai unik terurut tanpa kosong', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([
      { name: 'B1', pelaksana: 'PT B' },
      { name: 'B2', pelaksana: 'PT A' },
      { name: 'B3', pelaksana: 'PT A' },
      { name: 'B4', pelaksana: '' },
    ])
    expect(await blokPelaksanaOptions()).toEqual([
      { value: 'PT A', label: 'PT A' },
      { value: 'PT B', label: 'PT B' },
    ])
    expect(mocks.fetchAllRows).toHaveBeenCalledWith(
      expect.objectContaining({ doctype: 'Blok' }),
      expect.anything(),
    )
  })
})