import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Topbar from './Topbar.vue'
import { useSessionStore } from '@/stores/session'

describe('layout/Topbar', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('meringkas daftar role panjang jadi peran utama + sisanya', () => {
    const store = useSessionStore()
    store.user = 'budi@example.com'
    store.fullName = 'Budi'
    store.roles = ['Report User', 'Admin', 'Script Manager', 'Surveyor']

    const w = mount(Topbar)

    expect(w.text()).toContain('Admin +1 lainnya')
    expect(w.text()).not.toContain('Report User')
    expect(w.text()).not.toContain('Script Manager')
  })

  it('menampilkan nama & peran pengguna', () => {
    const store = useSessionStore()
    store.fullName = 'Sari'
    store.roles = ['Surveyor']

    const w = mount(Topbar)

    expect(w.text()).toContain('Sari')
    expect(w.text()).toContain('Surveyor')
  })

  it('menyimpan seluruh role di tooltip', () => {
    const store = useSessionStore()
    store.roles = ['Admin', 'Report User']

    const w = mount(Topbar)

    expect(w.get('span[title]').attributes('title')).toBe('Admin, Report User')
  })
})
