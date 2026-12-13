import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { setConfig } from 'frappe-ui'
import { handleMock } from './mock/server'

declare global {
  interface Window {
    user?: string
  }
}

describe('api/auth', () => {
  beforeEach(() => {
    vi.resetModules()
    delete window.user
  })

  afterEach(() => {
    setConfig('resourceFetcher', undefined)
    delete window.user
  })

  it('memakai user boot tanpa memanggil get_logged_user', async () => {
    window.user = 'Administrator'
    const fetcher = vi.fn((options: { url: string }) => {
      if (options.url === 'frappe.auth.get_logged_user') {
        throw new Error('tidak seharusnya memanggil get_logged_user')
      }
      return handleMock(options as never)
    })
    setConfig('resourceFetcher', fetcher as never)

    const { fetchSession } = await import('./auth')
    const session = await fetchSession()

    expect(session.user).toBe('Administrator')
    expect(session.roles).toContain('Master Admin')
    expect(fetcher).not.toHaveBeenCalledWith(
      expect.objectContaining({ url: 'frappe.auth.get_logged_user' }),
    )
  })

  it('fallback ke endpoint saat boot tidak ada', async () => {
    setConfig('resourceFetcher', handleMock as never)
    const { fetchSession } = await import('./auth')
    const session = await fetchSession()
    expect(session.user).toBe('Administrator')
    expect(session.roles.length).toBeGreaterThan(0)
  })

  it('menolak bila boot menyatakan Guest', async () => {
    window.user = 'Guest'
    setConfig('resourceFetcher', handleMock as never)
    const { fetchSession } = await import('./auth')
    await expect(fetchSession()).rejects.toThrow(/[Ss]esi/)
  })
})
