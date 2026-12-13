import type { MapFeatureCollection, MapLayerId } from '@/api/gis'
import { layerDef } from '@/components/webgis/layers'
import type { MapLayerState } from '@/components/webgis/types'

export interface ExportLayer {
  id: MapLayerId
  label: string
  data: MapFeatureCollection
}

/** Layer yang sedang tampil dan sudah punya data. */
export function visibleLayers(layers: MapLayerState[]): ExportLayer[] {
  return layers
    .filter((layer) => layer.visible && layer.data)
    .map((layer) => ({ id: layer.id, label: layer.label, data: layer.data as MapFeatureCollection }))
}

/** FeatureCollection gabungan dari semua layer yang tampil, ditandai `layer`. */
export function toGeoJson(layers: MapLayerState[]): string {
  const features: Array<Record<string, unknown>> = []
  for (const layer of visibleLayers(layers)) {
    for (const feature of layer.data.features) {
      features.push({
        ...feature,
        properties: {
          ...(feature.properties ?? {}),
          layer: layer.id,
          layer_label: layer.label,
        },
      })
    }
  }
  return JSON.stringify({ type: 'FeatureCollection', features }, null, 2)
}

function csvCell(value: unknown): string {
  if (value === null || value === undefined) return ''
  const text = typeof value === 'object' ? JSON.stringify(value) : String(value)
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

/** CSV datar: satu baris per fitur, kolom = gabungan properti + `layer`. */
export function toCsv(layers: MapLayerState[]): string {
  const keys = new Set<string>()
  const records: Array<{ layer: MapLayerId; props: Record<string, unknown> }> = []
  for (const layer of visibleLayers(layers)) {
    for (const feature of layer.data.features) {
      const props = (feature.properties ?? {}) as Record<string, unknown>
      records.push({ layer: layer.id, props })
      for (const key of Object.keys(props)) keys.add(key)
    }
  }
  const columns = ['layer', ...Array.from(keys)]
  const lines = [columns.map(csvCell).join(',')]
  for (const record of records) {
    lines.push(
      columns.map((column) => csvCell(column === 'layer' ? record.layer : record.props[column])).join(','),
    )
  }
  return lines.join('\n')
}

function escapeHtml(value: unknown): string {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

/** Halaman cetak: judul, tanggal, gambar peta, legenda layer yang tampil, arah utara. */
export function buildPrintHtml(
  imageUrl: string,
  layers: MapLayerState[],
  title = 'Peta Agriculture Management',
): string {
  const legend = visibleLayers(layers)
    .map((layer) => {
      const def = layerDef(layer.id)
      const rows = def.legend
        .map(
          (row) =>
            `<li><span class="swatch" style="background:${escapeHtml(row.color)}"></span>${escapeHtml(
              row.label,
            )}</li>`,
        )
        .join('')
      return `<section><h3>${escapeHtml(layer.label)}</h3><ul>${rows}</ul></section>`
    })
    .join('')
  const when = new Date().toLocaleString('id-ID')
  return `<!doctype html><html lang="id"><head><meta charset="utf-8"><title>${escapeHtml(
    title,
  )}</title><style>
    body{font-family:system-ui,sans-serif;margin:16px;color:#111}
    h1{font-size:16px;margin:0 0 2px}
    .meta{font-size:11px;color:#555;margin-bottom:8px}
    img{max-width:100%;border:1px solid #ccc;border-radius:4px}
    .legend{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px;font-size:11px}
    .legend h3{font-size:11px;text-transform:uppercase;color:#555;margin:0 0 2px}
    .legend ul{list-style:none;padding:0;margin:0}
    .legend li{display:flex;align-items:center;gap:5px;margin:1px 0}
    .swatch{display:inline-block;width:10px;height:10px;border-radius:2px;border:1px solid rgba(0,0,0,.15)}
    .north{position:fixed;right:16px;bottom:16px;font-weight:700}
    @media print{ .north{position:fixed} }
  </style></head><body>
    <h1>${escapeHtml(title)}</h1>
    <div class="meta">Dicetak ${escapeHtml(when)}</div>
    <img src="${imageUrl}" alt="Peta">
    <div class="legend">${legend}</div>
    <div class="north">↑ N</div>
  </body></html>`
}

/** Unduh konten teks (GeoJSON/CSV/HTML) sebagai file. */
export function download(filename: string, content: string, mime: string): void {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(url)
}

/** Unduh data URL (PNG) sebagai file. */
export function downloadDataUrl(filename: string, dataUrl: string): void {
  const anchor = document.createElement('a')
  anchor.href = dataUrl
  anchor.download = filename
  anchor.click()
}

/** Buka jendela cetak berisi peta + legenda. */
export function printLayers(
  imageUrl: string,
  layers: MapLayerState[],
  title = 'Peta Agriculture Management',
): void {
  const win = window.open('', '_blank')
  if (!win) return
  win.document.write(buildPrintHtml(imageUrl, layers, title))
  win.document.close()
  win.focus()
  win.print()
}