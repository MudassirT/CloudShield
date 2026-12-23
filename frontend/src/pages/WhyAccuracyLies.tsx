import { useState } from 'react'
import { AlertTriangle, Calculator } from 'lucide-react'
import { GlossaryTooltip } from '../components/GlossaryTooltip'
import type { AudienceMode } from '../lib/types'

export function WhyAccuracyLies({ mode }: { mode: AudienceMode }) {
  // Default values match the paper's exact Section IV.B example: TP 40, FN 10, FP 20, TN 930
  const [tp, setTp] = useState(40)
  const [fn, setFn] = useState(10)
  const [fp, setFp] = useState(20)
  const [tn, setTn] = useState(930)
  const [dailyFprPct, setDailyFprPct] = useState(2.1)

  const total = tp + fn + fp + tn || 1
  const accuracy = ((tp + tn) / total) * 100
  const precision = tp + fp > 0 ? (tp / (tp + fp)) * 100 : 0
  const recall = tp + fn > 0 ? (tp / (tp + fn)) * 100 : 0
  const fpr = fp + tn > 0 ? (fp / (fp + tn)) * 100 : 0
  const mccDenom = Math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
  const mcc = mccDenom > 0 ? (tp * tn - fp * fn) / mccDenom : 0
  const falseAlertsPerDay = Math.round(1_000_000 * (dailyFprPct / 100))

  const resetPaper = () => {
    setTp(40)
    setFn(10)
    setFp(20)
    setTn(930)
    setDailyFprPct(2.1)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Calculator className="h-6 w-6 text-amber-400" />
            Why Accuracy Lies
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            {mode === 'simple'
              ? 'When almost every passenger is safe, a lazy guard who says "everyone is safe!" still scores 95% accuracy — and misses every attack.'
              : 'Interactive reproduction of paper Section IV.B illustrative example (not a measured benchmark).'}
          </p>
        </div>
        <button
          onClick={resetPaper}
          className="rounded-lg border border-cyan-400/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
        >
          Reset to Paper Example
        </button>
      </div>

      {/* Live metrics */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: 'Accuracy', value: `${accuracy.toFixed(1)}%`, note: 'Can mislead!' },
          { label: 'Precision', value: `${precision.toFixed(1)}%`, note: 'True alarms / all alarms' },
          { label: 'Recall', value: `${recall.toFixed(1)}%`, note: 'Caught attacks' },
          { label: 'FPR', value: `${fpr.toFixed(1)}%`, note: 'Wrong alarms on normal' },
          { label: 'MCC', value: mcc.toFixed(3), note: 'Honest balance score' },
        ].map((m) => (
          <div key={m.label} className="glass rounded-xl p-4">
            <div className="text-xs text-slate-400">
              {m.label === 'MCC' || m.label === 'FPR' ? <GlossaryTooltip term={m.label} /> : m.label}
            </div>
            <div className="text-2xl font-bold text-white font-mono mt-1">{m.value}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">{m.note}</div>
          </div>
        ))}
      </div>

      {/* Confusion matrix sliders */}
      <div className="glass rounded-xl p-5 grid grid-cols-1 md:grid-cols-2 gap-5">
        {[
          { label: 'True Positives (TP) — Attacks caught', val: tp, set: setTp, max: 200, color: 'accent-cyan-400' },
          { label: 'False Negatives (FN) — Attacks missed', val: fn, set: setFn, max: 200, color: 'accent-red-400' },
          { label: 'False Positives (FP) — Normal flagged wrongly', val: fp, set: setFp, max: 200, color: 'accent-amber-400' },
          { label: 'True Negatives (TN) — Normal cleared safely', val: tn, set: setTn, max: 2000, color: 'accent-cyan-400' },
        ].map((item) => (
          <label key={item.label} className="block text-xs space-y-1.5">
            <div className="flex justify-between">
              <span className="text-slate-200">{item.label}</span>
              <span className="font-mono text-white font-semibold">{item.val}</span>
            </div>
            <input
              type="range"
              min={0}
              max={item.max}
              value={item.val}
              onChange={(e) => item.set(Number(e.target.value))}
              className={`w-full ${item.color}`}
            />
          </label>
        ))}
      </div>

      {/* 1,000,000 flows/day scale slider */}
      <div className="glass rounded-xl p-5 space-y-4">
        <div className="flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-semibold text-white">False Alerts per Day at 1,000,000 Normal Flows</h2>
            <p className="text-xs text-slate-300 mt-1">
              A tiny <GlossaryTooltip term="FPR" /> looks harmless on a small test, but at cloud scale it overwhelms human analysts.
            </p>
          </div>
        </div>

        <label className="block text-xs space-y-2">
          <div className="flex justify-between">
            <span className="text-slate-300">False Positive Rate (FPR %)</span>
            <span className="font-mono text-amber-300 font-semibold">{dailyFprPct.toFixed(2)}%</span>
          </div>
          <input
            type="range"
            min={0.01}
            max={5}
            step={0.01}
            value={dailyFprPct}
            onChange={(e) => setDailyFprPct(Number(e.target.value))}
            className="w-full accent-amber-400"
          />
        </label>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-navy-950/70 border border-amber-400/30 p-4">
          <div>
            <div className="text-xs text-slate-400">Wrong alarms per day</div>
            <div className="text-3xl font-bold font-mono text-amber-300">
              {falseAlertsPerDay.toLocaleString()}
            </div>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setDailyFprPct(2.1)}
              className="rounded-lg border border-red-400/40 bg-red-500/10 px-3 py-1.5 text-xs text-red-200"
            >
              Try 2.1% (~21,000)
            </button>
            <button
              onClick={() => setDailyFprPct(0.02)}
              className="rounded-lg border border-cyan-400/40 bg-cyan-500/10 px-3 py-1.5 text-xs text-cyan-200"
            >
              Try 0.02% (~200)
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
