import { AlertTriangle, CheckCircle2, ExternalLink, ShieldAlert, X } from 'lucide-react'
import type { AudienceMode, FlowEvent } from '../lib/types'

export function FlowInspector({
  flow,
  mode,
  onClose,
}: {
  flow: FlowEvent | null
  mode: AudienceMode
  onClose: () => void
}) {
  if (!flow) return null
  const isWrong =
    flow.true_label &&
    flow.predicted_family &&
    !flow.predicted_family.startsWith('Unscored') &&
    ((flow.true_label === 'Normal') !== (flow.predicted_family === 'Normal'))

  return (
    <div className="glass rounded-xl p-4 space-y-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white">
            {mode === 'simple' ? 'Inspection Ticket' : 'Flow Inspector'}
          </h3>
          <p className="text-xs text-slate-400">
            Recorded dataset replay • Tenant: {flow.tenant_id || 'unknown'}
          </p>
        </div>
        <button
          onClick={onClose}
          className="rounded-lg p-1 text-slate-400 hover:bg-navy-800 hover:text-white"
          aria-label="Close inspector"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs">
        <div className="rounded-lg bg-navy-950/70 p-2.5 border border-slate-700/50">
          <div className="text-slate-400">True label</div>
          <div className="font-semibold text-slate-100 mt-0.5">{flow.true_label}</div>
        </div>
        <div className="rounded-lg bg-navy-950/70 p-2.5 border border-slate-700/50">
          <div className="text-slate-400">Detector verdict</div>
          <div className="font-semibold text-white mt-0.5 flex items-center gap-1">
            {flow.is_alert ? (
              <ShieldAlert className="h-3.5 w-3.5 text-red-400" />
            ) : (
              <CheckCircle2 className="h-3.5 w-3.5 text-cyan-400" />
            )}
            <span>{flow.predicted_family}</span>
          </div>
        </div>
        <div className="rounded-lg bg-navy-950/70 p-2.5 border border-slate-700/50">
          <div className="text-slate-400">
            {mode === 'simple' ? 'Quick scanner score' : 'Tier 1 RF score'}
          </div>
          <div className="font-mono text-cyan-200 mt-0.5">
            {(flow.tier1_score ?? 0).toFixed(3)}
          </div>
        </div>
        <div className="rounded-lg bg-navy-950/70 p-2.5 border border-slate-700/50">
          <div className="text-slate-400">
            {mode === 'simple' ? 'Bag check score' : 'Tier 2 HGB score'}
          </div>
          <div className="font-mono text-amber-200 mt-0.5">
            {flow.tier2_score != null ? flow.tier2_score.toFixed(3) : 'Not escalated'}
          </div>
        </div>
      </div>

      {isWrong && (
        <div className="flex items-center gap-2 rounded-lg border border-amber-400/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>Mistake shown honestly: detector disagreed with the dataset label.</span>
        </div>
      )}

      <div className="text-xs space-y-1">
        <div className="text-slate-400 font-medium">Plain explanation</div>
        <p className="text-slate-200 bg-navy-950/60 rounded-lg p-2.5 border border-slate-700/40">
          {flow.explanation}
        </p>
      </div>

      {flow.mitre_id && (
        <div className="text-xs flex items-center justify-between rounded-lg bg-navy-950/60 p-2.5 border border-red-400/30">
          <div>
            <span className="text-slate-400">MITRE ATT&CK: </span>
            <span className="font-mono text-red-300">{flow.mitre_id}</span>{' '}
            <span className="text-slate-200">{flow.mitre_name}</span>
          </div>
          {flow.mitre_url && (
            <a
              href={flow.mitre_url}
              target="_blank"
              rel="noreferrer"
              className="text-cyan-300 hover:underline inline-flex items-center gap-1"
            >
              Verify <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
      )}

      {flow.features && Object.keys(flow.features).length > 0 && (
        <div className="text-xs">
          <div className="text-slate-400 font-medium mb-1">Sample flow features</div>
          <div className="max-h-40 overflow-auto rounded-lg bg-navy-950/60 border border-slate-700/40 divide-y divide-slate-800">
            {Object.entries(flow.features).map(([k, v]) => (
              <div key={k} className="flex justify-between px-2.5 py-1.5 font-mono">
                <span className="text-slate-400 truncate pr-2">{k}</span>
                <span className="text-slate-100">{Number(v).toFixed(2)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
