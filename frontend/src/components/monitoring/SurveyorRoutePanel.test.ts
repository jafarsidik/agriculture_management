import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import SurveyorRoutePanel from './SurveyorRoutePanel.vue'
import type { SurveyorDailyCoverage, SurveyorRoute, SurveyorSession } from '@/api/monitoring'

const route: SurveyorRoute = {
  surveyor: 'SRV-001',
  nama: 'Andi',
  tanggal: '2026-11-20',
  geojson: { type: 'FeatureCollection', features: [] },
  ringkasan: {
    jarak_km: 12.4,
    durasi_menit: 215,
    jumlah_titik: 86,
    mulai: '2026-11-20 07:30:00',
    selesai: '2026-11-20 11:45:00',
  },
}

const session: SurveyorSession = {
  name: 'SES-1',
  surveyor: 'SRV-001',
  tanggal: '2026-11-20',
  mulai: '2026-11-20 07:30:00',
  selesai: '2026-11-20 11:45:00',
  durasi_menit: 255,
  jarak_km: 7.1,
  jumlah_titik: 48,
  status: 'Selesai',
}

const coverage: SurveyorDailyCoverage[] = [
  { tanggal: '2026-11-19', sesi: 0, jarak_km: 0, durasi_menit: 0, jumlah_titik: 0 },
  { tanggal: '2026-11-20', sesi: 1, jarak_km: 7.1, durasi_menit: 255, jumlah_titik: 48 },
]

const baseProps = {
  surveyorName: 'SRV-001',
  tanggal: '2026-11-20',
  route,
  sessions: [session],
  coverage,
  routeLoading: false,
  routeError: null,
  sessionsLoading: false,
  sessionsError: null,
}

const stubs = {
  DatePicker: {
    name: 'DatePicker',
    props: ['modelValue'],
    emits: ['update:modelValue'],
    template: '<button data-date @click="$emit(\'update:modelValue\', \'2026-11-19\')">date</button>',
  },
}

describe('monitoring/SurveyorRoutePanel', () => {
  it('menampilkan empty state saat belum ada surveyor', () => {
    const w = mount(SurveyorRoutePanel, { props: { ...baseProps, surveyorName: null }, global: { stubs } })
    expect(w.text()).toContain('Pilih surveyor')
  })

  it('menampilkan ringkasan, sesi, dan cakupan', () => {
    const w = mount(SurveyorRoutePanel, { props: baseProps, global: { stubs } })
    expect(w.text()).toContain('12,4 km')
    expect(w.text()).toContain('3j 35m')
    expect(w.text()).toContain('86')
    expect(w.text()).toContain('07:30')
    expect(w.text()).toContain('20-11-2026')
    expect(w.text()).toContain('Selesai')
  })

  it('meneruskan perubahan tanggal', async () => {
    const w = mount(SurveyorRoutePanel, { props: baseProps, global: { stubs } })
    await w.get('[data-date]').trigger('click')
    expect(w.emitted('update:tanggal')).toEqual([['2026-11-19']])
  })

  it('menampilkan loading, error, dan retry per bagian', async () => {
    const w = mount(SurveyorRoutePanel, {
      props: { ...baseProps, routeError: 'Rute gagal', sessionsError: 'Sesi gagal' },
      global: { stubs },
    })
    expect(w.text()).toContain('Rute gagal')
    expect(w.text()).toContain('Sesi gagal')
    const retry = w.findAll('button').filter((b) => b.text() === 'Coba lagi')
    expect(retry.length).toBeGreaterThanOrEqual(2)
    await retry[0].trigger('click')
    expect(w.emitted('retryRoute')).toBeTruthy()
  })

  it('tidak menawarkan kontrol mulai/akhiri sesi', () => {
    const w = mount(SurveyorRoutePanel, { props: baseProps, global: { stubs } })
    expect(w.text()).not.toMatch(/mulai sesi|akhiri sesi/i)
  })
})
