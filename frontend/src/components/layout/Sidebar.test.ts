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
    expect(mountSidebar().text()).toContain('WebGIS Pertanian')
  })

  it('hanya menampilkan WebGIS untuk Konsultan', () => {
    const store = useSessionStore()
    store.roles = ['Konsultan']
    const wrapper = mountSidebar()
    expect(wrapper.text()).toContain('WebGIS')
    expect(wrapper.text()).not.toContain('Dashboard')
    expect(wrapper.text()).not.toContain('SK IPPKH')
  })

  it('Master Admin pun tetap hanya melihat WebGIS', () => {
    const store = useSessionStore()
    store.roles = ['Master Admin']
    const text = mountSidebar().text()
    expect(text).toContain('WebGIS')
    expect(text).not.toContain('Ticketing')
  })
})
