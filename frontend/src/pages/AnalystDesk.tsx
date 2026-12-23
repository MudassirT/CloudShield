import { useEffect, useState } from 'react'
import { Check, Eye, ShieldAlert, Sliders, X } from 'lucide-react'
import { GlossaryTooltip } from '../components/GlossaryTooltip'
import { fetchAlerts, submitAlertFeedback, updateTenant } from '../lib/api'
import type { AlertItem, AudienceMode, Tenant } from '../lib/types'

export function AnalystDesk({
  mode,
  tenants,
  onTenantsChange,
}: {
  mode: AudienceMode
  tenants: Tenant[]
  onTenantsChange: (next: Tenant[]) => void
}) {
  const [alerts, setAlerts] = useState<AlertItem[]>([])
  const [error, setError] = useState<string | null>(null)
  const [savingId, setSavingId] = useState<number | null>(null)

  const loadAlerts = async () => {
    try {
      setError(null)
      const data = await fetchAlerts(100)
      setAlerts(data)
    } catch {
      setError('Backend unreachable. Start FastAPI on port 8000 to view SQLite alerts.')
    }
  }

  useEffect(() => {
    loadAlerts()
  }, [])

  const handleThreshold = async (tenant: Tenant, value: number) => {
    try {
      const updated = await updateTenant(tenant.id, value, tenant.shadow_mode)
      onTenantsChange(tenants.map((t) => (t.id === updated.id ? updated : t)))
    } catch {
      setError('Could not save tenant threshold.')
    }
  }

  const handleShadowToggle = async (tenant: Tenant) => {
    try {
      const updated = await updateTenant(tenant.id, tenant.threshold, !tenant.shadow_mode)
      onTenantsChange(tenants.map((t) => (t.id === updated.id ? updated : t)))
    } catch {
      setError('Could not update shadow mode.')
    }
  }

  const handleFeedback = async (alertId: number, verdict: 'correct' | 'false_alarm') => {
    setSavingId(alertId)
    try {
      const updated = await submitAlertFeedback(alertId, verdict)
      setAlerts((prev) => prev.map((a) => (a.id === updated.id ? updated : a)))
    } catch {
      setError('Failed to save analyst feedback.')
    } finally {
      setSavingId(null)
    }
  }

  const correctCount = alerts.filter((a) => a.feedback === 'correct').length
  const falseAlarmCount = alerts.filter((a) => a.feedback === 'false_alarm').length

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <ShieldAlert className="h-6 w-6 text-amber-400" />
            <span>{mode === 'simple' ? 'Analyst Desk (Officer Review)' : 'Analyst Desk — Shadow Mode & Feedback'}</span>
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            All alerts run in <GlossaryTooltip term="Shadow Mode" /> by default (alerts only, nothing blocked). Tenant names are simulated.
          </p>
        </div>
        <button
          onClick={loadAlerts}
          className="rounded-lg border border-cyan-400/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
        >
          Refresh Queue
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-amber-400/40 bg-amber-500/10 p-3 text-xs text-amber-200">
          {error}
        </div>
      )}

      {/* Per-tenant threshold controls */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {tenants.map((t) => {
          const strictness = t.threshold < 0.35 ? 'High alert (more false alarms, fewer missed attacks)' : t.threshold > 0.6 ? 'Quiet (fewer false alarms, more missed attacks)' : 'Balanced'
          return (
            <div key={t.id} className="glass rounded-xl p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-sm font-semibold text-white">{t.name}</div>
                  <div className="text-[11px] text-cyan-300 mt-0.5">{t.service_model} service model</div>
                </div>
                <button
                  onClick={() => handleShadowToggle(t)}
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium border ${
                    t.shadow_mode
                      ? 'border-amber-400/40 bg-amber-500/15 text-amber-200'
                      : 'border-red-400/40 bg-red-500/15 text-red-200'
                  }`}
                >
                  <Eye className="h-3 w-3" />
                  {t.shadow_mode ? 'Shadow ON' : 'Alert+Flag'}
                </button>
              </div>
              <label className="block text-xs text-slate-300">
                <span className="flex items-center justify-between mb-1">
                  <span className="inline-flex items-center gap-1">
                    <Sliders className="h-3.5 w-3.5 text-cyan-400" />
                    Threshold
                  </span>
                  <span className="font-mono text-cyan-200">{t.threshold.toFixed(2)}</span>
                </span>
                <input
                  type="range"
                  min={0.1}
                  max={0.9}
                  step={0.05}
                  value={t.threshold}
                  onChange={(e) => handleThreshold(t, Number(e.target.value))}
                  className="w-full accent-cyan-400"
                />
              </label>
              <div className="text-[11px] text-slate-400">{strictness}</div>
            </div>
          )
        })}
      </div>

      {/* Feedback Summary */}
      <div className="flex flex-wrap gap-3 text-xs">
        <div className="glass rounded-lg px-3 py-2">
          Total alerts: <strong className="text-white">{alerts.length}</strong>
        </div>
        <div className="glass rounded-lg px-3 py-2">
          Marked correct: <strong className="text-cyan-300">{correctCount}</strong>
        </div>
        <div className="glass rounded-lg px-3 py-2">
          Marked false alarm: <strong className="text-amber-300">{falseAlarmCount}</strong>
        </div>
      </div>

      {/* Alert Queue */}
      <div className="glass rounded-xl overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-700/60 text-sm font-semibold text-white">
          SQLite Alert Queue
        </div>
        {alerts.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">
            No alerts stored yet. Replay attack flows in the Live Lab after training the model to populate this queue.
          </div>
        ) : (
          <div className="divide-y divide-slate-800 max-h-[480px] overflow-auto">
            {alerts.map((a) => (
              <div key={a.id} className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="space-y-1 text-xs min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-red-300">{a.predicted_family}</span>
                    <span className="text-slate-400">true: {a.true_label}</span>
                    <span className="rounded bg-navy-800 px-2 py-0.5 text-slate-300 font-mono">
                      {a.tenant_id}
                    </span>
                    {a.mitre_id && (
                      <span className="rounded bg-red-500/15 border border-red-400/30 px-2 py-0.5 text-red-200 font-mono">
                        {a.mitre_id}
                      </span>
                    )}
                    {a.shadow_mode && (
                      <span className="rounded bg-amber-500/15 px-2 py-0.5 text-amber-200">
                        Shadow only
                      </span>
                    )}
                  </div>
                  <p className="text-slate-300 truncate">{a.explanation}</p>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <button
                    disabled={savingId === a.id}
                    onClick={() => handleFeedback(a.id, 'correct')}
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs border transition ${
                      a.feedback === 'correct'
                        ? 'border-cyan-400 bg-cyan-500/20 text-cyan-100'
                        : 'border-slate-700 bg-navy-900 text-slate-300 hover:border-cyan-400/50'
                    }`}
                  >
                    <Check className="h-3.5 w-3.5" /> Correct
                  </button>
                  <button
                    disabled={savingId === a.id}
                    onClick={() => handleFeedback(a.id, 'false_alarm')}
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs border transition ${
                      a.feedback === 'false_alarm'
                        ? 'border-amber-400 bg-amber-500/20 text-amber-100'
                        : 'border-slate-700 bg-navy-900 text-slate-300 hover:border-amber-400/50'
                    }`}
                  >
                    <X className="h-3.5 w-3.5" /> False alarm
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
