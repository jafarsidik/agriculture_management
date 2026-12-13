import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import FilterBar from './FilterBar.vue'

const stubs = {
  TextInput: {
    props: ['modelValue', 'placeholder', 'debounce'],
    template:
      '<input data-input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
  },
  Select: {
    props: ['modelValue', 'options'],
    template:
      '<select data-select :value="modelValue" @change="$emit(\'update:modelValue\', $event.target.value)"><option v-for="o in options" :key="o.value" :value="o.value">{{ o.label }}</option></select>',
  },
}

describe('components/FilterBar', () => {
  it('memancarkan update:search dari kotak cari', async () => {
    const w = mount(FilterBar, { props: { modelValue: {} }, global: { stubs } })
    await w.get('input').setValue('hutan')
    expect(w.emitted('update:search')?.at(-1)).toEqual(['hutan'])
  })

  it('memancarkan update:modelValue dari select', async () => {
    const w = mount(FilterBar, {
      props: {
        modelValue: {},
        selects: [{ field: 'status', label: 'Status', options: [{ value: 'Aktif', label: 'Aktif' }] }],
      },
      global: { stubs },
    })
    await w.get('select').setValue('Aktif')
    expect(w.emitted('update:modelValue')?.at(-1)).toEqual([{ status: 'Aktif' }])
  })

  it('memancarkan export saat tombol ekspor diklik', async () => {
    const w = mount(FilterBar, { props: { modelValue: {}, showExport: true }, global: { stubs } })
    const btn = w.findAll('button').find((b) => b.text().includes('Ekspor'))
    await btn!.trigger('click')
    expect(w.emitted('export')).toHaveLength(1)
  })
})
