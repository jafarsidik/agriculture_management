import { defineStore } from 'pinia'
import { fetchSession } from '@/api/auth'
import { can } from '@/api/roles'
import type { Session } from '@/api/types'

export const useSessionStore = defineStore('session', {
  state: () => ({
    user: '' as string,
    fullName: '' as string,
    roles: [] as string[],
    loading: false,
    loaded: false,
    error: null as string | null,
  }),

  getters: {
    isGuest: (state) => !state.user,
    capabilities: (state) => ({
      canWrite: can(state.roles, 'canWrite'),
      canReview: can(state.roles, 'canReview'),
      canAdmin: can(state.roles, 'canAdmin'),
    }),
  },

  actions: {
    apply(session: Session) {
      this.user = session.user
      this.fullName = session.full_name
      this.roles = session.roles
      this.loaded = true
      this.error = null
    },

    async load(force = false) {
      if (this.loaded && !force) return
      this.loading = true
      this.error = null
      try {
        const session = await fetchSession()
        this.apply(session)
      } catch (error) {
        this.error = error instanceof Error ? error.message : 'Gagal memuat sesi'
        this.user = ''
        this.fullName = ''
        this.roles = []
        this.loaded = true
      } finally {
        this.loading = false
      }
    },

    reset() {
      this.user = ''
      this.fullName = ''
      this.roles = []
      this.loading = false
      this.loaded = false
      this.error = null
    },
  },
})
