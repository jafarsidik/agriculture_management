import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import FeaturePanel from './FeaturePanel.vue'
import type { FeatureDetail } from '@/api/gis'

const mountPanel = (detail: FeatureDetail | null) =>
  mount(FeaturePanel, { props: { detail, loading: false, error: null } })

describe('webgis/FeaturePanel', () => {
  it('menampilkan field agregat yang dikenal', () => {
    const w = mountPanel({
      name: 'BLK-9',
      doctype: 'Blok',
      pemilik: 'Kelompok Tani A',
      luas_ha: 42,
      jumlah_tanaman: 120,
    })
    expect(w.text()).toContain('Kelompok Tani A')
    expect(w.text()).toContain('Jumlah tanaman')
  })

  it('jatuh ke field mentah bila agregat tidak tersedia', () => {
    const w = mountPanel({
      name: 'BLK-9',
      doctype: 'Blok',
      kode: 'BLK-09',
      pemilik: 'Kelompok Tani A',
    })
    expect(w.text()).toContain('BLK-09')
    expect(w.text()).toContain('kode')
  })

  it('tidak merender objek/array mentah sebagai teks', () => {
    const w = mountPanel({
      name: 'BLK-9',
      doctype: 'Blok',
      bbox: [99, -3, 100, -2],
      boundary: { type: 'Polygon', coordinates: [] },
      posisi: [100, -2],
      foto: [],
      catatan: 'Aman',
    })
    expect(w.text()).not.toContain('[object Object]')
    expect(w.text()).not.toContain('bbox')
    expect(w.text()).not.toContain('boundary')
    expect(w.text()).toContain('Aman')
  })

  it('menampilkan state kosong tanpa detail', () => {
    const w = mountPanel(null)
    expect(w.text()).toContain('Belum ada fitur dipilih')
  })

  it('menampilkan aksi review/pindah sesuai kapabilitas dan tipe', async () => {
    const review = mount(FeaturePanel, {
      props: {
        detail: { name: 'T-1', doctype: 'Tanaman' },
        loading: false,
        error: null,
        canReview: true,
      },
    })
    await review.findAll('button').find((b) => b.text() === 'Setujui')!.trigger('click')
    expect(review.emitted('review')?.[0]).toEqual(['setujui'])

    const move = mount(FeaturePanel, {
      props: {
        detail: { name: 'WP-1', doctype: 'Waypoint' },
        loading: false,
        error: null,
        canWrite: true,
      },
    })
    await move.findAll('button').find((b) => b.text() === 'Pindahkan')!.trigger('click')
    expect(move.emitted('move-waypoint')).toHaveLength(1)

    const readonly = mount(FeaturePanel, {
      props: {
        detail: { name: 'T-1', doctype: 'Tanaman' },
        loading: false,
        error: null,
      },
    })
    expect(readonly.text()).not.toContain('Setujui')
  })

  it('memakai doctype seleksi bila detail Tanaman tidak membawanya', () => {
    const w = mount(FeaturePanel, {
      props: {
        // Payload detail Tanaman sesuai kontrak: tanpa `doctype`.
        detail: { name: 'T-1', status_validasi: 'Perlu Review' },
        loading: false,
        error: null,
        canReview: true,
        target: { layer: 'tanaman', name: 'T-1', doctype: 'Tanaman' },
      },
    })
    expect(w.findAll('button').some((b) => b.text() === 'Setujui')).toBe(true)
    expect(w.findAll('button').some((b) => b.text() === 'Tolak')).toBe(true)
  })

  it('tidak menampilkan aksi bila detail dan seleksi sama-sama tanpa doctype', () => {
    const w = mount(FeaturePanel, {
      props: {
        detail: { name: 'T-1', status_validasi: 'Perlu Review' },
        loading: false,
        error: null,
        canReview: true,
      },
    })
    expect(w.findAll('button').some((b) => b.text() === 'Setujui')).toBe(false)
    expect(w.findAll('button').some((b) => b.text() === 'Tolak')).toBe(false)
  })
})
