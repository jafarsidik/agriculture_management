import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import FeaturePanel from './FeaturePanel.vue'
import type { FeatureDetail } from '@/api/gis'

const mountPanel = (detail: FeatureDetail | null) =>
  mount(FeaturePanel, { props: { detail, loading: false, error: null } })

describe('webgis/FeaturePanel', () => {
  it('menampilkan field agregat yang dikenal', () => {
    const w = mountPanel({
      name: 'PLOT-9',
      doctype: 'Farm Plot',
      farm: 'FARM-1',
      area: 42,
      plant_count: 120,
    })
    expect(w.text()).toContain('Jumlah tanaman')
    expect(w.text()).toContain('120')
  })

  it('jatuh ke field mentah bila agregat tidak tersedia', () => {
    const w = mountPanel({ name: 'PLOT-9', doctype: 'Farm Plot', plot_code: 'PLOT-09' })
    expect(w.text()).toContain('PLOT-09')
    expect(w.text()).toContain('plot_code')
  })

  it('tidak merender objek/array mentah sebagai teks', () => {
    const w = mountPanel({
      name: 'PLOT-9',
      doctype: 'Farm Plot',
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
        detail: { name: 'PG-1', doctype: 'Plant Geotag' },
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
        detail: { name: 'PG-1', doctype: 'Plant Geotag' },
        loading: false,
        error: null,
      },
    })
    expect(readonly.text()).not.toContain('Setujui')
  })

  it('memakai doctype seleksi bila detail tidak membawanya', () => {
    const w = mount(FeaturePanel, {
      props: {
        detail: { name: 'PG-1', status_validasi: 'Perlu Review' },
        loading: false,
        error: null,
        canReview: true,
        target: { layer: 'plant_geotag', name: 'PG-1', doctype: 'Plant Geotag' },
      },
    })
    expect(w.findAll('button').some((b) => b.text() === 'Setujui')).toBe(true)
    expect(w.findAll('button').some((b) => b.text() === 'Tolak')).toBe(true)
  })
})