import type { MapFeature } from './cluster'
import {
  makeBlok,
  makeEntitas,
  makePetak,
  makeSkIppkh,
  makeSkRehabDas,
  makeTanaman,
} from './fixtures/das'
import {
  makeDevice,
  makeExportJobs,
  makeJenisTanaman,
  makeKegiatan,
  makePenugasan,
  makeShare,
  makeSurveyor,
  makeTicketing,
  makeWaypoint,
} from './fixtures/master'

/**
 * Bentuk data contoh. Jumlah blok/petak/titik sengaja tidak seragam: SK pertama
 * padat (>20.000 titik) untuk menguji performa peta di fase berikutnya,
 * sedangkan SK lain jarang agar tabel tetap ringan.
 */
const BLOK_PER_SK = [8, 3, 2, 1]
const PETAK_PADAT = 5
const TANAMAN_PADAT = 520
const PETAK_JARANG = 3
const TANAMAN_JARANG = 60

export interface MockStore {
  /** Baris dokumen per Doctype (nama Doctype persis seperti di API). */
  datasets: Record<string, Record<string, unknown>[]>
  /** Titik tanaman untuk peta (GeoJSON Point). */
  tanamanFeatures: MapFeature[]
}

function buildStore(): MockStore {
  const entitas = makeEntitas()
  const skIppkh = makeSkIppkh()
  const skRehabDas = makeSkRehabDas()
  const jenisTanaman = makeJenisTanaman()
  const skNames = skRehabDas.map((sk) => String(sk.name))

  const blok: Record<string, unknown>[] = []
  const petak: Record<string, unknown>[] = []
  const tanamanFeatures: MapFeature[] = []

  skRehabDas.forEach((sk, skIndex) => {
    const skName = String(sk.name)
    const padat = skIndex === 0
    const blokCount = BLOK_PER_SK[skIndex] ?? 1
    const petakCount = padat ? PETAK_PADAT : PETAK_JARANG
    const tanamanCount = padat ? TANAMAN_PADAT : TANAMAN_JARANG

    for (const blokRow of makeBlok(skName, blokCount)) {
      blok.push(blokRow)
      const blokName = String(blokRow.name)
      for (const petakRow of makePetak(blokName, petakCount)) {
        petak.push(petakRow)
        const petakName = String(petakRow.name)
        for (const feature of makeTanaman(petakName, tanamanCount)) {
          feature.properties.name = feature.properties.kode
          feature.properties.sk_rehab_das = skName
          feature.properties.blok = blokName
          tanamanFeatures.push(feature)
        }
      }
    }
  })

  const datasets: Record<string, Record<string, unknown>[]> = {
    'Entitas Perusahaan': entitas,
    'SK IPPKH': skIppkh,
    'SK Rehab DAS': skRehabDas,
    Blok: blok,
    Petak: petak,
    'Jenis Tanaman': jenisTanaman,
    Kegiatan: makeKegiatan(skNames),
    Tanaman: tanamanFeatures.map((feature) => ({
      name: feature.properties.name,
      kode: feature.properties.kode,
      petak: feature.properties.petak,
      blok: feature.properties.blok,
      sk_rehab_das: feature.properties.sk_rehab_das,
      jenis_tanaman: feature.properties.jenis_tanaman,
      kondisi: feature.properties.kondisi,
      status_validasi: feature.properties.status_validasi,
      posisi: feature.geometry.coordinates,
    })),
    Waypoint: makeWaypoint(24),
    Surveyor: makeSurveyor(),
    Device: makeDevice(),
    Penugasan: makePenugasan(),
    'Share WebGIS': makeShare(),
    Ticketing: makeTicketing(),
    'Export Job': makeExportJobs(),
  }

  return { datasets, tanamanFeatures }
}

export const store: MockStore = buildStore()

/** Baris dataset untuk sebuah Doctype, atau array kosong bila tidak dikenal. */
export function rowsFor(doctype: string): Record<string, unknown>[] {
  return store.datasets[doctype] ?? []
}
