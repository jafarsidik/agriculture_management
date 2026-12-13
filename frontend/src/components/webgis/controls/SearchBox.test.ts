import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const mocks = vi.hoisted(() => {
  const update = vi.fn()
  const reload = vi.fn(async () => [
    { name: 'SK-1', nomor_sk: 'SK-1', nama_das: 'DAS Barito' },
  ])
  return {
    update,
    reload,
    searchSkList: vi.fn(() => ({ update, reload })),
  }
})

vi.mock('@/api/sk', () => ({ searchSkList: mocks.searchSkList }))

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
        ['nomor_sk', 'like', '%Barito%'],
        ['nama_das', 'like', '%Barito%'],
      ],
    })
    expect(w.findAll('[data-sk-result]').length).toBe(1)

    await w.get('[data-sk-result]').trigger('click')
    expect(w.emitted('select')?.at(-1)?.[0]).toMatchObject({
      name: 'SK-1',
      nama_das: 'DAS Barito',
    })
  })

  it('tidak mencari untuk kueri terlalu pendek', async () => {
    const w = mount(SearchBox, { props: { modelValue: '' }, global: { stubs } })
    await w.get('input').setValue('B')
    await flushPromises()
    expect(mocks.reload).not.toHaveBeenCalled()
    expect(w.findAll('[data-sk-result]').length).toBe(0)
  })

  it('memancarkan update:modelValue saat mengetik', async () => {
    const w = mount(SearchBox, { props: { modelValue: '' }, global: { stubs } })
    await w.get('input').setValue('Bar')
    expect(w.emitted('update:modelValue')?.at(-1)).toEqual(['Bar'])
  })
})