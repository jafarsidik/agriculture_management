import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'

const mocks = vi.hoisted(() => ({ methodResource: vi.fn() }))
vi.mock('./resource', () => ({ methodResource: mocks.methodResource }))

import { getSurveyorLive, getSurveyorRoute, getSurveyorSessions } from './monitoring'

describe('api/monitoring resources', () => {
  beforeEach(() => mocks.methodResource.mockClear())

  it('getSurveyorLive menunjuk endpoint live', () => {
    const resource = { submit: vi.fn() }
    mocks.methodResource.mockReturnValue(resource)
    expect(getSurveyorLive()).toBe(resource)
    expect(mocks.methodResource).toHaveBeenCalledWith('geotag_das.api.gis.get_surveyor_live')
  })

  it('getSurveyorRoute mengirim surveyor dan tanggal', () => {
    mocks.methodResource.mockReturnValue({ submit: vi.fn() })
    getSurveyorRoute('SRV-001', '2026-11-20')
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.gis.get_surveyor_route',
      expect.any(Function),
    )
    const makeParams = mocks.methodResource.mock.calls[0][1] as () => unknown
    expect(makeParams()).toEqual({ surveyor: 'SRV-001', tanggal: '2026-11-20' })
  })

  it('getSurveyorSessions mengirim rentang', () => {
    mocks.methodResource.mockReturnValue({ submit: vi.fn() })
    getSurveyorSessions({ surveyor: 'SRV-002', dari: '2026-11-14', sampai: '2026-11-20' })
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.gis.get_surveyor_sessions',
      expect.any(Function),
    )
    const makeParams = mocks.methodResource.mock.calls[0][1] as () => unknown
    expect(makeParams()).toEqual({
      surveyor: 'SRV-002',
      dari: '2026-11-14',
      sampai: '2026-11-20',
    })
  })
})

import { subscribeSurveyorLive, SURVEYOR_LIVE_EVENT } from './monitoring'

function fakeSocket() {
  const handlers = new Map<string, Array<(...args: unknown[]) => void>>()
  return {
    handlers,
    on: vi.fn((event: string, fn: (...args: unknown[]) => void) => {
      const list = handlers.get(event) ?? []
      list.push(fn)
      handlers.set(event, list)
    }),
    off: vi.fn((event: string, fn?: (...args: unknown[]) => void) => {
      if (!fn) return handlers.delete(event)
      const list = (handlers.get(event) ?? []).filter((item) => item !== fn)
      handlers.set(event, list)
    }),
    disconnect: vi.fn(),
    emit(event: string, payload?: unknown) {
      for (const fn of handlers.get(event) ?? []) fn(payload)
    },
  }
}

const live = (over: Partial<import('./monitoring').SurveyorLive> = {}) => ({
  surveyor: 'SRV-001',
  nama: 'Andi',
  posisi: [114.6, -2.9] as [number, number],
  kecepatan: 5,
  status_online: true,
  waktu: '2026-11-20 09:00:00',
  ...over,
})

describe('api/monitoring live feed', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('live: polling awal, socket connect, event merge, disconnect, stop', async () => {
    const socket = fakeSocket()
    const fetcher = vi.fn(async () => [live()])
    const onSnapshot = vi.fn()
    const onStatus = vi.fn()
    const sub = subscribeSurveyorLive(
      { onSnapshot, onStatus },
      { mode: 'live', socketFactory: () => socket, fetcher, pollIntervalMs: 1000 },
    )

    expect(onStatus).toHaveBeenLastCalledWith('polling')
    await vi.advanceTimersByTimeAsync(0)
    expect(onSnapshot).toHaveBeenLastCalledWith([live()])

    socket.emit('connect')
    expect(onStatus).toHaveBeenLastCalledWith('connected')

    socket.emit(SURVEYOR_LIVE_EVENT, live({ surveyor: 'SRV-002', nama: 'Budi' }))
    expect(onSnapshot).toHaveBeenLastCalledWith([
      live(),
      live({ surveyor: 'SRV-002', nama: 'Budi' }),
    ])

    socket.emit('disconnect')
    expect(onStatus).toHaveBeenLastCalledWith('polling')

    sub.stop()
    expect(socket.disconnect).toHaveBeenCalledTimes(1)
    const calls = fetcher.mock.calls.length
    await vi.advanceTimersByTimeAsync(5000)
    expect(fetcher).toHaveBeenCalledTimes(calls)
  })

  it('live: poll gagal → error, poll berikutnya → polling', async () => {
    const socket = fakeSocket()
    const fetcher = vi
      .fn()
      .mockRejectedValueOnce(new Error('putus'))
      .mockResolvedValueOnce([live()])
    const onStatus = vi.fn()
    const sub = subscribeSurveyorLive(
      { onSnapshot: vi.fn(), onStatus },
      { mode: 'live', socketFactory: () => socket, fetcher, pollIntervalMs: 1000 },
    )

    await vi.advanceTimersByTimeAsync(0)
    expect(onStatus).toHaveBeenLastCalledWith('error')
    await vi.advanceTimersByTimeAsync(1000)
    expect(onStatus).toHaveBeenLastCalledWith('polling')
    sub.stop()
  })

  it('mock: tick menggerakkan posisi dan berhenti saat stop', async () => {
    const socket = fakeSocket()
    const fetcher = vi.fn(async () => [live()])
    const onSnapshot = vi.fn()
    const sub = subscribeSurveyorLive(
      { onSnapshot, onStatus: vi.fn() },
      { mode: 'mock', socketFactory: () => socket, fetcher, mockIntervalMs: 1000 },
    )

    await vi.advanceTimersByTimeAsync(0)
    const first = onSnapshot.mock.calls.at(-1)?.[0] as Array<{ posisi: number[] }>
    await vi.advanceTimersByTimeAsync(1000)
    const second = onSnapshot.mock.calls.at(-1)?.[0] as Array<{ posisi: number[] }>
    expect(second[0].posisi).not.toEqual(first[0].posisi)

    sub.stop()
    const calls = onSnapshot.mock.calls.length
    await vi.advanceTimersByTimeAsync(5000)
    expect(onSnapshot).toHaveBeenCalledTimes(calls)
  })
})
