import { describe, it, expect, afterEach } from 'vitest'
import { handleMock, setMockUser } from './server'
import { rowsFor, store } from './store'
import { API_MODULE_PREFIX } from '../transport'

const INDONESIA_BBOX = [95, -12, 141, 7]

describe('mock/server', () => {
  afterEach(() => setMockUser(null))
  it('get_list mengembalikan array', async () => {
    const docs = await handleMock({ url: 'frappe.client.get_list', params: { doctype: 'Blok' } })
    expect(Array.isArray(docs)).toBe(true)
  })

  it('get_list menghormati filter dan pagination', async () => {
    const all = (await handleMock({ url: 'frappe.client.get_list', params: { doctype: 'Blok' } })) as unknown[]
    const page = (await handleMock({
      url: 'frappe.client.get_list',
      params: { doctype: 'Blok', limit_start: 2, limit_page_length: 3 },
    })) as unknown[]
    expect(page.length).toBe(3)
    expect(page[0]).toEqual(all[2])
  })

  it('filter tanpa hasil mengembalikan array kosong, bukan error', async () => {
    const docs = await handleMock({
      url: 'frappe.client.get_list',
      params: { doctype: 'Blok', filters: { sk_rehab_das: 'TIDAK-ADA' } },
    })
    expect(docs).toEqual([])
  })

  it('get_list menghormati filter ber-operator (array)', async () => {
    const petaks = (await handleMock({
      url: 'frappe.client.get_list',
      params: { doctype: 'Petak', filters: [['jenis_tanaman', 'like', '%Sengon%']] },
    })) as Array<Record<string, unknown>>
    expect(petaks.length).toBeGreaterThan(0)
    expect(petaks.every((p) => String(p.jenis_tanaman).includes('Sengon'))).toBe(true)
  })

  it('get_features mengklaster pada zoom rendah', async () => {
    const fc = (await handleMock({
      url: 'geotag_das.api.gis.get_features',
      params: { layer: 'tanaman', bbox: INDONESIA_BBOX, zoom: 6 },
    })) as { type: string; features: Array<{ properties: Record<string, unknown> }> }
    expect(fc.type).toBe('FeatureCollection')
    expect(fc.features.length).toBeGreaterThan(0)
    expect(fc.features.every((f) => f.properties.cluster === true)).toBe(true)
  })

  it('get_features mengembalikan titik individual pada zoom tinggi', async () => {
    const fc = (await handleMock({
      url: 'geotag_das.api.gis.get_features',
      params: { layer: 'tanaman', bbox: INDONESIA_BBOX, zoom: 15, limit: 25 },
    })) as { features: Array<{ properties: Record<string, unknown> }> }
    expect(fc.features.length).toBeGreaterThan(0)
    expect(fc.features.length).toBeLessThanOrEqual(25)
    expect(fc.features[0].properties.cluster).toBeUndefined()
  })

  it('get_features poligon menghormati bbox', async () => {
    const all = (await handleMock({
      url: 'geotag_das.api.gis.get_features',
      params: { layer: 'blok', bbox: INDONESIA_BBOX, zoom: 12 },
    })) as { features: Array<{ properties: Record<string, unknown> }> }
    const first = all.features[0].properties
    const target = first.bbox as [number, number, number, number]
    const pad = 0.001
    const bbox: [number, number, number, number] = [
      target[0] + pad,
      target[1] + pad,
      target[2] - pad,
      target[3] - pad,
    ]

    const subset = (await handleMock({
      url: 'geotag_das.api.gis.get_features',
      params: { layer: 'blok', bbox, zoom: 12 },
    })) as { features: Array<{ properties: Record<string, unknown> }> }

    expect(subset.features.length).toBeLessThan(all.features.length)
    expect(subset.features.map((f) => f.properties.name)).toContain(first.name)
    for (const feature of subset.features) {
      const box = feature.properties.bbox as [number, number, number, number]
      expect(box[2] >= bbox[0] && box[0] <= bbox[2]).toBe(true)
      expect(box[3] >= bbox[1] && box[1] <= bbox[3]).toBe(true)
    }
  })

  it('get_features poligon menghormati filter parent', async () => {
    const sk = String(rowsFor('SK Rehab DAS')[0].name)
    const blok = (await handleMock({
      url: 'geotag_das.api.gis.get_features',
      params: {
        layer: 'blok',
        bbox: INDONESIA_BBOX,
        zoom: 12,
        filters: [['sk_rehab_das', '=', sk]],
      },
    })) as { features: Array<{ properties: Record<string, unknown> }> }
    expect(blok.features.length).toBeGreaterThan(0)
    expect(blok.features.every((f) => f.properties.sk_rehab_das === sk)).toBe(true)

    const petak = (await handleMock({
      url: 'geotag_das.api.gis.get_features',
      params: {
        layer: 'petak',
        bbox: INDONESIA_BBOX,
        zoom: 12,
        filters: [['blok', 'like', `${sk}%`]],
      },
    })) as { features: Array<{ properties: Record<string, unknown> }> }
    expect(petak.features.length).toBeGreaterThan(0)
    expect(petak.features.every((f) => String(f.properties.blok).startsWith(sk))).toBe(true)
  })

  it('dashboard.get_progress punya doughnut dan s_curve', async () => {
    const d = (await handleMock({
      url: 'geotag_das.api.dashboard.get_progress',
      params: { sk_rehab_das: 'SK-RKP-2026-001' },
    })) as {
      doughnut: Record<string, number>
      s_curve: { periode: unknown[]; rencana: unknown[] }
    }
    expect(Object.keys(d.doughnut)).toEqual(
      expect.arrayContaining(['p0', 'p1', 'p2', 'sisa_kewajiban', 'serah_terima']),
    )
    expect(d.s_curve.periode.length).toBe(d.s_curve.rencana.length)
  })

  it('dashboard.get_progress bervariasi dan serah_terima tidak menduplikasi ditolak', async () => {
    const skRows = rowsFor('SK Rehab DAS')
    const names = skRows.map((row) => String(row.name))
    const all = (await Promise.all(
      names.map((sk) =>
        handleMock({
          url: 'geotag_das.api.dashboard.get_progress',
          params: { sk_rehab_das: sk },
        }),
      ),
    )) as Array<{
      doughnut: Record<string, number>
      s_curve: { periode: string[]; rencana: number[]; realisasi: number[] }
    }>

    const percents = all.map((item) => {
      const last = item.s_curve.periode.length - 1
      return Math.round((item.s_curve.realisasi[last] / item.s_curve.rencana[last]) * 100)
    })
    expect(new Set(percents).size).toBeGreaterThan(1)
    expect(all.every((item) => item.doughnut.serah_terima === 0)).toBe(true)

    all.forEach((item, index) => {
      if (skRows[index].status !== 'Selesai') return
      const last = item.s_curve.periode.length - 1
      expect(item.s_curve.realisasi[last]).toBe(item.s_curve.rencana[last])
    })
  })

  it('dashboard.get_overview mengagregasi semua SK', async () => {
    const skRows = rowsFor('SK Rehab DAS')
    const overview = (await handleMock({
      url: 'geotag_das.api.dashboard.get_overview',
    })) as {
      ringkasan: Record<string, number>
      doughnut: Record<string, number>
      s_curve: { periode: string[]; rencana: number[]; realisasi: number[] }
      sk: Array<Record<string, unknown>>
    }

    expect(overview.ringkasan.jumlah_sk).toBe(skRows.length)
    expect(overview.sk).toHaveLength(skRows.length)
    expect(overview.doughnut.serah_terima).toBe(0)
    expect(overview.s_curve.periode).toEqual([...overview.s_curve.periode].sort())
    expect(overview.ringkasan.target_tanaman).toBe(
      overview.sk.reduce((total, row) => total + Number(row.target_tanaman), 0),
    )
    expect(overview.ringkasan.realisasi_tanaman).toBe(
      overview.sk.reduce((total, row) => total + Number(row.realisasi_tanaman), 0),
    )
  })

  it('method tak dikenal gagal jelas', async () => {
    await expect(handleMock({ url: 'geotag_das.api.tidak.ada' })).rejects.toThrow(/tidak dikenal/)
  })

  it('get_logged_user mengikuti mock_user terpilih', async () => {
    expect(await handleMock({ url: 'frappe.auth.get_logged_user' })).toBe('Administrator')

    setMockUser('Konsultan')
    expect(await handleMock({ url: 'frappe.auth.get_logged_user' })).toBe('Konsultan')

    const doc = (await handleMock({
      url: 'frappe.client.get',
      params: { doctype: 'User', name: 'Konsultan' },
    })) as { roles: Array<{ role: string }> }
    expect(doc.roles).toEqual([{ role: 'Konsultan' }])
  })

  it('get_features menolak layer tak dikenal', async () => {
    await expect(
      handleMock({ url: 'geotag_das.api.gis.get_features', params: { layer: 'entah' } }),
    ).rejects.toThrow(/layer/i)
  })

  it('get_list menolak doctype tak dikenal', async () => {
    await expect(
      handleMock({ url: 'frappe.client.get_list', params: { doctype: 'Tidak Ada' } }),
    ).rejects.toThrow(/doctype/i)
  })

  it('get_list mendukung filter objek ber-operator', async () => {
    const petaks = (await handleMock({
      url: 'frappe.client.get_list',
      params: { doctype: 'Petak', filters: { jenis_tanaman: ['like', '%Sengon%'] } },
    })) as Array<Record<string, unknown>>
    expect(petaks.length).toBeGreaterThan(0)
    expect(petaks.every((p) => String(p.jenis_tanaman).includes('Sengon'))).toBe(true)
  })

  it('get_list: or_filters memakai semantik OR', async () => {
    const rows = (await handleMock({
      url: 'frappe.client.get_list',
      params: {
        doctype: 'Entitas Perusahaan',
        filters: [['kode', 'in', ['HLN', 'ARS', 'KWM']]],
        or_filters: [
          ['nama', 'like', '%Hutan%'],
          ['nama', 'like', '%Koperasi%'],
        ],
      },
    })) as Array<Record<string, unknown>>
    const names = rows.map((row) => row.nama)
    expect(names).toContain('PT Hutan Lestari Nusantara')
    expect(names).toContain('Koperasi Wana Mandiri')
    expect(names).not.toContain('PT Agro Rimba Sejahtera')
  })

  it('set_value memakai fieldname (dict) seperti createListResource', async () => {
    const updated = (await handleMock({
      url: 'frappe.client.set_value',
      params: { doctype: 'Device', name: 'AND-7f3a91', fieldname: { status: 'blocked' } },
    })) as Record<string, unknown>
    expect(updated.status).toBe('blocked')
    // kembalikan ke approved agar test lain tak terpengaruh
    await handleMock({
      url: 'frappe.client.set_value',
      params: { doctype: 'Device', name: 'AND-7f3a91', fieldname: { status: 'approved' } },
    })
  })

  it('surveyor.decide_device memblokir device', async () => {
    const blocked = (await handleMock({
      url: `${API_MODULE_PREFIX}.surveyor.decide_device`,
      params: { device_id: 'SMS-a117de', aksi: 'blokir', catatan: 'hilang' },
    })) as Record<string, unknown>
    expect(blocked.status).toBe('blocked')
  })

  it('gis.import_boundary → import_status berakhir selesai', async () => {
    const { job_id } = (await handleMock({
      url: `${API_MODULE_PREFIX}.gis.import_boundary`,
      params: { file: 'bdy.zip', crs: 'EPSG:4326', sk: 'SK-RKP-2026-001' },
    })) as { job_id: string }
    expect(job_id).toMatch(/^IMP-/)

    let last = { status: '', progress: 0 } as { status: string; progress: number }
    for (let i = 0; i < 6; i++) {
      last = (await handleMock({
        url: `${API_MODULE_PREFIX}.gis.import_status`,
        params: { job_id },
      })) as typeof last
      if (last.status === 'selesai') break
    }
    expect(last.status).toBe('selesai')
    expect(last.progress).toBeGreaterThan(0)
  })

  it('signal yang dibatalkan menolak dengan AbortError', async () => {
    const ac = new AbortController()
    const promise = handleMock({
      url: 'frappe.client.get_list',
      params: { doctype: 'Blok', _delayMs: 50 },
      signal: ac.signal,
    })
    ac.abort()
    await expect(promise).rejects.toMatchObject({ name: 'AbortError' })
  })

  it('get_feature_detail Blok mengembalikan agregat SK + jumlah tanaman', async () => {
    const blok = rowsFor('Blok')[0]
    const detail = (await handleMock({
      url: `${API_MODULE_PREFIX}.gis.get_feature_detail`,
      params: { doctype: 'Blok', name: String(blok.name) },
    })) as Record<string, unknown>
    expect(detail.doctype).toBe('Blok')
    expect(detail.sk_rehab_das).toBe(String(blok.sk_rehab_das))
    expect(detail.luas_ha).toBe(blok.luasan_ha)
    expect(detail.pemilik).toBe(blok.pemilik)
    expect(typeof detail.jumlah_tanaman).toBe('number')
    expect(Array.isArray(detail.foto)).toBe(true)
  })

  it('get_feature_detail SK menghitung blok/petak/tanaman', async () => {
    const sk = rowsFor('SK Rehab DAS')[0]
    const detail = (await handleMock({
      url: `${API_MODULE_PREFIX}.gis.get_feature_detail`,
      params: { doctype: 'SK Rehab DAS', name: String(sk.name) },
    })) as Record<string, unknown>
    expect(detail.jumlah_blok).toBeGreaterThan(0)
    expect(detail.jumlah_tanaman).toBeGreaterThan(0)
  })

  it('gis.review_validation memperbarui fitur dan baris Tanaman', async () => {
    const feature = store.tanamanFeatures.find(
      (item) => item.properties.status_validasi === 'Perlu Review',
    )!
    const name = String(feature.properties.name)
    const before = String(feature.properties.status_validasi)

    const result = (await handleMock({
      url: `${API_MODULE_PREFIX}.gis.review_validation`,
      params: { doctype: 'Tanaman', name, keputusan: 'setujui', catatan: 'sesuai' },
    })) as { status_validasi: string }

    expect(result.status_validasi).toBe('Disetujui')
    expect(feature.properties.status_validasi).toBe('Disetujui')
    expect(rowsFor('Tanaman').find((row) => row.name === name)?.status_validasi).toBe('Disetujui')

    // kembalikan status awal agar test lain tidak terpengaruh
    feature.properties.status_validasi = before
    const row = rowsFor('Tanaman').find((item) => item.name === name)
    if (row) row.status_validasi = before
  })

  it('gis.review_validation menolak doctype selain Tanaman', async () => {
    await expect(
      handleMock({
        url: `${API_MODULE_PREFIX}.gis.review_validation`,
        params: { doctype: 'Blok', name: 'BLK-1', keputusan: 'setujui' },
      }),
    ).rejects.toThrow(/Tanaman/i)
  })

  it('insert + set_value Waypoint terlihat di get_features', async () => {
    await handleMock({
      url: 'frappe.client.insert',
      params: {
        doc: {
          doctype: 'Waypoint',
          name: 'WP-UJI',
          kode: 'WP-UJI',
          nama: 'Uji',
          tipe: 'Patok',
          longitude: 100,
          latitude: -2,
        },
      },
    })
    await handleMock({
      url: 'frappe.client.set_value',
      params: {
        doctype: 'Waypoint',
        name: 'WP-UJI',
        fieldname: { longitude: 100.5, latitude: -2.5 },
      },
    })
    const fc = (await handleMock({
      url: `${API_MODULE_PREFIX}.gis.get_features`,
      params: { layer: 'waypoint', bbox: [95, -12, 141, 7], zoom: 15 },
    })) as {
      features: Array<{ geometry: { coordinates: number[] }; properties: Record<string, unknown> }>
    }
    const hit = fc.features.find((item) => item.properties.name === 'WP-UJI')
    expect(hit?.geometry.coordinates).toEqual([100.5, -2.5])
    await handleMock({ url: 'frappe.client.delete', params: { doctype: 'Waypoint', name: 'WP-UJI' } })
  })
})

describe('mock/server monitoring', () => {
  it('get_surveyor_live mengembalikan posisi dan status', async () => {
    const rows = (await handleMock({
      url: 'geotag_das.api.gis.get_surveyor_live',
    })) as Array<Record<string, unknown>>
    expect(rows).toHaveLength(5)
    for (const row of rows) {
      expect(typeof row.surveyor).toBe('string')
      expect(typeof row.nama).toBe('string')
      expect(Array.isArray(row.posisi)).toBe(true)
      expect((row.posisi as number[]).length).toBe(2)
      expect(typeof row.kecepatan).toBe('number')
      expect(typeof row.status_online).toBe('boolean')
    }
  })

  it('get_surveyor_route mengembalikan LineString', async () => {
    const route = (await handleMock({
      url: 'geotag_das.api.gis.get_surveyor_route',
      params: { surveyor: 'SRV-001', tanggal: '2026-11-20' },
    })) as {
      geojson: { features: Array<{ geometry: { type: string; coordinates: unknown[] } }> }
      ringkasan: { jumlah_titik: number }
    }
    expect(route.geojson.features[0].geometry.type).toBe('LineString')
    expect(route.geojson.features[0].geometry.coordinates.length).toBeGreaterThan(1)
    expect(route.ringkasan.jumlah_titik).toBeGreaterThan(0)
  })

  it('get_surveyor_sessions mengembalikan cakupan 7 hari', async () => {
    const result = (await handleMock({
      url: 'geotag_das.api.gis.get_surveyor_sessions',
      params: { surveyor: 'SRV-001', dari: '2026-11-14', sampai: '2026-11-20' },
    })) as { sesi: unknown[]; cakupan: Array<{ tanggal: string }> }
    expect(result.cakupan).toHaveLength(7)
    expect(result.cakupan[0].tanggal).toBe('2026-11-14')
    expect(result.cakupan[6].tanggal).toBe('2026-11-20')
  })

  it('get_surveyor_route menolak surveyor tidak dikenal', async () => {
    await expect(
      handleMock({
        url: 'geotag_das.api.gis.get_surveyor_route',
        params: { surveyor: 'TIDAK-ADA', tanggal: '2026-11-20' },
      }),
    ).rejects.toThrow(/surveyor/i)
  })

  it('Export Job: insert menamai EXP-#### dan status selesai mengisi file_url', async () => {
    const created = (await handleMock({
      url: 'frappe.client.insert',
      params: {
        doc: {
          doctype: 'Export Job',
          tipe: 'Shapefile',
          sk_rehab_das: 'SK-RKP-2026-001',
          periode: 'Semester I 2026',
          status: 'Menunggu',
          progress: 0,
          total: 4,
        },
      },
    })) as Record<string, unknown>
    expect(String(created.name)).toMatch(/^EXP-\d{4}$/)

    let status: Record<string, unknown> = {}
    for (let i = 0; i < 4; i++) {
      status = (await handleMock({
        url: `${API_MODULE_PREFIX}.report.export_status`,
        params: { job_id: created.name },
      })) as Record<string, unknown>
    }
    expect(status.status).toBe('Selesai')
    const list = (await handleMock({
      url: 'frappe.client.get_list',
      params: { doctype: 'Export Job', filters: [['name', '=', created.name]] },
    })) as Array<Record<string, unknown>>
    expect(String(list[0].file_url)).toContain('data:text/plain')
  })

  it('Share WebGIS: insert menamai SHR-#### dan menyimpan token', async () => {
    const created = (await handleMock({
      url: 'frappe.client.insert',
      params: {
        doc: {
          doctype: 'Share WebGIS',
          token: 'pub-baru-abcde',
          judul: 'Peta Baru',
          aktif: 1,
          kedaluwarsa: '',
          layer_aktif: JSON.stringify(['blok']),
          bbox: JSON.stringify([95, -12, 141, 7]),
        },
      },
    })) as Record<string, unknown>
    expect(String(created.name)).toMatch(/^SHR-\d{4}$/)
    expect(created.token).toBe('pub-baru-abcde')

    const revolved = (await handleMock({
      url: 'frappe.client.set_value',
      params: { doctype: 'Share WebGIS', name: created.name, fieldname: { aktif: 0 } },
    })) as Record<string, unknown>
    expect(revolved.aktif).toBe(0)
  })

  it('Share WebGIS: get_public_features hanya mengizinkan layer tautan', async () => {
    await handleMock({
      url: 'frappe.client.insert',
      params: {
        doc: {
          doctype: 'Share WebGIS',
          token: 'pub-publik-abcde',
          judul: 'Peta Publik',
          aktif: 1,
          kedaluwarsa: '',
          layer_aktif: JSON.stringify(['blok']),
          bbox: JSON.stringify([95, -12, 141, 7]),
        },
      },
    })
    const fc = (await handleMock({
      url: `${API_MODULE_PREFIX}.share.get_public_features`,
      params: {
        token: 'pub-publik-abcde',
        layer: 'blok',
        bbox: [95, -12, 141, 7],
        zoom: 8,
      },
    })) as { type: string; features: unknown[] }
    expect(fc.type).toBe('FeatureCollection')
    expect(fc.features.length).toBeGreaterThan(0)

    await expect(
      handleMock({
        url: `${API_MODULE_PREFIX}.share.get_public_features`,
        params: { token: 'pub-publik-abcde', layer: 'petak', zoom: 8 },
      }),
    ).rejects.toThrow(/layer/i)
  })
})
