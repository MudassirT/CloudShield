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
          <pre className="rounded-lg bg-navy-950 p-3 text-xs text-cyan-200 overflow-x-auto border border-slate-700">
{`# 1. Place CICIDS2017 CSVs in data/raw/cicids2017/
# 2. (Optional) Place CSE-CIC-IDS2018 CSV(s) in data/raw/cse-cic-ids2018/
python ml/prepare_data.py --max-rows-per-file 100000 --holdout-family Botnet
python ml/train_evaluate.py --seeds 42 100 2026`}
          </pre>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="glass rounded-xl p-4 space-y-3">
            <h2 className="text-sm font-semibold text-white">Tier 1 vs. Tier 2 vs. Two-Tier (Mean across seeds)</h2>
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
              <div className="text-slate-400">Unknown Attack Holdout Recall</div>
              <div>
                Without anomaly route:{' '}
                <strong className="font-mono text-red-300">
                  {metricsState.data.unknown_attack_holdout.recall_without_anomaly_route
                    ? `${(metricsState.data.unknown_attack_holdout.recall_without_anomaly_route.mean * 100).toFixed(1)}%`
                    : 'N/A'}
                </strong>
              </div>
              <div>
                With anomaly route:{' '}
                <strong className="font-mono text-cyan-300">
                  {metricsState.data.unknown_attack_holdout.recall_with_anomaly_route
                    ? `${(metricsState.data.unknown_attack_holdout.recall_with_anomaly_route.mean * 100).toFixed(1)}%`
                    : 'N/A'}
                </strong>
              </div>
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
