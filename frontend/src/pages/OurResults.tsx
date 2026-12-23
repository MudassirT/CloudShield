import { useEffect, useState } from 'react'
import { AlertTriangle, BarChart3, CheckCircle2, Clock, XCircle } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { fetchMetrics, fetchPaperData } from '../lib/api'

export function OurResults() {
  const [metricsState, setMetricsState] = useState<{ ok: boolean; data?: any; detail?: string } | null>(null)
  const [protocol, setProtocol] = useState<any[]>([])

  useEffect(() => {
    fetchMetrics().then(setMetricsState).catch(() => setMetricsState({ ok: false, detail: 'Backend unreachable.' }))
    fetchPaperData().then((p) => setProtocol(p.evaluation_protocol_7_steps || [])).catch(() => {})
  }, [])

  const comparisonRows = metricsState?.ok
    ? [
        {
          model: 'Tier 1 Only',
          macro_f1: metricsState.data.summary_multi_seed.tier1_only.macro_f1.mean,
          mcc: metricsState.data.summary_multi_seed.tier1_only.mcc.mean,
          pr_auc: metricsState.data.summary_multi_seed.tier1_only.pr_auc.mean,
        },
        {
          model: 'Tier 2 Only',
          macro_f1: metricsState.data.summary_multi_seed.tier2_only.macro_f1.mean,
          mcc: metricsState.data.summary_multi_seed.tier2_only.mcc.mean,
          pr_auc: metricsState.data.summary_multi_seed.tier2_only.pr_auc.mean,
        },
        {
          model: 'Two-Tier',
          macro_f1: metricsState.data.summary_multi_seed.two_tier.macro_f1.mean,
          mcc: metricsState.data.summary_multi_seed.two_tier.mcc.mean,
          pr_auc: metricsState.data.summary_multi_seed.two_tier.pr_auc.mean,
        },
      ]
    : []

  const lastSeed = metricsState?.ok ? metricsState.data.last_seed_detail : null
  const perClass = lastSeed?.per_class_two_tier || {}
  const unknown = metricsState?.ok ? metricsState.data.unknown_attack_holdout : null
  const cross = metricsState?.ok ? metricsState.data.cross_dataset_2018_detail : null

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <BarChart3 className="h-6 w-6 text-cyan-400" />
          Our Measured Results (From <code>ml/metrics.json</code> Only)
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Strictly separated from &ldquo;Results reported by other studies&rdquo; on the Research page. No placeholder charts are shown.
        </p>
      </div>

      {!metricsState ? (
        <div className="glass rounded-xl p-6 text-sm text-slate-400">Checking for real metrics…</div>
      ) : !metricsState.ok ? (
        <div className="glass rounded-xl border border-amber-400/40 bg-amber-500/10 p-6 space-y-3">
          <div className="flex items-center gap-2 text-amber-200 font-semibold">
            <AlertTriangle className="h-5 w-5" />
            <span>No measured results yet (honesty rule active)</span>
          </div>
          <p className="text-xs text-amber-100/90">{metricsState.detail}</p>
        </div>
      ) : (
        <div className="space-y-5">
          {/* 3-seed Phase C summary */}
          <div className="glass rounded-xl p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-white">
                3-Seed Summary (Phase C, Seeds: {(metricsState.data.seeds || []).join(', ')})
              </h2>
              <span className="text-[11px] text-slate-400">Original unclamped val-tuned run</span>
            </div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="model" stroke="#cbd5e1" fontSize={12} />
                  <YAxis domain={[0, 1]} stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#071022', borderColor: '#22d3ee55' }} />
                  <Legend />
                  <Bar dataKey="macro_f1" name="Macro-F1" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="mcc" name="MCC" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="pr_auc" name="PR-AUC" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Phase D clamped operating point */}
          {lastSeed && (
            <div className="glass rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-700/60">
                <h2 className="text-sm font-semibold text-white">
                  Phase D — Clamped Operating Point (Last Seed: t1 ≤ 0.30, t2 ≤ 0.50)
                </h2>
                <p className="text-[11px] text-slate-400 mt-0.5">{lastSeed.note || 'Validation-side threshold clamp.'}</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-navy-950/80 text-slate-400">
                    <tr>
                      <th className="px-4 py-2">Pipeline</th>
                      <th className="px-4 py-2">Precision</th>
                      <th className="px-4 py-2">Recall</th>
                      <th className="px-4 py-2">FPR</th>
                      <th className="px-4 py-2">MCC</th>
                      <th className="px-4 py-2">Confusion (TN / FP / FN / TP)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 font-mono">
                    {[
                      { name: 'Tier 1 only (RF)', m: lastSeed.tier1_only },
                      { name: 'Tier 2 only (HGB)', m: lastSeed.tier2_only },
                      { name: 'Two-Tier (live)', m: lastSeed.two_tier },
                    ].map(({ name, m }) => (
                      <tr key={name}>
                        <td className="px-4 py-2 font-sans font-medium text-white">{name}</td>
                        <td className="px-4 py-2 text-cyan-200">{(m.precision * 100).toFixed(2)}%</td>
                        <td className="px-4 py-2 text-cyan-200">{(m.recall * 100).toFixed(2)}%</td>
                        <td className="px-4 py-2 text-amber-200">{(m.fpr * 100).toFixed(2)}%</td>
                        <td className="px-4 py-2 text-white">{m.mcc.toFixed(4)}</td>
                        <td className="px-4 py-2 text-slate-300">
                          {m.confusion_matrix.tn} / {m.confusion_matrix.fp} / {m.confusion_matrix.fn} / {m.confusion_matrix.tp}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Per-class table */}
          {Object.keys(perClass).length > 0 && (
            <div className="glass rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-slate-700/60">
                <h2 className="text-sm font-semibold text-white">Per-Class Performance (Two-Tier, Last Seed)</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-navy-950/80 text-slate-400">
                    <tr>
                      <th className="px-4 py-2">Family</th>
                      <th className="px-4 py-2">Precision</th>
                      <th className="px-4 py-2">Recall</th>
                      <th className="px-4 py-2">F1</th>
                      <th className="px-4 py-2">Support</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800 font-mono">
                    {Object.entries(perClass).map(([fam, vals]: [string, any]) => (
                      <tr key={fam}>
                        <td className="px-4 py-2 font-sans font-medium text-white">{fam}</td>
                        <td className="px-4 py-2 text-slate-200">{(vals.precision * 100).toFixed(2)}%</td>
                        <td className={`px-4 py-2 ${vals.recall >= 0.8 ? 'text-cyan-300' : vals.recall >= 0.3 ? 'text-amber-300' : 'text-red-300'}`}>
                          {(vals.recall * 100).toFixed(2)}%
                        </td>
                        <td className="px-4 py-2 text-slate-200">{(vals.f1 * 100).toFixed(2)}%</td>
                        <td className="px-4 py-2 text-slate-400">{vals.support.toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Cost / Unknown Holdout / Hardware */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="glass rounded-xl p-4 space-y-1">
              <div className="text-slate-400">Cost Formula (Measured)</div>
              <div className="font-mono text-white text-sm">C = c1 + p × c2</div>
              <div className="text-cyan-300 font-mono">
                {metricsState.data.cost_and_latency.two_tier_cost_ms_per_flow.toFixed(4)} ms/flow
              </div>
              <div className="text-slate-400">
                Escalation rate p = {(metricsState.data.cost_and_latency.escalation_rate_p * 100).toFixed(1)}%
              </div>
            </div>

            <div className="glass rounded-xl p-4 space-y-1">
              <div className="text-slate-400">Unknown Holdout ({unknown?.holdout_family || 'Botnet'}, {unknown?.rows || 0} rows)</div>
              <div>
                Recall (p98 strict):{' '}
                <strong className="font-mono text-red-300">
                  {unknown?.recall_with_anomaly_route ? `${(unknown.recall_with_anomaly_route.mean * 100).toFixed(2)}%` : 'N/A'}
                </strong>
              </div>
              {unknown?.recall_high_sensitivity_p90 && (
                <div>
                  Recall (p90 sensitive):{' '}
                  <strong className="font-mono text-amber-300">
                    {(unknown.recall_high_sensitivity_p90.recall_with_anomaly_route_p90 * 100).toFixed(2)}%
                  </strong>
                </div>
              )}
              {unknown?.separability_roc_auc_vs_val_norm && (
                <div className="text-[11px] text-slate-400 pt-1">
                  ROC-AUC vs normal: AE {unknown.separability_roc_auc_vs_val_norm.autoencoder_mse.toFixed(3)} • RF {unknown.separability_roc_auc_vs_val_norm.tier1_rf.toFixed(3)} • ISO {unknown.separability_roc_auc_vs_val_norm.isolation_forest.toFixed(3)}
                </div>
              )}
            </div>

            <div className="glass rounded-xl p-4 space-y-1">
              <div className="text-slate-400">Hardware &amp; Memory</div>
              <div className="text-slate-200">{metricsState.data.hardware.platform}</div>
              <div className="text-slate-300">CPUs: {metricsState.data.hardware.cpu_count}</div>
              <div className="text-slate-300">
                Peak RAM: {metricsState.data.hardware.peak_python_memory_mb} MB
              </div>
            </div>
          </div>

          {/* Cross-Dataset 2018 Honest Drop Panel */}
          {cross && (
            <div className="glass rounded-xl border border-amber-400/30 p-5 space-y-3">
              <h2 className="text-sm font-semibold text-amber-200">
                Cross-Dataset Test — CSE-CIC-IDS2018 ({cross.rows.toLocaleString()} rows)
              </h2>
              <p className="text-xs text-slate-300">{cross.note}</p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs font-mono">
                <div className="rounded-lg bg-navy-950/70 p-3 border border-slate-800">
                  <div className="text-slate-400 font-sans">Tier 1 RF</div>
                  <div className="text-cyan-300 mt-1">ROC-AUC: {cross.separability_roc_auc.tier1_rf.toFixed(4)}</div>
                  <div className="text-slate-300">PR-AUC: {cross.separability_pr_auc.tier1_rf.toFixed(4)}</div>
                </div>
                <div className="rounded-lg bg-navy-950/70 p-3 border border-slate-800">
                  <div className="text-slate-400 font-sans">IsolationForest</div>
                  <div className="text-cyan-300 mt-1">ROC-AUC: {cross.separability_roc_auc.isolation_forest.toFixed(4)}</div>
                  <div className="text-slate-300">PR-AUC: {cross.separability_pr_auc.isolation_forest.toFixed(4)}</div>
                </div>
                <div className="rounded-lg bg-navy-950/70 p-3 border border-red-400/30">
                  <div className="text-slate-400 font-sans">Autoencoder MSE</div>
                  <div className="text-red-300 mt-1">ROC-AUC: {cross.separability_roc_auc.autoencoder_mse.toFixed(4)}</div>
                  <div className="text-slate-300">PR-AUC: {cross.separability_pr_auc.autoencoder_mse.toFixed(4)}</div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 7-step Evaluation Protocol Status */}
      <div className="glass rounded-xl p-5 space-y-3">
        <h2 className="text-sm font-semibold text-white">Paper&apos;s 7-Step Evaluation Protocol — Honest Status</h2>
        <div className="divide-y divide-slate-800 text-xs">
          {protocol.map((step) => {
            const Icon =
              step.status === 'done'
                ? CheckCircle2
                : step.status === 'not_done'
                  ? XCircle
                  : Clock
            const tone =
              step.status === 'done'
                ? 'text-cyan-300'
                : step.status === 'not_done'
                  ? 'text-red-300'
                  : 'text-amber-300'
            return (
              <div key={step.step} className="py-2.5 flex items-start gap-3">
                <Icon className={`h-4 w-4 shrink-0 mt-0.5 ${tone}`} />
                <div className="space-y-0.5">
                  <div className="font-medium text-white">
                    Step {step.step}: {step.label}
                  </div>
                  <div className="text-slate-400">{step.note}</div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
