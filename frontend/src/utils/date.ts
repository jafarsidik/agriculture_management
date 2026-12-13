const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/

const pad = (value: number): string => String(value).padStart(2, '0')

/** Tanggal hari ini (`YYYY-MM-DD`) menurut zona waktu lokal pengguna. */
export function todayIso(now: Date = new Date()): string {
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

/** Benar bila `value` berformat `YYYY-MM-DD` dan tanggalnya benar-benar ada. */
export function isIsoDate(value: string): boolean {
  const match = ISO_DATE.exec(value)
  if (!match) return false
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const date = new Date(Date.UTC(year, month - 1, day))
  return (
    date.getUTCFullYear() === year &&
    date.getUTCMonth() === month - 1 &&
    date.getUTCDate() === day
  )
}

/**
 * Geser tanggal `YYYY-MM-DD` sebanyak `days` hari (boleh negatif). Memakai
 * aritmetika UTC agar aman dari pergantian DST.
 */
export function addDaysIso(iso: string, days: number): string {
  if (!isIsoDate(iso)) throw new Error(`Tanggal tidak valid: ${iso}`)
  const [year, month, day] = iso.split('-').map(Number)
  const date = new Date(Date.UTC(year, month - 1, day) + days * 86_400_000)
  return `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())}`
}
