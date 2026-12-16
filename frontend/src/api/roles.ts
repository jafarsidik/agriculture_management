export type Capability = 'canWrite' | 'canReview' | 'canAdmin'

/**
 * Pemetaan nama role Frappe → kapabilitas UI.
 * Role AG = role aplikasi (AG Manager, AG Field Officer). Role GIS berasal dari
 * app lain dan tetap dipetakan agar WebGIS kompatibel.
 */
const ROLE_CAPABILITIES: Record<string, Capability[]> = {
  'System Manager': ['canWrite', 'canReview', 'canAdmin'],
  'AG Manager': ['canWrite', 'canReview', 'canAdmin'],
  'AG Field Officer': ['canWrite'],
  'GIS Administrator': ['canWrite', 'canReview'],
  'GIS Analyst': ['canWrite'],
  'Project Manager': ['canReview'],
  Supervisor: ['canReview'],
  Management: [],
}

export function can(roles: string[], capability: Capability): boolean {
  return roles.some((role) => (ROLE_CAPABILITIES[role] ?? []).includes(capability))
}

/** Prioritas peran untuk ringkasan header; paling kaya izin lebih dulu. */
const ROLE_PRIORITY = [
  'System Manager',
  'AG Manager',
  'AG Field Officer',
  'GIS Administrator',
  'GIS Analyst',
  'Project Manager',
  'Supervisor',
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
