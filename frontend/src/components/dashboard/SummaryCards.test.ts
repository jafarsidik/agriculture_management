import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'

vi.mock('frappe-ui/charts', () => ({
  NumberCard: {
    name: 'NumberCard',
    props: ['title', 'value', 'suffix', 'format', 'progress'],
    template:
      '<div data-card><span class="title">{{ title }}</span><span class="value">{{ value }}</span><span class="suffix">{{ suffix }}</span></div>',
  },
}))

import SummaryCards from './SummaryCards.vue'

describe('dashboard/SummaryCards', () => {
  it('merender satu kartu per item dan meneruskan format/progress', () => {
    const format = (value: number) => `${value}!`
    const w = mount(SummaryCards, {
      props: {
        cards: [
          { key: 'luas', title: 'Luas Kewajiban', value: 12.5, suffix: 'ha', format },
          { key: 'blok', title: 'Jumlah Blok', value: 8 },
          { key: 'realisasi', title: 'Realisasi', value: 70, suffix: '%', progress: { value: 70 } },
        ],
      },
    })

    expect(w.findAll('[data-card]')).toHaveLength(3)
    expect(w.text()).toContain('Luas Kewajiban')
    expect(w.text()).toContain('12.5')
    expect(w.text()).toContain('ha')
    const cards = w.findAllComponents({ name: 'NumberCard' })
    expect(cards[0].props('format')).toBe(format)
    expect(cards[2].props('progress')).toEqual({ value: 70 })
  })
})