export interface CsvColumn {
  key: string
  label: string
}

/**
 * Escape satu sel mengikuti RFC 4180: nilai `null`/`undefined` menjadi string
 * kosong, dan nilai yang memuat koma / kutip / baris baru dibungkus `"` dengan
 * kutip di dalamnya digandakan.
 */
function escapeCell(value: unknown): string {
  if (value === null || value === undefined) return ''
  const text = String(value)
  if (/["\r\n,]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`
  }
  return text
}

/**
 * Serialize baris menjadi CSV. Header selalu ditulis (dari `label` kolom) walau
 * `rows` kosong; baris dipisah `\r\n`.
 */
export function toCsv(rows: Array<Record<string, unknown>>, columns: CsvColumn[]): string {
  const header = columns.map((column) => escapeCell(column.label)).join(',')
  const body = rows.map((row) => columns.map((column) => escapeCell(row[column.key])).join(','))
  return [header, ...body].join('\r\n') + '\r\n'
}

/** Picu unduhan berkas di browser; `content` sudah berupa CSV siap unduh. */
export function downloadCsv(filename: string, content: string): void {
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.style.display = 'none'
  anchor.click()
  URL.revokeObjectURL(url)
}
