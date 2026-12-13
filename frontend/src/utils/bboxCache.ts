import type { BboxTuple } from './geo'

/** Entri cache beserta waktu pembuatannya (untuk TTL). */
interface Entry<T> {
  value: T
  at: number
}

/**
 * Cache kecil dengan kapasitas terbatas (LRU) dan masa berlaku (TTL).
 * Dipakai untuk menahan hasil `get_features` per layer agar geser peta yang
 * berulang ke area sama tidak memicu permintaan baru.
 */
export class BboxCache<T> {
  private readonly entries = new Map<string, Entry<T>>()

  constructor(
    private readonly max = 60,
    private readonly ttlMs = 30_000,
  ) {}

  get size(): number {
    return this.entries.size
  }

  get(key: string): T | undefined {
    const entry = this.entries.get(key)
    if (!entry) return undefined
    if (Date.now() - entry.at > this.ttlMs) {
      this.entries.delete(key)
      return undefined
    }
    // Segarkan posisi agar ini benar-benar LRU (yang baru diakses di akhir).
    this.entries.delete(key)
    this.entries.set(key, entry)
    return entry.value
  }

  set(key: string, value: T): void {
    if (this.entries.has(key)) this.entries.delete(key)
    while (this.entries.size >= this.max) {
      const oldest = this.entries.keys().next().value
      if (oldest === undefined) break
      this.entries.delete(oldest)
    }
    this.entries.set(key, { value, at: Date.now() })
  }

  clear(): void {
    this.entries.clear()
  }
}

/** Kunci cache stabil untuk (layer, bbox dibulatkan, zoom, filter). */
export function bboxCacheKey(
  layer: string,
  bbox: BboxTuple,
  zoom: number,
  filters?: unknown,
): string {
  const rounded = bbox.map((n) => Number(n.toFixed(4)))
  return JSON.stringify([layer, rounded, zoom, filters ?? null])
}
