import { describe, it, expect, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  listResource: vi.fn(() => ({ update: vi.fn(), reload: vi.fn(async () => []) })),
  fetchAllRows: vi.fn(async (): Promise<Array<Record<string, unknown>>> => [
    { name: 'P1', bbox: [99, -3, 100, -2] },
    { name: 'P2', bbox: [100, -2.5, 101, -1] },
  ]),
}))

vi.mock('./resource', () => ({
  listResource: mocks.listResource,
  fetchAllRows: mocks.fetchAllRows,
  docResource: vi.fn(),
}))

import {
  FARM_LIST,
  searchFarm,
  farmExtent,
  farmRegionRows,
  distinctValues,
  farmNamesMatching,
  cropOptions,
} from './farm'

describe('api/farm', () => {
  it('FARM_LIST memakai doctype Farm', () => {
    expect(FARM_LIST.doctype).toBe('Farm')
    expect(FARM_LIST.orderBy).toBe('farm_name asc')
  })

  it('searchFarm memakai konfigurasi FARM_LIST', () => {
    const resource = searchFarm()
    expect(resource).toHaveProperty('update')
    expect(mocks.listResource).toHaveBeenCalledWith(FARM_LIST)
  })

  it('farmExtent menggabungkan bbox semua Farm Plot', async () => {
    expect(await farmExtent('FARM-1')).toEqual([99, -3, 101, -1])
    expect(mocks.fetchAllRows).toHaveBeenCalledWith(
      expect.objectContaining({ doctype: 'Farm Plot' }),
      expect.objectContaining({ filters: [['farm', '=', 'FARM-1']] }),
    )
  })

  it('farmExtent null bila Farm tidak punya plot', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([])
    expect(await farmExtent('FARM-2')).toBeNull()
  })

  it('farmExtent mengabaikan baris tanpa bbox', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([
      { name: 'P1', bbox: [99, -3, 100, -2] },
      { name: 'P2' },
      { name: 'P3', bbox: null },
    ])
    expect(await farmExtent('FARM-3')).toEqual([99, -3, 100, -2])
  })

  it('farmRegionRows memetakan field wilayah', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([
      { name: 'F1', province: 'Aceh', location: 'Pidie', status: 'Active' },
    ])
    expect(await farmRegionRows()).toEqual([
      { name: 'F1', province: 'Aceh', location: 'Pidie', status: 'Active' },
    ])
  })

  it('distinctValues unik, terurut, abaikan kosong', () => {
    const rows = [
      { name: 'a', province: 'Aceh', location: 'Pidie', status: 'Active' },
      { name: 'b', province: 'Aceh', location: 'Bireuen', status: 'Fallow' },
      { name: 'c', province: '', location: 'Bireuen', status: '' },
    ]
    expect(distinctValues(rows, 'province')).toEqual(['Aceh'])
    expect(distinctValues(rows, 'location')).toEqual(['Bireuen', 'Pidie'])
    expect(distinctValues(rows, 'status')).toEqual(['Active', 'Fallow'])
  })

  it('farmNamesMatching memakai filter dan mengembalikan nama Farm', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([{ name: 'F1' }, { name: 'F2' }])
    expect(await farmNamesMatching([['province', '=', 'Aceh']])).toEqual(['F1', 'F2'])
  })

  it('farmNamesMatching tanpa filter tidak memanggil API', async () => {
    mocks.fetchAllRows.mockClear()
    expect(await farmNamesMatching([])).toEqual([])
    expect(mocks.fetchAllRows).not.toHaveBeenCalled()
  })

  it('cropOptions memetakan crop_name', async () => {
    mocks.fetchAllRows.mockResolvedValueOnce([{ name: 'C1', crop_name: 'Meranti' }])
    expect(await cropOptions()).toEqual([{ value: 'C1', label: 'Meranti' }])
  })
})