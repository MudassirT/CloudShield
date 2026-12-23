import type { AlertItem, SystemStatus, Tenant } from './types'

export const API_BASE =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const WS_REPLAY_URL =
  API_BASE.replace(/^http/, 'ws') + '/ws/replay'

export async function fetchStatus(): Promise<SystemStatus> {
  const res = await fetch(`${API_BASE}/api/status`)
  if (!res.ok) throw new Error('Backend unreachable')
  return res.json()
}

export async function fetchTenants(): Promise<Tenant[]> {
  const res = await fetch(`${API_BASE}/api/tenants`)
  if (!res.ok) throw new Error('Failed to load tenants')
  return res.json()
}

export async function updateTenant(
  id: string,
  threshold: number,
  shadow_mode?: boolean,
): Promise<Tenant> {
  const res = await fetch(`${API_BASE}/api/tenants/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ threshold, shadow_mode }),
  })
  if (!res.ok) throw new Error('Failed to update tenant')
  return res.json()
}

export async function fetchAlerts(limit = 100): Promise<AlertItem[]> {
  const res = await fetch(`${API_BASE}/api/alerts?limit=${limit}`)
  if (!res.ok) throw new Error('Failed to load alerts')
  return res.json()
}

export async function submitAlertFeedback(
  alertId: number,
  verdict: 'correct' | 'false_alarm',
  note?: string,
): Promise<AlertItem> {
  const res = await fetch(`${API_BASE}/api/alerts/${alertId}/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ verdict, note }),
  })
  if (!res.ok) throw new Error('Failed to save feedback')
  return res.json()
}

export async function fetchPaperData(): Promise<any> {
  const res = await fetch(`${API_BASE}/api/paper`)
  if (!res.ok) throw new Error('Failed to load paper data')
  return res.json()
}

export async function fetchMetrics(): Promise<{ ok: boolean; data?: any; detail?: string }> {
  const res = await fetch(`${API_BASE}/api/metrics`)
  if (res.status === 404) {
    const body = await res.json()
    return { ok: false, detail: body.detail }
  }
  if (!res.ok) return { ok: false, detail: 'Unable to fetch metrics.' }
  return { ok: true, data: await res.json() }
}
