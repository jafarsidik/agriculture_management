import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'

vi.mock('frappe-ui/charts', () => ({
  LineChart: {
    name: 'LineChart',
    props: ['data', 'x', 'y', 'seriesConfig', 'title', 'yAxis'],
    template: '<div data-line />',
  },
}))

import ProgressSCurve from './ProgressSCurve.vue'

describe('dashboard/ProgressSCurve', () => {
  it('mengirim sumbu periode dan dua seri', () => {
    const w = mount(ProgressSCurve, {
      props: {
        sCurve: {
          periode: ['2026-06-30', '2026-12-31'],
          rencana: [100, 200],
          realisasi: [40, 90],
        },
      },
    })
    const chart = w.findComponent({ name: 'LineChart' })

    expect(chart.props('data')).toEqual([
      { periode: '2026-06-30', rencana: 100, realisasi: 40 },
      { periode: '2026-12-31', rencana: 200, realisasi: 90 },
    ])
    expect(chart.props('x')).toBe('periode')
    expect(chart.props('y')).toEqual(['rencana', 'realisasi'])
    expect(chart.props('seriesConfig')).toMatchObject({
      rencana: { label: 'Rencana', dashed: true },
      realisasi: { label: 'Realisasi' },
    })
    expect(w.find('[data-chart-frame]').classes()).toContain('h-72')
  })

  it('menampilkan empty state saat periode kosong', () => {
    const w = mount(ProgressSCurve, {
      props: { sCurve: { periode: [], rencana: [], realisasi: [] } },
    })
    expect(w.findComponent({ name: 'LineChart' }).exists()).toBe(false)
    expect(w.text()).toContain('Belum ada rencana progres')
  })
})