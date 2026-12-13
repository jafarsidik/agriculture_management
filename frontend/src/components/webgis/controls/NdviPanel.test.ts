import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import NdviPanel from './NdviPanel.vue'

const stubs = {
  DatePicker: {
    props: ['modelValue', 'disabled', 'label'],
    template: '<input type="date" :disabled="disabled" :aria-label="label" />',
  },
}

describe('webgis/controls/NdviPanel', () => {
  it('menampilkan status belum tersedia dan alasan dependensi', () => {
    const w = mount(NdviPanel, { global: { stubs } })
    expect(w.text()).toContain('Belum tersedia')
    expect(w.text()).toContain('Sentinel-2')
  })

  it('menonaktifkan seluruh kontrol (tidak bisa dioperasikan)', () => {
    const w = mount(NdviPanel, { global: { stubs } })
    expect(w.findAll('input[type="date"]').every((i) => i.attributes('disabled') !== undefined)).toBe(
      true,
    )
    expect(w.get('[aria-label="Bandingkan NDVI (belum tersedia)"]').attributes('disabled')).toBeDefined()
  })

  it('tidak menampilkan nilai NDVI apa pun (tidak mengarang angka)', () => {
    const w = mount(NdviPanel, { global: { stubs } })
    expect(w.text()).toContain('Tidak ada nilai NDVI yang ditampilkan')
    // Tidak boleh ada token seperti "0.42" (nilai NDVI) di mana pun.
    expect(w.text()).not.toMatch(/\b0?\.\d{2}\b/)
  })

  it('memakai alasan kustom saat diberikan', () => {
    const w = mount(NdviPanel, { props: { reason: 'Butuh GDAL.' }, global: { stubs } })
    expect(w.text()).toContain('Butuh GDAL.')
  })
})
