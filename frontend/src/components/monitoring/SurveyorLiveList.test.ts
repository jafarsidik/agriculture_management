import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import SurveyorLiveList from './SurveyorLiveList.vue'
import type { SurveyorLive } from '@/api/monitoring'

const live = (over: Partial<SurveyorLive> = {}): SurveyorLive => ({
  surveyor: 'SRV-001',
  nama: 'Andi Pratama',
  posisi: [114.6, -2.9],
  kecepatan: 12.4,
  status_online: true,
  waktu: '2026-11-20 09:05:07',
  ...over,
})

describe('monitoring/SurveyorLiveList', () => {
  it('mengurutkan online lebih dulu lalu nama', () => {
    const w = mount(SurveyorLiveList, {
      props: {
        items: [
          live({ surveyor: 'SRV-002', nama: 'Budi', status_online: false }),
          live({ surveyor: 'SRV-001', nama: 'Andi', status_online: true }),
        ],
        selected: null,
      },
    })
    const names = w.findAll('button[data-surveyor]').map((b) => b.text())
    expect(names[0]).toContain('Andi')
    expect(names[1]).toContain('Budi')
  })

  it('menampilkan kecepatan online dan Offline', () => {
    const w = mount(SurveyorLiveList, {
      props: {
        items: [
          live({ surveyor: 'SRV-001', kecepatan: 12.4, status_online: true }),
          live({ surveyor: 'SRV-002', nama: 'Budi', status_online: false }),
        ],
        selected: null,
      },
    })
    expect(w.text()).toContain('12,4 km/jam')
    expect(w.text()).toContain('Offline')
  })

  it('memilih baris dan menandai aria-pressed', async () => {
    const w = mount(SurveyorLiveList, {
      props: { items: [live()], selected: 'SRV-001' },
    })
    const button = w.get('button[data-surveyor]')
    expect(button.attributes('aria-pressed')).toBe('true')
    await button.trigger('click')
    expect(w.emitted('select')).toEqual([['SRV-001']])
  })

  it('mencari nama/kode dan menampilkan empty state', async () => {
    const w = mount(SurveyorLiveList, {
      props: {
        items: [live({ surveyor: 'SRV-001', nama: 'Andi' }), live({ surveyor: 'SRV-002', nama: 'Budi' })],
        selected: null,
      },
    })
    await w.get('input[type="search"]').setValue('budi')
    expect(w.findAll('button[data-surveyor]')).toHaveLength(1)
    await w.get('input[type="search"]').setValue('zzz')
    expect(w.text()).toContain('Tidak ada surveyor yang cocok')
  })

  it('menampilkan empty state saat daftar kosong', () => {
    const w = mount(SurveyorLiveList, { props: { items: [], selected: null } })
    expect(w.text()).toContain('Belum ada data surveyor')
  })
})
