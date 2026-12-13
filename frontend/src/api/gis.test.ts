import { describe, it, expect, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  methodResource: vi.fn(),
}))
vi.mock('./resource', () => ({ methodResource: mocks.methodResource }))

import {
  importBoundary,
  importStatus,
  getFeatures,
  getFeatureDetail,
  reviewValidation,
} from './gis'

describe('api/gis', () => {
  it('importBoundary memakai endpoint import + kirim metadata', () => {
    const submit = vi.fn()
    mocks.methodResource.mockReturnValue({ submit })
    const resource = importBoundary(new File(['x'], 'bdy.zip'), 'EPSG:4326', 'SK-RKP-2026-001')
    expect(mocks.methodResource).toHaveBeenCalledWith('geotag_das.api.gis.import_boundary')
    expect(resource).toEqual({ submit })
  })

  it('importStatus menunjuk endpoint status + kirim job_id', async () => {
    const submit = vi.fn(async () => ({ job_id: 'IMP-001', status: 'proses', progress: 1, total: 4 }))
    mocks.methodResource.mockReturnValue({ submit })
    const job = await importStatus('IMP-001')
    expect(mocks.methodResource).toHaveBeenCalledWith('geotag_das.api.gis.import_status')
    expect(submit).toHaveBeenCalledWith({ job_id: 'IMP-001' })
    expect(job.status).toBe('proses')
  })

  it('getFeatures menunjuk endpoint + kirim query', () => {
    const submit = vi.fn()
    mocks.methodResource.mockReturnValue({ submit })
    const resource = getFeatures({ layer: 'plant_geotag', bbox: [99, -3, 101, -2], zoom: 11 })
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.gis.get_features',
      expect.any(Function),
    )
    expect(resource).toEqual({ submit })
  })

  it('getFeatureDetail mengirim doctype & name', async () => {
    const submit = vi.fn(async () => ({ name: 'BLK-1', doctype: 'Blok' }))
    mocks.methodResource.mockReturnValue({ submit })
    const detail = await getFeatureDetail('Blok', 'BLK-1')
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.gis.get_feature_detail',
      expect.any(Function),
    )
    expect(detail.doctype).toBe('Blok')
  })

  it('reviewValidation memanggil gis.review_validation dengan payload lengkap', async () => {
    const submit = vi.fn(async () => ({
      doctype: 'Tanaman',
      name: 'T-1',
      status_validasi: 'Disetujui',
    }))
    mocks.methodResource.mockReturnValue({ submit })
    const result = await reviewValidation('Tanaman', 'T-1', 'setujui', 'ok')
    expect(mocks.methodResource).toHaveBeenCalledWith('geotag_das.api.gis.review_validation')
    expect(submit).toHaveBeenCalledWith({
      doctype: 'Tanaman',
      name: 'T-1',
      keputusan: 'setujui',
      catatan: 'ok',
    })
    expect(result.status_validasi).toBe('Disetujui')
  })
})
