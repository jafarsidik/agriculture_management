import { describe, it, expect, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Sidebar from './Sidebar.vue'
import { useSessionStore } from '@/stores/session'

const stubs = {
  RouterLink: { template: '<a><slot /></a>' },
}

function mountSidebar() {
  return mount(Sidebar, { global: { stubs } })
}

describe('layout/Sidebar', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('menampilkan merek aplikasi', () => {
    const store = useSessionStore()
    store.roles = ['Konsultan']
    expect(mountSidebar().text()).toContain('Geotag DAS')
  })

  it('hanya menampilkan menu yang boleh dilihat Konsultan', () => {
    const store = useSessionStore()
    store.roles = ['Konsultan']
    const wrapper = mountSidebar()
    expect(wrapper.text()).toContain('Dashboard')
    expect(wrapper.text()).not.toContain('Lisensi')
  })

  it('menampilkan menu operasional untuk Master Admin', () => {
    const store = useSessionStore()
    store.roles = ['Master Admin']
    const text = mountSidebar().text()
    expect(text).toContain('Ticketing')
    expect(text).toContain('Share WebGIS')
  })
})
