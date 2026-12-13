import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'

vi.mock('frappe-ui/charts', () => ({
  DonutChart: {
    name: 'DonutChart',
    props: ['data', 'category', 'value', 'colors', 'centerLabel', 'order', 'title', 'format'],
    template: '<div data-donut />',
  },
}))

import ProgressDonut from './ProgressDonut.vue'

const doughnut = { p0: 12, p1: 2, p2: 3, sisa_kewajiban: 100, serah_terima: 0 }

describe('dashboard/ProgressDonut', () => {
  it('mengirim komposisi kewajiban ke DonutChart', () => {
    const w = mount(ProgressDonut, { props: { doughnut } })
    const chart = w.findComponent({ name: 'DonutChart' })

    expect(chart.props('data')).toEqual([
      { kategori: 'Disetujui', jumlah: 12 },
      { kategori: 'Perlu Review', jumlah: 2 },
      { kategori: 'Ditolak', jumlah: 3 },
      { kategori: 'Sisa Kewajiban', jumlah: 100 },
    ])
    expect(chart.props('category')).toBe('kategori')
    expect(chart.props('value')).toBe('jumlah')
    expect(chart.props('centerLabel')).toBe('Kewajiban')
    expect(chart.props('order')).toBe('rows')
    expect(chart.props('colors')).toMatchObject({ Disetujui: '#16a34a' })
    // ChartContainer Frappe UI memakai `h-full`; tanpa tinggi eksplisit
    // doughnut kolaps. Frame harus memberi tinggi tetap.
    expect(w.find('[data-chart-frame]').classes()).toContain('h-72')
  })

  it('menampilkan empty state saat semua irisan nol', () => {
    const w = mount(ProgressDonut, {
      props: {
        doughnut: { p0: 0, p1: 0, p2: 0, sisa_kewajiban: 0, serah_terima: 0 },
      },
    })
    expect(w.findComponent({ name: 'DonutChart' }).exists()).toBe(false)
    expect(w.text()).toContain('Belum ada data kewajiban')
  })
})