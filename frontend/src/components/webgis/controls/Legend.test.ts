import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import Legend from './Legend.vue'

const items = [
  { label: 'Baik', color: '#16a34a' },
  { label: 'Mati', color: '#dc2626' },
]

describe('webgis/Legend', () => {
  it('tanpa selectable tetap daftar biasa tanpa tombol', () => {
    const w = mount(Legend, { props: { items } })
    expect(w.findAll('button')).toHaveLength(0)
  })

  it('selectable memancarkan label dan menandai yang aktif', async () => {
    const w = mount(Legend, { props: { items, selectable: true, activeLabel: 'Baik' } })
    const buttons = w.findAll('button')
    expect(buttons).toHaveLength(2)
    expect(buttons[0].attributes('aria-pressed')).toBe('true')
    await buttons[1].trigger('click')
    expect(w.emitted('select')?.[0]).toEqual(['Mati'])
  })
})