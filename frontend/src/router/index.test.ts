import { describe, it, expect, beforeEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('@/api/auth', () => ({
  fetchSession: vi.fn(),
}))

import { fetchSession } from '@/api/auth'
import { createAppRouter } from './index'

const mockedFetchSession = vi.mocked(fetchSession)

describe('router', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    mockedFetchSession.mockReset()
  })

  it('hanya route peta yang terdaftar (tanpa dashboard/SK IPPKH)', () => {
    const router = createAppRouter()
    const names = router.getRoutes().map((route) => route.name).filter(Boolean)
    expect(names).toEqual(expect.arrayContaining(['login', 'share-public', 'webgis']))
    expect(names).not.toContain('dashboard')
    expect(names).not.toContain('sk-ippkh')
    expect(names).not.toContain('sk-rehab')
    expect(names).not.toContain('ticketing')
  })

  it('root redirect ke webgis', async () => {
    mockedFetchSession.mockResolvedValue({
      user: 'admin',
      full_name: 'Admin',
      roles: ['Admin'],
    })
    const router = createAppRouter()
    await router.push('/')
    expect(router.currentRoute.value.name).toBe('webgis')
  })

  it('route publik dapat diakses guest', async () => {
    const router = createAppRouter()
    await router.push('/share/abc')
    expect(router.currentRoute.value.name).toBe('share-public')
    expect(mockedFetchSession).not.toHaveBeenCalled()
  })

  it('sesi gagal → redirect login', async () => {
    mockedFetchSession.mockRejectedValue(new Error('tidak ada sesi'))
    const router = createAppRouter()
    await router.push('/webgis')
    expect(router.currentRoute.value.fullPath).toMatch(/^\/login/)
    expect(mockedFetchSession).toHaveBeenCalledTimes(1)
  })

  it('sesi berhasil → webgis dapat diakses', async () => {
    mockedFetchSession.mockResolvedValue({
      user: 'admin',
      full_name: 'Admin',
      roles: ['Admin'],
    })
    const router = createAppRouter()
    await router.push('/webgis')
    expect(router.currentRoute.value.name).toBe('webgis')
  })
})