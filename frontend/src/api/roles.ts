export type Capability = 'canWrite' | 'canReview' | 'canAdmin'

/**
 * Pemetaan nama role Frappe → kapabilitas UI. Nama role diasumsikan dan harus
 * dikonfirmasi ke backend — lihat `docs/ASSUMPTIONS.md`. Role GIS dibuat oleh
 * patch `hse_qita.patches.v1_0.add_gis_roles`. Role yang tidak dikenal / daftar
 * kosong diperlakukan read-only (tanpa kapabilitas apa pun).
 */
const ROLE_CAPABILITIES: Record<string, Capability[]> = {
  'System Manager': ['canWrite', 'canReview', 'canAdmin'],
  'Master Admin': ['canWrite', 'canReview', 'canAdmin'],
  Admin: ['canWrite', 'canReview'],
  'GIS Administrator': ['canWrite', 'canReview'],
  'GIS Analyst': ['canWrite'],
  'Project Manager': ['canReview'],
  Supervisor: ['canReview'],
  Surveyor: ['canWrite'],
  Konsultan: [],
  Management: [],
}

export function can(roles: string[], capability: Capability): boolean {
  return roles.some((role) => (ROLE_CAPABILITIES[role] ?? []).includes(capability))
}

/** Prioritas peran untuk ringkasan header; paling kaya izin lebih dulu. */
const ROLE_PRIORITY = [
  'System Manager',
  'Master Admin',
  'Admin',
  'GIS Administrator',
  'GIS Analyst',
  'Surveyor',
  'Project Manager',
  'Supervisor',
  'Konsultan',
  'Management',
]

/**
 * Ringkas daftar role jadi satu label ramah untuk header. Di situs Frappe
 * nyata seorang pengguna bisa punya puluhan role (`Report User`, `Script
 * Manager`, …); menampilkan semuanya membuat header berantakan. Kita ambil
 * peran yang dikenal dengan hak akses tertinggi, lalu sebutkan sisanya.
 */
export function roleSummary(roles: string[]): string {
  if (!roles.length) return 'Tanpa role'
  const known = ROLE_PRIORITY.filter((role) => roles.includes(role))
  if (!known.length) return 'Pengguna'
  const [primary, ...rest] = known
  return rest.length ? `${primary} +${rest.length} lainnya` : primary
}

export interface MenuItem {
  label: string
  route: string
  cap?: Capability
}

const MENU: MenuItem[] = [
  { label: 'Dashboard', route: '/dashboard' },
  { label: 'Entitas Perusahaan', route: '/entitas' },
  { label: 'SK IPPKH', route: '/sk-ippkh' },
  { label: 'SK Rehab DAS', route: '/sk-rehab' },
  { label: 'Surveyor & Penugasan', route: '/surveyor' },
  { label: 'Laporan', route: '/laporan' },
  { label: 'Share WebGIS', route: '/share' },
  { label: 'WebGIS', route: '/webgis' },
  { label: 'Monitoring Surveyor', route: '/monitoring' },
  { label: 'Ticketing', route: '/ticketing' },
]

/** Menu yang boleh dilihat untuk daftar role tertentu. */
export function menuForRoles(roles: string[]): MenuItem[] {
  return MENU.filter((item) => !item.cap || can(roles, item.cap))
}
