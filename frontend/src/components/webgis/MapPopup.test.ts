import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import MapPopup from './MapPopup.vue'

const target = { layer: 'plant_geotag' as const, name: 'PG-1', doctype: 'Plant Geotag' }
const detail = {
  name: 'PG-1',
  doctype: 'Plant Geotag',
  kondisi: 'Baik',
  status_validasi: 'Perlu Review',
  crop: 'Meranti',
}

const mountPopup = (over: Record<string, unknown> = {}) =>
  mount(MapPopup, {
    props: {
      target,
      detail,
      loading: false,
      error: null,
      anchor: { x: 10, y: 20 },
      canWrite: false,
      canReview: false,
      ...over,
    },
  })

describe('webgis/MapPopup', () => {
  it('menampilkan ringkasan tanpa aksi bila tanpa kapabilitas', () => {
    const w = mountPopup()
    expect(w.text()).toContain('PG-1')
    expect(w.text()).toContain('Baik')
    expect(w.text()).toContain('Perlu Review')
    expect(w.text()).not.toContain('Setujui')
    expect(w.find('[role="dialog"]').exists()).toBe(true)
  })

  it('menampilkan status memuat tanpa aksi', () => {
    const w = mountPopup({ detail: null, loading: true, canReview: true })
    expect(w.text()).toContain('Memuat detail')
    expect(w.text()).not.toContain('Setujui')
  })

  it('review hanya untuk Plant Geotag + canReview, dan memancarkan keputusan', async () => {
    const w = mountPopup({ canReview: true })
    const approve = w.findAll('button').find((b) => b.text() === 'Setujui')!
    await approve.trigger('click')
    expect(w.emitted('review')?.[0]).toEqual(['setujui'])
    const reject = w.findAll('button').find((b) => b.text() === 'Tolak')!
    await reject.trigger('click')
    expect(w.emitted('review')?.[1]).toEqual(['tolak'])
  })

  it('pindah waypoint hanya untuk Waypoint + canWrite', async () => {
    const w = mountPopup({
      target: { layer: 'waypoint', name: 'WP-1', doctype: 'Waypoint' },
      detail: { name: 'WP-1', doctype: 'Waypoint', tipe: 'Start', catatan: 'Patok awal' },
      canWrite: true,
      canReview: true,
    })
    expect(w.text()).toContain('Patok awal')
    await w.findAll('button').find((b) => b.text() === 'Pindahkan')!.trigger('click')
    expect(w.emitted('move-waypoint')).toHaveLength(1)
    expect(w.text()).not.toContain('Setujui')
  })

  it('menutup, memuat ulang, dan menampilkan error', async () => {
    const w = mountPopup({ detail: null, error: 'Server sibuk' })
    expect(w.text()).toContain('Server sibuk')
    await w.get('[aria-label="Tutup detail"]').trigger('click')
    await w.findAll('button').find((b) => b.text() === 'Coba lagi')!.trigger('click')
    expect(w.emitted('close')).toHaveLength(1)
    expect(w.emitted('retry')).toHaveLength(1)
  })
})