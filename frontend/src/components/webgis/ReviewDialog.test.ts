import { describe, it, expect, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const mocks = vi.hoisted(() => ({ reviewValidation: vi.fn() }))
vi.mock('@/api/gis', async (orig) => ({
  ...(await orig<typeof import('@/api/gis')>()),
  reviewValidation: mocks.reviewValidation,
}))

import ReviewDialog from './ReviewDialog.vue'

const stubs = {
  Dialog: {
    props: ['modelValue', 'title'],
    template: '<div><slot /><slot name="actions" /></div>',
  },
  Button: { props: ['label'], template: '<button>{{ label }}</button>' },
}

const mountDialog = (over = {}) =>
  mount(ReviewDialog, {
    props: {
      modelValue: true,
      target: { doctype: 'Plant Geotag', name: 'T-1' },
      defaultDecision: 'setujui',
      ...over,
    },
    global: { stubs },
  })

describe('webgis/ReviewDialog', () => {
  it('mengirim keputusan + catatan dan menutup saat sukses', async () => {
    mocks.reviewValidation.mockResolvedValue({
      doctype: 'Plant Geotag',
      name: 'T-1',
      status_validasi: 'Disetujui',
    })
    const w = mountDialog()
    await w.get('textarea').setValue('sesuai lapangan')
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()

    expect(mocks.reviewValidation).toHaveBeenCalledWith(
      'Plant Geotag',
      'T-1',
      'setujui',
      'sesuai lapangan',
    )
    expect(w.emitted('done')?.[0]?.[0]).toMatchObject({ status_validasi: 'Disetujui' })
    expect(w.emitted('update:modelValue')?.at(-1)).toEqual([false])
  })

  it('tidak mengirim tanpa keputusan', async () => {
    const w = mountDialog({ defaultDecision: null })
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()
    expect(mocks.reviewValidation).not.toHaveBeenCalled()
    expect(w.text()).toContain('Pilih keputusan')
  })

  it('error server mempertahankan dialog terbuka', async () => {
    mocks.reviewValidation.mockRejectedValue(new Error('Gagal menyimpan'))
    const w = mountDialog()
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Gagal menyimpan')
    expect(w.emitted('update:modelValue')).toBeUndefined()
  })
})