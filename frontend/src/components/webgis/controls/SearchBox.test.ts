import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const mocks = vi.hoisted(() => {
  const update = vi.fn()
  const reload = vi.fn(async () => [
    { name: 'FARM-1', farm_name: 'Kebun Barito', farm_code: 'FARM-1' },
  ])
  return {
    update,
    reload,
    searchFarm: vi.fn(() => ({ update, reload })),
  }
})

vi.mock('@/api/farm', () => ({ searchFarm: mocks.searchFarm }))

import SearchBox from './SearchBox.vue'

const stubs = {
  TextInput: {
    props: ['modelValue'],
    template:
      '<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
  },
}

describe('webgis/controls/SearchBox', () => {
  beforeEach(() => {
    mocks.update.mockClear()
    mocks.reload.mockClear()
  })

  it('mencari setelah 2 karakter dan memancarkan select', async () => {
    const w = mount(SearchBox, { props: { modelValue: '' }, global: { stubs } })
    await w.get('input').setValue('Barito')
    await flushPromises()

    expect(mocks.update).toHaveBeenCalledWith({
      orFilters: [
        ['farm_name', 'like', '%Barito%'],
        ['farm_code', 'like', '%Barito%'],
      ],
    })
    expect(w.findAll('[data-farm-result]').length).toBe(1)

    await w.get('[data-farm-result]').trigger('click')
    expect(w.emitted('select')?.at(-1)?.[0]).toMatchObject({
      name: 'FARM-1',
      farm_name: 'Kebun Barito',
    })
  })

  it('tidak mencari untuk kueri terlalu pendek', async () => {
    const w = mount(SearchBox, { props: { modelValue: '' }, global: { stubs } })
    await w.get('input').setValue('B')
    await flushPromises()
    expect(mocks.reload).not.toHaveBeenCalled()
    expect(w.findAll('[data-farm-result]').length).toBe(0)
  })

  it('memancarkan update:modelValue saat mengetik', async () => {
    const w = mount(SearchBox, { props: { modelValue: '' }, global: { stubs } })
    await w.get('input').setValue('Bar')
    expect(w.emitted('update:modelValue')?.at(-1)).toEqual(['Bar'])
  })
})