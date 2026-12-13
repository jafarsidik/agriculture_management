import { describe, it, expect, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  methodResource: vi.fn(),
}))
vi.mock('./resource', () => ({ methodResource: mocks.methodResource }))

import { getProgress, getOverview } from './dashboard'

describe('api/dashboard', () => {
  it('getProgress memanggil dashboard.get_progress dengan sk_rehab_das', async () => {
    const submit = vi.fn(async () => ({
      doughnut: { p0: 1, p1: 2, p2: 0, sisa_kewajiban: 10, serah_terima: 0 },
      s_curve: { periode: ['2026-06-30'], rencana: [10], realisasi: [4] },
      ringkasan: {
        luas_kewajiban: 100,
        jumlah_blok: 8,
        jumlah_petak: 5,
        jumlah_tanaman: 3,
        jumlah_kegiatan: 2,
      },
    }))
    mocks.methodResource.mockReturnValue({ submit })

    const data = await getProgress('SK-RKP-2026-001')

    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.dashboard.get_progress',
    )
    expect(submit).toHaveBeenCalledWith({ sk_rehab_das: 'SK-RKP-2026-001' })
    expect(data.ringkasan.jumlah_blok).toBe(8)
  })

  it('getOverview memanggil dashboard.get_overview tanpa parameter', async () => {
    const submit = vi.fn(async () => ({
      ringkasan: { jumlah_sk: 4 },
      doughnut: {},
      s_curve: { periode: [], rencana: [], realisasi: [] },
      sk: [],
    }))
    mocks.methodResource.mockReturnValue({ submit })

    const data = await getOverview()

    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.dashboard.get_overview',
    )
    expect(submit).toHaveBeenCalledWith()
    expect(data.ringkasan.jumlah_sk).toBe(4)
  })
})