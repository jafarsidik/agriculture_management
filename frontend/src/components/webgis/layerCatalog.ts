import type { MapLayerId } from '@/api/gis'

/** Grup layer untuk WebGIS pertanian. */
export type LayerGroupId = 'pertanian'

/**
 * Satu entri katalog layer. Entri **tersedia** memetakan ke layer data nyata
 * (`layer`) atau overlay nyata (`overlay`).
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

export const LAYER_GROUPS: LayerGroup[] = [
  {
    id: 'pertanian',
    label: 'Pertanian',
    entries: [
      {
        id: 'layer-farm',
        label: 'Farm',
        description: 'Batas kebun/farm beserta statusnya.',
        layer: 'farm',
      },
      {
        id: 'layer-farm-plot',
        label: 'Farm Plot',
        description: 'Batas plot di dalam farm.',
        layer: 'farm_plot',
      },
      {
        id: 'layer-tanaman',
        label: 'Titik Tanam',
        description: 'Lokasi tanaman hasil capture beserta kondisi.',
        layer: 'plant_geotag',
      },
      {
        id: 'layer-aktivitas',
        label: 'Aktivitas Lapangan',
        description: 'Catatan aktivitas yang dikirim mobile (koordinat atau pusat plot).',
        layer: 'farm_activity',
      },
      {
        id: 'layer-panen',
        label: 'Panen',
        description: 'Catatan panen yang dikirim mobile (koordinat atau pusat plot).',
        layer: 'harvest_record',
      },
      {
        id: 'layer-observasi',
        label: 'Observasi Tanaman',
        description: 'Observasi pertumbuhan tanaman (koordinat atau pusat plot).',
        layer: 'crop_observation',
      },
      {
        id: 'layer-soil',
        label: 'Uji Tanah',
        description: 'Hasil uji/analisis tanah per plot (pusat plot).',
        layer: 'soil_test',
      },
      {
        id: 'layer-kesehatan',
        label: 'Kesehatan Tanaman',
        description: 'Penilaian kesehatan tanaman per plot.',
        layer: 'plant_health',
      },
      {
        id: 'layer-irigasi',
        label: 'Irigasi',
        description: 'Catatan irigasi per plot (pusat plot).',
        layer: 'irrigation_log',
      },
      {
        id: 'layer-biaya',
        label: 'Biaya',
        description: 'Catatan biaya per kebun (pusat kebun).',
        layer: 'farm_expense',
      },
      {
        id: 'layer-waypoint',
        label: 'Waypoint',
        description: 'Titik penanda lapangan.',
        layer: 'waypoint',
      },
      {
        id: 'layer-device',
        label: 'Perangkat',
        description: 'Posisi terakhir perangkat lapangan.',
        layer: 'device',
      },
      {
        id: 'layer-surveyor',
        label: 'Posisi Surveyor (live)',
        description: 'Posisi terakhir surveyor bila tersedia.',
        overlay: 'surveyor',
      },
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

/** `true` bila entri punya sumber nyata (layer data atau overlay). */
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