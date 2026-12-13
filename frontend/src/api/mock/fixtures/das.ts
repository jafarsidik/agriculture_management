import { hashSeed, mulberry32 } from '../prng'
import type { MapFeature } from '../cluster'

/** Beberapa DAS nyata sebagai dasar sebaran data contoh. */
export const DAS_AREAS = [
  { nama: 'DAS Barito', provinsi: 'Kalimantan Selatan', kabupaten: 'Barito Kuala', lng: 114.6, lat: -2.9 },
  { nama: 'DAS Kapuas', provinsi: 'Kalimantan Barat', kabupaten: 'Kubu Raya', lng: 109.3, lat: -0.1 },
  { nama: 'DAS Musi', provinsi: 'Sumatera Selatan', kabupaten: 'Ogan Ilir', lng: 104.0, lat: -3.0 },
  { nama: 'DAS Mahakam', provinsi: 'Kalimantan Timur', kabupaten: 'Kutai Kartanegara', lng: 117.2, lat: -0.5 },
]

export const JENIS_TANAMAN_LIST = [
  'Meranti',
  'Sengon',
  'Mahoni',
  'Trembesi',
  'Jabon',
  'Gaharu',
  'Kruing',
]

export const KONDISI_LIST = ['Baik', 'Tumbuh', 'Sedang', 'Mati']
export const STATUS_VALIDASI_LIST = ['Perlu Review', 'Disetujui', 'Ditolak']

const round = (value: number, digits: number) => Number(value.toFixed(digits))
const round2 = (value: number) => round(value, 2)
const round6 = (value: number) => round(value, 6)

type BBox = [number, number, number, number]

/** BBox deterministik di sekitar salah satu DAS. */
function bboxFor(seed: string, size: number): BBox {
  const rnd = mulberry32(hashSeed(seed))
  const das = DAS_AREAS[Math.floor(rnd() * DAS_AREAS.length)]
  const west = das.lng + (rnd() - 0.5) * 0.35
  const south = das.lat + (rnd() - 0.5) * 0.35
  return [round6(west), round6(south), round6(west + size), round6(south + size)]
}

function boundaryOf([west, south, east, north]: BBox): Record<string, unknown> {
  return {
    type: 'Polygon',
    coordinates: [
      [
        [west, south],
        [east, south],
        [east, north],
        [west, north],
        [west, south],
      ],
    ],
  }
}

/** BBox sebuah petak (dipakai juga oleh modul lain). */
export function petakBbox(petakName: string): BBox {
  const rnd = mulberry32(hashSeed(`petak-bbox:${petakName}`))
  return bboxFor(`petak:${petakName}`, round2(0.01 + rnd() * 0.05))
}

function weightedKondisi(rnd: () => number): string {
  const r = rnd()
  if (r < 0.45) return 'Baik'
  if (r < 0.8) return 'Tumbuh'
  if (r < 0.93) return 'Sedang'
  return 'Mati'
}

function weightedValidasi(rnd: () => number): string {
  const r = rnd()
  if (r < 0.6) return 'Disetujui'
  if (r < 0.9) return 'Perlu Review'
  return 'Ditolak'
}

export function makeEntitas(): Record<string, unknown>[] {
  return [
    {
      name: 'PT Hutan Lestari Nusantara',
      nama: 'PT Hutan Lestari Nusantara',
      kode: 'HLN',
      alamat: 'Banjarmasin, Kalimantan Selatan',
      logo: null,
    },
    {
      name: 'PT Agro Rimba Sejahtera',
      nama: 'PT Agro Rimba Sejahtera',
      kode: 'ARS',
      alamat: 'Palembang, Sumatera Selatan',
      logo: null,
    },
    {
      name: 'Koperasi Wana Mandiri',
      nama: 'Koperasi Wana Mandiri',
      kode: 'KWM',
      alamat: 'Pontianak, Kalimantan Barat',
      logo: null,
    },
  ]
}

function makeRencanaProgres(nomorSk: string): Record<string, unknown>[] {
  const rnd = mulberry32(hashSeed(`rencana:${nomorSk}`))
  const periodes = [
    '2026-06-30',
    '2026-12-31',
    '2027-06-30',
    '2027-12-31',
    '2028-06-30',
    '2028-12-31',
    '2029-06-30',
    '2029-12-31',
  ]
  const totalTanaman = 40000 + rnd() * 20000
  return periodes.map((periode, index) => {
    const rasio = (index + 1) / periodes.length
    return {
      periode,
      target_kumulatif_persen: round2(Math.min(100, rasio * 100)),
      target_kumulatif_tanaman: Math.round(rasio * totalTanaman),
    }
  })
}

export function makeSkRehabDas(): Record<string, unknown>[] {
  return DAS_AREAS.map((das, index) => {
    const nomor = `SK-RKP-2026-${String(index + 1).padStart(3, '0')}`
    return {
      name: nomor,
      nomor_sk: nomor,
      tahun_sk: 2026,
      sk_ippkh: `SK-IPPKH-${String(index + 1).padStart(3, '0')}`,
      nama_das: das.nama,
      provinsi: das.provinsi,
      kabupaten: das.kabupaten,
      luas_kewajiban_ha: round2(800 + index * 250),
      status: index % 2 === 0 ? 'Sedang Berjalan' : 'Selesai',
      rencana_progres: makeRencanaProgres(nomor),
    }
  })
}

export function makeSkIppkh(): Record<string, unknown>[] {
  const entitas = makeEntitas()
  return DAS_AREAS.slice(0, 3).map((das, index) => ({
    name: `SK-IPPKH-${String(index + 1).padStart(3, '0')}`,
    nomor_sk: `${index + 1}/IPPKH/2026`,
    tanggal_sk: `2026-0${(index % 9) + 1}-15`,
    entitas: entitas[index % entitas.length].nama,
    luas_ha: round2(1200 + index * 350),
    keterangan: `Izin penggunaan kawasan hutan di ${das.kabupaten}`,
  }))
}

export function makeBlok(skName: string, count: number): Record<string, unknown>[] {
  const rnd = mulberry32(hashSeed(`blok:${skName}`))
  const blocks: Record<string, unknown>[] = []
  for (let i = 0; i < count; i++) {
    const kode = `BLK-${String(i + 1).padStart(3, '0')}`
    const bbox = bboxFor(`${skName}:${kode}`, round2(0.08 + rnd() * 0.1))
    blocks.push({
      name: `${skName}-${kode}`,
      kode,
      sk_rehab_das: skName,
      luasan_ha: round2(40 + rnd() * 160),
      status: ['Belum Ditanam', 'Sedang Ditanam', 'Selesai'][Math.floor(rnd() * 3)],
      pemilik: `Kelompok Tani ${kode}`,
      boundary: boundaryOf(bbox),
      bbox,
    })
  }
  return blocks
}

export function makePetak(blokName: string, count: number): Record<string, unknown>[] {
  const rnd = mulberry32(hashSeed(`petak:${blokName}`))
  const petaks: Record<string, unknown>[] = []
  for (let i = 0; i < count; i++) {
    const kode = `${blokName}-PTK-${String(i + 1).padStart(2, '0')}`
    const bbox = petakBbox(kode)
    petaks.push({
      name: kode,
      kode,
      blok: blokName,
      jenis_tanaman: JENIS_TANAMAN_LIST[Math.floor(rnd() * JENIS_TANAMAN_LIST.length)],
      luasan_ha: round2(2 + rnd() * 18),
      jumlah_tanaman: Math.round(100 + rnd() * 900),
      boundary: boundaryOf(bbox),
      bbox,
    })
  }
  return petaks
}

export function makeTanaman(petakName: string, count: number): MapFeature[] {
  const [west, south, east, north] = petakBbox(petakName)
  const rnd = mulberry32(hashSeed(`tanaman:${petakName}`))
  const jenis = JENIS_TANAMAN_LIST[Math.floor(rnd() * JENIS_TANAMAN_LIST.length)]
  const features: MapFeature[] = []

  for (let i = 0; i < count; i++) {
    const lng = round6(west + rnd() * (east - west))
    const lat = round6(south + rnd() * (north - south))
    features.push({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [lng, lat] },
      properties: {
        kode: `TNM-${petakName}-${String(i + 1).padStart(4, '0')}`,
        petak: petakName,
        jenis_tanaman: jenis,
        kondisi: weightedKondisi(rnd),
        status_validasi: weightedValidasi(rnd),
      },
    })
  }

  return features
}
