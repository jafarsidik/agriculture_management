import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import LoadingState from './LoadingState.vue'
import EmptyState from './EmptyState.vue'
import ErrorState from './ErrorState.vue'

describe('components/common states', () => {
  it('LoadingState menampilkan label', () => {
    const w = mount(LoadingState, { props: { label: 'Mengambil data…' } })
    expect(w.get('[role="status"]').text()).toContain('Mengambil data…')
  })

  it('EmptyState menampilkan judul & catatan', () => {
    const w = mount(EmptyState, { props: { title: 'Kosong', note: 'Ubah filter.' } })
    expect(w.text()).toContain('Kosong')
    expect(w.text()).toContain('Ubah filter.')
  })

  it('ErrorState menampilkan pesan dan memancarkan retry', async () => {
    const w = mount(ErrorState, { props: { message: 'Jaringan bermasalah' } })
    expect(w.text()).toContain('Jaringan bermasalah')
    await w.get('button').trigger('click')
    expect(w.emitted('retry')).toHaveLength(1)
  })
})
