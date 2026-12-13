import { DAS_AREAS, JENIS_TANAMAN_LIST } from './das'
import { hashSeed, mulberry32 } from '../prng'

const round6 = (value: number) => Number(value.toFixed(6))

export function makeJenisTanaman(): Record<string, unknown>[] {
  return JENIS_TANAMAN_LIST.map((nama, index) => ({
    name: nama,
    nama,
    kode: `JT-${String(index + 1).padStart(2, '0')}`,
    kategori: index % 3 === 0 ? 'Kayu Keras' : index % 3 === 1 ? 'Kayu Cepat Tumbuh' : 'MPTS',
  }))
}

export function makeKegiatan(skNames: string[]): Record<string, unknown>[] {
  const jenis = ['Penyiapan Lahan', 'Penanaman', 'Pemeliharaan Tahun 1', 'Pemeliharaan Tahun 2', 'Penyulaman']
  const rows: Record<string, unknown>[] = []
  for (const sk of skNames) {
    const rnd = mulberry32(hashSeed(`kegiatan:${sk}`))
    for (const nama of jenis) {
      const target = Math.round(1200 + rnd() * 3000)
      rows.push({
        name: `${sk}-${nama.replace(/\s+/g, '-').toUpperCase()}`,
        nama,
        sk_rehab_das: sk,
        periode: 'Semester I 2026',
        target,
        realisasi: Math.round(target * (0.4 + rnd() * 0.55)),
      })
    }
  }
  return rows
}

export function makeWaypoint(count: number): Record<string, unknown>[] {
  const rows: Record<string, unknown>[] = []
  for (let i = 0; i < count; i++) {
    const das = DAS_AREAS[i % DAS_AREAS.length]
    const rnd = mulberry32(hashSeed(`waypoint:${i}`))
    rows.push({
      name: `WP-${String(i + 1).padStart(3, '0')}`,
      kode: `WP-${String(i + 1).padStart(3, '0')}`,
      nama: `Titik ${i % 2 === 0 ? 'Awal' : 'Akhir'} ${das.nama}`,
      tipe: i % 2 === 0 ? 'Start' : 'End',
      posisi: [round6(das.lng + (rnd() - 0.5) * 0.2), round6(das.lat + (rnd() - 0.5) * 0.2)],
      catatan: `Patok ${i % 2 === 0 ? 'mulai' : 'selesai'} blok ${das.nama}`,
    })
  }
  return rows
}

export function makeSurveyor(): Record<string, unknown>[] {
  return [
    { name: 'SRV-001', nama: 'Andi Pratama', user: 'andi', status: 'Aktif', device_id: 'AND-7f3a91' },
    { name: 'SRV-002', nama: 'Budi Santoso', user: 'budi', status: 'Aktif', device_id: 'AND-2c8b04' },
    { name: 'SRV-003', nama: 'Citra Lestari', user: 'citra', status: 'Aktif', device_id: 'SMS-a117de' },
    { name: 'SRV-004', nama: 'Dedi Kurniawan', user: 'dedi', status: 'Libur', device_id: 'XIA-9d20af' },
    { name: 'SRV-005', nama: 'Eka Wijaya', user: 'eka', status: 'Aktif', device_id: 'AND-55e1c9' },
  ]
}

export function makeDevice(): Record<string, unknown>[] {
  const surveyors = makeSurveyor()
  return surveyors.map((s, index) => ({
    name: String(s.device_id),
    device_id: s.device_id,
    surveyor: s.name,
    status: index === 3 ? 'blocked' : index === 4 ? 'pending' : 'approved',
    info: `Android 14 · ${index % 2 === 0 ? 'Samsung A54' : 'Xiaomi Redmi Note 13'}`,
  }))
}

export function makePenugasan(): Record<string, unknown>[] {
  const surveyors = makeSurveyor()
  return surveyors.slice(0, 4).map((s, index) => {
    const das = DAS_AREAS[index % DAS_AREAS.length]
    return {
      name: `TGS-${String(index + 1).padStart(3, '0')}`,
      surveyor: s.name,
      sk_rehab_das: `SK-RKP-2026-${String((index % 4) + 1).padStart(3, '0')}`,
      wilayah: das.kabupaten,
      periode: '2026-06-01 s/d 2026-06-30',
      status: index === 0 ? 'Berjalan' : 'Selesai',
    }
  })
}

export function makeShare(): Record<string, unknown>[] {
  return [
    {
      name: 'SHR-001',
      token: 'pub-barito-2026',
      judul: 'Progres Rehab DAS Barito',
      aktif: 1,
      kedaluwarsa: '2026-12-31',
      layer_aktif: ['bdy_rkp', 'blok', 'petak', 'tanaman'],
      bbox: [114.2, -3.3, 115.0, -2.5],
    },
    {
      name: 'SHR-002',
      token: 'pub-musi-2026',
      judul: 'Sebaran Tanaman DAS Musi',
      aktif: 1,
      kedaluwarsa: '2026-09-30',
      layer_aktif: ['bdy_rkp', 'blok', 'tanaman'],
      bbox: [103.6, -3.4, 104.4, -2.6],
    },
  ]
}

export function makeTicketing(): Record<string, unknown>[] {
  return [
    { name: 'TCK-001', judul: 'Foto geotag buram di Blok 012', prioritas: 'Tinggi', status: 'Terbuka', pelapor: 'Andi Pratama', assignee: 'Admin', waktu: '2026-11-10 09:12:00' },
    { name: 'TCK-002', judul: 'Sinkronisasi macet saat upload 300 foto', prioritas: 'Sedang', status: 'Dalam Proses', pelapor: 'Budi Santoso', assignee: 'Admin', waktu: '2026-11-11 14:40:00' },
    { name: 'TCK-003', judul: 'Peta lambat di area padat tanaman', prioritas: 'Tinggi', status: 'Terbuka', pelapor: 'Konsultan', assignee: null, waktu: '2026-11-12 08:05:00' },
    { name: 'TCK-004', judul: 'Perlu tambah jenis tanaman Gaharu', prioritas: 'Rendah', status: 'Selesai', pelapor: 'Citra Lestari', assignee: 'Admin', waktu: '2026-11-08 16:22:00' },
  ]
}

export function makeExportJobs(): Record<string, unknown>[] {
  return [
    {
      name: 'EXP-0001',
      tipe: 'Shapefile',
      sk_rehab_das: 'SK-RKP-2026-001',
      periode: 'Semester I 2026',
      status: 'Selesai',
      progress: 4,
      total: 4,
      file_url: 'data:text/plain;charset=utf-8,Contoh%20ekspor%20Shapefile',
      creation: '2026-11-15 09:10:00',
    },
    {
      name: 'EXP-0002',
      tipe: 'GeoPDF',
      sk_rehab_das: 'SK-RKP-2026-001',
      periode: 'Semester I 2026',
      status: 'Selesai',
      progress: 4,
      total: 4,
      file_url: 'data:text/plain;charset=utf-8,Contoh%20ekspor%20GeoPDF',
      creation: '2026-11-16 10:20:00',
    },
    {
      name: 'EXP-0003',
      tipe: 'File GDB',
      sk_rehab_das: 'SK-RKP-2026-002',
      periode: 'Semester II 2026',
      status: 'Gagal',
      progress: 1,
      total: 4,
      pesan: 'Berkas sumber tidak lengkap.',
      creation: '2026-11-17 11:30:00',
    },
  ]
}
