import { describe, it, expect } from 'vitest'
import { mount, RouterLinkStub } from '@vue/test-utils'
import SkProgressTable from './SkProgressTable.vue'

// Sengaja tidak urut: komponen harus mengurutkan capaian terendah lebih dulu.
const rows = [
  {
    name: 'SK-001',
    nomor_sk: 'SK-RKP-2026-001',
    nama_das: 'DAS A',
    provinsi: 'Kalimantan Selatan',
    status: 'Selesai',
    luas_kewajiban_ha: 800,
    target_tanaman: 40000,
    realisasi_tanaman: 40000,
    persen_realisasi: 100,
  },
  {
    name: 'SK-002',
    nomor_sk: 'SK-RKP-2026-002',
    nama_das: 'DAS B',
    provinsi: 'Kalimantan Timur',
    status: 'Sedang Berjalan',
    luas_kewajiban_ha: 1000,
    target_tanaman: 50000,
    realisasi_tanaman: 25000,
    persen_realisasi: 50,
  },
]

describe('dashboard/SkProgressTable', () => {
  it('mengurutkan capaian terendah lebih dulu dan menautkan ke dashboard SK', () => {
    const w = mount(SkProgressTable, {
      props: { rows },
      global: { stubs: { RouterLink: RouterLinkStub } },
    })

    const bodyRows = w.findAll('tbody tr')
    expect(bodyRows).toHaveLength(2)
    expect(bodyRows[0].text()).toContain('SK-RKP-2026-002')
    expect(bodyRows[0].text()).toContain('50%')
    expect(bodyRows[0].text()).toContain('1.000,0 ha')
    expect(bodyRows[1].text()).toContain('SK-RKP-2026-001')
    expect(bodyRows[1].text()).toContain('Selesai')
    expect(bodyRows[1].text()).toContain('800,0 ha')

    const link = w.findAllComponents(RouterLinkStub)[0]
    expect(link.props('to')).toEqual({
      name: 'sk-rehab-detail',
      params: { name: 'SK-002' },
      query: { tab: 'dashboard' },
    })
  })

  it('menampilkan empty state saat tidak ada baris', () => {
    const w = mount(SkProgressTable, { props: { rows: [] } })
    expect(w.text()).toContain('Belum ada SK')
  })
})
