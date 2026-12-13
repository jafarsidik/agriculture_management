import { describe, it, expect, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'

const mocks = vi.hoisted(() => ({ createWaypoint: vi.fn(), updateWaypointPosition: vi.fn() }))
vi.mock('@/api/waypoint', () => ({
  createWaypoint: mocks.createWaypoint,
  updateWaypointPosition: mocks.updateWaypointPosition,
}))

import WaypointDialog from './WaypointDialog.vue'

const stubs = {
  Dialog: {
    props: ['modelValue', 'title'],
    template: '<div><slot /><slot name="actions" /></div>',
  },
  Button: {
    props: ['label', 'loading', 'disabled'],
    template: '<button :disabled="disabled">{{ label }}</button>',
  },
}

describe('webgis/WaypointDialog', () => {
  it('create mengirim kode/nama/tipe/posisi', async () => {
    mocks.createWaypoint.mockResolvedValue({ name: 'WP-UJI', posisi: [100, -2] })
    const w = mount(WaypointDialog, {
      props: { modelValue: true, mode: 'create', posisi: [100, -2] },
      global: { stubs },
    })
    await w.get('[data-testid="wp-kode"]').setValue('WP-UJI')
    await w.get('[data-testid="wp-nama"]').setValue('Titik Uji')
    await w.get('[data-testid="wp-tipe"]').setValue('Patok')
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()

    expect(mocks.createWaypoint).toHaveBeenCalledWith({
      kode: 'WP-UJI',
      nama: 'Titik Uji',
      tipe: 'Patok',
      posisi: [100, -2],
      catatan: '',
    })
    expect(w.emitted('done')?.[0]?.[0]).toMatchObject({ name: 'WP-UJI' })
  })

  it('move hanya mengirim posisi baru', async () => {
    mocks.updateWaypointPosition.mockResolvedValue({ name: 'WP-001', posisi: [100.5, -2.5] })
    const w = mount(WaypointDialog, {
      props: { modelValue: true, mode: 'move', posisi: [100.5, -2.5], name: 'WP-001' },
      global: { stubs },
    })
    expect(w.text()).toContain('WP-001')
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()
    expect(mocks.updateWaypointPosition).toHaveBeenCalledWith('WP-001', [100.5, -2.5])
  })

  it('menolak field wajib kosong dan posisi tidak valid', async () => {
    const w = mount(WaypointDialog, {
      props: { modelValue: true, mode: 'create', posisi: [100, -2] },
      global: { stubs },
    })
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()
    expect(mocks.createWaypoint).not.toHaveBeenCalled()
    expect(w.text()).toContain('Kode wajib diisi')

    await w.get('[data-testid="wp-kode"]').setValue('WP-X')
    await w.get('[data-testid="wp-nama"]').setValue('X')
    await w.get('[data-testid="wp-lng"]').setValue('300')
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Longitude')
  })

  it('mode pindah menampilkan posisi lama', () => {
    const w = mount(WaypointDialog, {
      props: {
        modelValue: true,
        mode: 'move',
        posisi: [100.5, -2.5],
        oldPosisi: [99.5, -1.5],
        name: 'WP-001',
      },
      global: { stubs },
    })
    expect(w.text()).toContain('Posisi lama')
    expect(w.text()).toContain('99.5')
    expect(w.text()).toContain('-1.5')
  })

  it('menandai input tidak valid dengan aria-invalid', async () => {
    const w = mount(WaypointDialog, {
      props: { modelValue: true, mode: 'create', posisi: [100, -2] },
      global: { stubs },
    })
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')
    await flushPromises()
    expect(w.get('[data-testid="wp-kode"]').attributes('aria-invalid')).toBe('true')
    expect(w.get('[data-testid="wp-nama"]').attributes('aria-invalid')).toBe('true')
  })

  it('Batal tidak bisa menutup dialog saat penyimpanan berjalan', async () => {
    let resolve!: (value: Record<string, unknown>) => void
    mocks.createWaypoint.mockReturnValueOnce(new Promise((r) => (resolve = r)))
    const w = mount(WaypointDialog, {
      props: { modelValue: true, mode: 'create', posisi: [100, -2] },
      global: { stubs },
    })
    await w.get('[data-testid="wp-kode"]').setValue('WP-UJI')
    await w.get('[data-testid="wp-nama"]').setValue('Titik Uji')
    await w.findAll('button').find((b) => b.text() === 'Simpan')!.trigger('click')

    const batal = w.findAll('button').find((b) => b.text() === 'Batal')!
    expect(batal.attributes('disabled')).toBeDefined()
    await batal.trigger('click')
    expect(w.emitted('update:modelValue')).toBeUndefined()

    resolve({ name: 'WP-UJI', posisi: [100, -2] })
    await flushPromises()
  })
})
