import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { BboxCache, bboxCacheKey } from './bboxCache'

describe('utils/bboxCache', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  it('menyimpan dan mengambil nilai', () => {
    const cache = new BboxCache<number>()
    cache.set('a', 1)
    expect(cache.get('a')).toBe(1)
    expect(cache.get('b')).toBeUndefined()
  })

  it('mengusir entri tertua saat melebihi kapasitas', () => {
    const cache = new BboxCache<number>(2)
    cache.set('a', 1)
    cache.set('b', 2)
    cache.set('c', 3)
    expect(cache.get('a')).toBeUndefined()
    expect(cache.get('c')).toBe(3)
    expect(cache.size).toBe(2)
  })

  it('kedaluwarsa setelah TTL', () => {
    const cache = new BboxCache<number>(10, 1000)
    cache.set('a', 1)
    vi.advanceTimersByTime(1001)
    expect(cache.get('a')).toBeUndefined()
  })

  it('key stabil dan membedakan layer/zoom/filter', () => {
    expect(bboxCacheKey('tanaman', [99.1234, -3.5, 101.2, -2.1], 11)).toBe(
      bboxCacheKey('tanaman', [99.1234, -3.5, 101.2, -2.1], 11),
    )
    expect(bboxCacheKey('tanaman', [99, -3, 101, -2], 11)).not.toBe(
      bboxCacheKey('blok', [99, -3, 101, -2], 11),
    )
    expect(bboxCacheKey('tanaman', [99, -3, 101, -2], 11, [['kondisi', '=', 'Mati']])).not.toBe(
      bboxCacheKey('tanaman', [99, -3, 101, -2], 11),
    )
  })

  it('clear mengosongkan seluruh entri', () => {
    const cache = new BboxCache<number>()
    cache.set('a', 1)
    cache.set('b', 2)
    cache.clear()
    expect(cache.size).toBe(0)
    expect(cache.get('a')).toBeUndefined()
  })
})
