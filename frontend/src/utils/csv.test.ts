import { describe, it, expect, vi, afterEach } from 'vitest'
import { toCsv, downloadCsv } from './csv'

describe('utils/csv', () => {
  it('membuat header dari label kolom', () => {
    expect(toCsv([], [{ key: 'nama', label: 'Nama' }])).toBe('Nama\r\n')
  })

  it('menulis nilai dan memetakan kolom sesuai urutan', () => {
    const rows = [{ nama: 'Blok A', luasan_ha: 12.5 }]
    const columns = [
      { key: 'nama', label: 'Nama' },
      { key: 'luasan_ha', label: 'Luas (ha)' },
    ]
    expect(toCsv(rows, columns)).toBe('Nama,Luas (ha)\r\nBlok A,12.5\r\n')
  })

  it('nilai null/undefined menjadi kosong', () => {
    const rows = [{ pemilik: null }]
    expect(toCsv(rows, [{ key: 'pemilik', label: 'Pemilik' }])).toBe('Pemilik\r\n\r\n')
  })

  it('membungkus dan meng-escape nilai berisi koma/kutip/baris baru', () => {
    const rows = [{ catatan: 'a,b "c"\nd' }]
    expect(toCsv(rows, [{ key: 'catatan', label: 'Catatan' }])).toBe(
      'Catatan\r\n"a,b ""c""\nd"\r\n',
    )
  })

  it('downloadCsv membuat anchor, klik, lalu membersihkan URL', () => {
    const createObjectURL = vi.fn(() => 'blob:abc')
    const revokeObjectURL = vi.fn()
    vi.stubGlobal('URL', { createObjectURL, revokeObjectURL })
    const click = vi.fn()
    const anchor = { href: '', download: '', click, style: {} } as unknown as HTMLAnchorElement
    vi.spyOn(document, 'createElement').mockReturnValue(anchor)

    downloadCsv('entitas.csv', 'A\r\n1\r\n')

    expect(createObjectURL).toHaveBeenCalledOnce()
    expect(anchor.download).toBe('entitas.csv')
    expect(anchor.href).toBe('blob:abc')
    expect(click).toHaveBeenCalledOnce()
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:abc')
  })
})

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
