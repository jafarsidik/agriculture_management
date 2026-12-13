/**
 * Terjemahkan error menjadi pesan Bahasa Indonesia yang ramah. Dipakai untuk
 * menyembunyikan jejak teknis (mis. `DoesNotExistError` atau URL endpoint
 * `/api/method/...`) ketika backend belum lengkap — sehingga halaman tampil
 * rapi, bukan menumpahkan error mentah ke layar.
 */
export function friendlyError(err: unknown, fallback = 'Terjadi kesalahan.'): string {
  const raw = err instanceof Error ? err.message : typeof err === 'string' ? err : ''
  const message = raw.trim()
  if (!message) return fallback

  const lower = message.toLowerCase()

  // Dokumen/doctype belum ada di situs ini.
  if (
    lower.includes('doesnotexist') ||
    lower.includes('does not exist') ||
    lower.includes('tidak ditemukan')
  ) {
    return 'Data belum tersedia di server ini.'
  }

  // Endpoint kustom belum ada (paket `geotag_das.api` belum dipasang).
  if (
    lower.includes('geotag_das.api') ||
    lower.includes('/api/method/') ||
    lower.includes('not found') ||
    lower.includes('404')
  ) {
    return 'Fitur ini belum tersedia di server. Coba mode mock untuk melihat data contoh.'
  }

  return message.length > 200 ? `${message.slice(0, 197)}...` : message
}
