import type { MapLayerId } from '@/api/gis'

/** Lima grup layer sesuai kebutuhan WebGIS rehabilitasi DAS. */
export type LayerGroupId =
  | 'administratif'
  | 'das'
  | 'rehabilitasi'
  | 'lingkungan'
  | 'remote-sensing'

/**
 * Satu entri katalog layer. Entri **tersedia** memetakan ke layer data nyata
 * (`layer`) atau overlay nyata (`overlay`). Entri **belum tersedia** tidak boleh
 * punya `layer`/`overlay`, tetapi wajib menyertakan `unavailable` berisi alasan
 * + dependensi yang dibutuhkan. Kita tidak pernah menampilkan layer yang belum
 * ada seolah-olah aktif (lihat aturan spec §4 & §9).
 */
export interface CatalogEntry {
  id: string
  label: string
  description: string
  layer?: MapLayerId
  /** Overlay peta nyata (mis. posisi surveyor live). */
  overlay?: 'surveyor'
  unavailable?: string
}

export interface LayerGroup {
  id: LayerGroupId
  label: string
  entries: CatalogEntry[]
}

const GDAL = 'Butuh raster/GDAL/PostGIS di server.'
const CITRA = 'Butuh sumber citra (Sentinel-2/GEE).'
const BATAS_ADM = 'Butuh data batas administratif resmi (BIG).'
const HIDROLOGI = 'Butuh data batas DAS/sub-DAS & jaringan sungai.'
const MONITORING = 'Butuh pemilihan surveyor & tanggal (lihat halaman Monitoring Surveyor).'

export const LAYER_GROUPS: LayerGroup[] = [
  {
    id: 'administratif',
    label: 'Batas Administratif',
    entries: [
      { id: 'adm-provinsi', label: 'Provinsi', description: 'Batas provinsi.', unavailable: BATAS_ADM },
      { id: 'adm-kabupaten', label: 'Kabupaten', description: 'Batas kabupaten.', unavailable: BATAS_ADM },
      { id: 'adm-kecamatan', label: 'Kecamatan', description: 'Batas kecamatan.', unavailable: BATAS_ADM },
      { id: 'adm-desa', label: 'Desa', description: 'Batas desa/kelurahan.', unavailable: BATAS_ADM },
    ],
  },
  {
    id: 'das',
    label: 'Daerah Aliran Sungai',
    entries: [
      { id: 'das-das', label: 'DAS', description: 'Batas Daerah Aliran Sungai.', unavailable: HIDROLOGI },
      { id: 'das-sub', label: 'Sub-DAS', description: 'Batas sub-DAS.', unavailable: HIDROLOGI },
      { id: 'das-sungai', label: 'Jaringan Sungai', description: 'Jaringan sungai.', unavailable: HIDROLOGI },
      { id: 'das-batas', label: 'Batas DAS', description: 'Garis batas DAS.', unavailable: HIDROLOGI },
    ],
  },
  {
    id: 'rehabilitasi',
    label: 'Pertanian',
    entries: [
      {
        id: 'rehab-farm',
        label: 'Farm',
        description: 'Batas kebun/farm beserta statusnya.',
        layer: 'farm',
      },
      {
        id: 'rehab-farm-plot',
        label: 'Farm Plot',
        description: 'Batas plot di dalam farm.',
        layer: 'farm_plot',
      },
      {
        id: 'rehab-tanaman',
        label: 'Titik Tanam',
        description: 'Lokasi tanaman hasil capture beserta kondisi.',
        layer: 'plant_geotag',
      },
      {
        id: 'rehab-waypoint',
        label: 'Waypoint',
        description: 'Titik penanda lapangan (patok, start/end).',
        layer: 'waypoint',
      },
      {
        id: 'rehab-device',
        label: 'Perangkat',
        description: 'Posisi terakhir perangkat lapangan.',
        layer: 'device',
      },
      {
        id: 'rehab-monitoring',
        label: 'Posisi Surveyor (live)',
        description: 'Posisi terakhir surveyor bila tersedia.',
        overlay: 'surveyor',
      },
      {
        id: 'rehab-titik-monitoring',
        label: 'Titik Monitoring',
        description: 'Titik hasil pemeriksaan lapangan.',
        unavailable: MONITORING,
      },
      {
        id: 'rehab-jejak-survei',
        label: 'Jejak Survei',
        description: 'Rute perjalanan surveyor per hari.',
        unavailable: MONITORING,
      },
    ],
  },
  {
    id: 'lingkungan',
    label: 'Analisis Lingkungan',
    entries: [
      { id: 'ling-tutupan', label: 'Tutupan Lahan', description: 'Klasifikasi tutupan lahan.', unavailable: GDAL },
      { id: 'ling-kritis', label: 'Lahan Kritis', description: 'Klasifikasi lahan kritis.', unavailable: GDAL },
      { id: 'ling-elevasi', label: 'Elevasi', description: 'Model elevasi digital (DEM).', unavailable: GDAL },
      { id: 'ling-kelerengan', label: 'Kelerengan', description: 'Kelas kelerengan (slope).', unavailable: GDAL },
      { id: 'ling-aspek', label: 'Aspek', description: 'Arah lereng (aspect).', unavailable: GDAL },
      { id: 'ling-hillshade', label: 'Hillshade', description: 'Bayangan relief.', unavailable: GDAL },
      { id: 'ling-erosi', label: 'Risiko Erosi', description: 'Perkiraan risiko erosi.', unavailable: GDAL },
    ],
  },
  {
    id: 'remote-sensing',
    label: 'Penginderaan Jauh',
    entries: [
      { id: 'rs-sentinel', label: 'Sentinel-2', description: 'Citra Sentinel-2.', unavailable: CITRA },
      { id: 'rs-ndvi', label: 'NDVI', description: 'Indeks vegetasi NDVI.', unavailable: CITRA },
      { id: 'rs-perubahan', label: 'Perubahan Vegetasi', description: 'Perubahan tutupan vegetasi antar periode.', unavailable: CITRA },
      { id: 'rs-ndvi-historis', label: 'NDVI Historis', description: 'Seri waktu NDVI.', unavailable: CITRA },
    ],
  },
]

/** Entri katalog menurut id. */
export function findCatalogEntry(id: string): CatalogEntry | undefined {
  for (const group of LAYER_GROUPS) {
    const entry = group.entries.find((item) => item.id === id)
    if (entry) return entry
  }
  return undefined
}

/** `true` bila entri punya sumber nyata (layer data atau overlay) dan bukan entri tak tersedia. */
export function isCatalogAvailable(
  entry: CatalogEntry,
): entry is CatalogEntry & ({ layer: MapLayerId } | { overlay: 'surveyor' }) {
  return Boolean(entry.layer || entry.overlay) && !entry.unavailable
}

/** Jumlah entri tersedia (untuk ringkasan panel). */
export function availableCatalogCount(): { total: number; available: number } {
  let total = 0
  let available = 0
  for (const group of LAYER_GROUPS) {
    for (const entry of group.entries) {
      total += 1
      if (isCatalogAvailable(entry)) available += 1
    }
  }
  return { total, available }
}
