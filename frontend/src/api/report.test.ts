import { describe, it, expect, vi, beforeEach } from 'vitest'

const mocks = vi.hoisted(() => ({
  insertResource: vi.fn(),
  methodResource: vi.fn(),
}))

vi.mock('./resource', () => ({
  insertResource: mocks.insertResource,
  methodResource: mocks.methodResource,
}))

import {
  EXPORT_JOB_LIST,
  EXPORT_TYPE_OPTIONS,
  PERIODE_OPTIONS,
  createExport,
  exportStatus,
} from './report'

describe('api/report', () => {
  beforeEach(() => {
    mocks.insertResource.mockReset()
    mocks.methodResource.mockReset()
  })

  it('konfigurasi daftar Export Job', () => {
    expect(EXPORT_JOB_LIST.doctype).toBe('Export Job')
    expect(EXPORT_JOB_LIST.orderBy).toBe('creation desc')
    expect(EXPORT_JOB_LIST.columns.map((c) => c.key)).toEqual([
      'name',
      'sk_rehab_das',
      'periode',
      'tipe',
      'status',
      'progress',
      'creation',
    ])
    expect(EXPORT_JOB_LIST.selects?.[0].field).toBe('status')
  })

  it('opsi tipe & periode', () => {
    expect(EXPORT_TYPE_OPTIONS.map((o) => o.value)).toEqual(['Shapefile', 'File GDB', 'GeoPDF'])
    expect(PERIODE_OPTIONS[0].value).toBe('Semester I 2026')
  })

  it('createExport insert ke doctype Export Job dengan status Menunggu', () => {
    const submit = vi.fn()
    mocks.insertResource.mockReturnValue({ submit })
    createExport({ tipe: 'GeoPDF', sk_rehab_das: 'SK-RKP-2026-001', periode: 'Semester I 2026' })
    expect(mocks.insertResource).toHaveBeenCalledWith('Export Job')
    expect(submit).toHaveBeenCalledWith({
      tipe: 'GeoPDF',
      sk_rehab_das: 'SK-RKP-2026-001',
      periode: 'Semester I 2026',
      status: 'Menunggu',
      progress: 0,
      total: 4,
    })
  })

  it('exportStatus menunjuk endpoint report.export_status dengan job_id', () => {
    mocks.methodResource.mockReturnValue({ submit: vi.fn() })
    exportStatus('EXP-0001')
    expect(mocks.methodResource).toHaveBeenCalledWith(
      'geotag_das.api.report.export_status',
      expect.any(Function),
    )
    const makeParams = mocks.methodResource.mock.calls[0][1] as () => unknown
    expect(makeParams()).toEqual({ job_id: 'EXP-0001' })
  })
})