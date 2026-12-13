const numberFormat = new Intl.NumberFormat('id-ID')
const areaFormat = new Intl.NumberFormat('id-ID', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})
const kmFormat = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 1 })

export function formatNumber(n: number): string {
  if (!Number.isFinite(n)) return '-'
  return numberFormat.format(n)
}

export function formatDate(iso: string | Date): string {
  let year: number
  let month: number
  let day: number

  if (iso instanceof Date) {
    year = iso.getFullYear()
    month = iso.getMonth() + 1
    day = iso.getDate()
  } else {
    const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso)
    if (!match) return iso
    year = Number(match[1])
    month = Number(match[2])
    day = Number(match[3])
  }

  const pad = (value: number) => String(value).padStart(2, '0')
  return `${pad(day)}-${pad(month)}-${year}`
}

export function formatHaNumber(ha: number): string {
  if (!Number.isFinite(ha)) return '-'
  return areaFormat.format(ha)
}

export function formatArea(ha: number): string {
  if (!Number.isFinite(ha)) return '-'
  return `${formatHaNumber(ha)} ha`
}

/** Jam:menit dari timestamp server (`YYYY-MM-DD HH:mm:ss`) atau ISO 8601. */
export function formatTime(value: string): string {
  const match = /(?:T|\s)(\d{2}):(\d{2})/.exec(value)
  if (!match) return '-'
  return `${match[1]}:${match[2]}`
}

/** Durasi menit menjadi `Xj Ym`, mis. `215` → `3j 35m`. */
export function formatDuration(minutes: number): string {
  if (!Number.isFinite(minutes) || minutes < 0) return '-'
  const total = Math.round(minutes)
  const hours = Math.floor(total / 60)
  const rest = total % 60
  return hours > 0 ? `${hours}j ${rest}m` : `${rest}m`
}

/** Jarak km satu desimal dengan pemisah desimal Indonesia. */
export function formatKm(km: number): string {
  if (!Number.isFinite(km)) return '-'
  return kmFormat.format(km)
}
