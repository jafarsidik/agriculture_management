import { describe, it, expect, vi } from 'vitest'

const mocks = vi.hoisted(() => ({ insertResource: vi.fn(), setValueResource: vi.fn() }))
vi.mock('./resource', () => ({
  insertResource: mocks.insertResource,
  setValueResource: mocks.setValueResource,
}))

import { createWaypoint, updateWaypointPosition, waypointPosition } from './waypoint'

describe('api/waypoint', () => {
  it('createWaypoint memetakan posisi ke longitude/latitude DocType', async () => {
    const submit = vi.fn(async (doc) => ({ ...doc, name: doc.name }))
    mocks.insertResource.mockReturnValue({ submit })
    const input = {
      kode: 'WP-UJI',
      nama: 'Uji',
      tipe: 'Patok',
      posisi: [100, -2] as [number, number],
      catatan: 'uji',
    }
    await createWaypoint(input)
    expect(mocks.insertResource).toHaveBeenCalledWith('Waypoint')
    expect(submit).toHaveBeenCalledWith({
      kode: 'WP-UJI',
      nama: 'Uji',
      tipe: 'Patok',
      catatan: 'uji',
      longitude: 100,
      latitude: -2,
      name: 'WP-UJI',
    })
    expect(submit.mock.calls[0][0]).not.toHaveProperty('posisi')
  })

  it('updateWaypointPosition memakai field longitude/latitude', async () => {
    const submit = vi.fn(async (payload) => payload)
    mocks.setValueResource.mockReturnValue({ submit })
    await updateWaypointPosition('WP-001', [100.5, -2.5])
    expect(mocks.setValueResource).toHaveBeenCalledWith('Waypoint')
    expect(submit).toHaveBeenCalledWith({
      name: 'WP-001',
      longitude: 100.5,
      latitude: -2.5,
    })
  })

  it('waypointPosition membaca longitude/latitude, lalu posisi, lalu fallback', () => {
    expect(waypointPosition({ longitude: 100.1, latitude: -2.1 })).toEqual([100.1, -2.1])
    expect(waypointPosition({ posisi: [100.2, -2.2] })).toEqual([100.2, -2.2])
    expect(waypointPosition({}, [100.3, -2.3])).toEqual([100.3, -2.3])
    expect(waypointPosition({ longitude: 'x', latitude: -2 })).toBeNull()
  })
})