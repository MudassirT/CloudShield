import { useState } from 'react'
import { HelpCircle } from 'lucide-react'

const GLOSSARY: Record<string, string> = {
  'Tier 1': 'Quick walk-through scanner (Random Forest). Checks every flow fast to spot anything risky.',
  'Tier 2': 'Detailed bag check (Boosted Trees + Autoencoder). Inspects only suspicious or unusual flows.',
  'Autoencoder': 'A model trained only on normal traffic. Anything it struggles to rebuild looks unfamiliar.',
  'SHAP': 'A method that shows which clues in a network flow pushed the detector toward an alert.',
  'MCC': 'Matthews Correlation Coefficient (-1 to +1). Stays honest even when attacks are rare.',
  'FPR': 'False Positive Rate: how often normal traffic triggers a wrong alarm.',
  'PR-AUC': 'Precision-Recall Area Under Curve. Better than accuracy for rare attacks.',
  'Shadow Mode': 'Alerts are recorded for a human analyst to review, but NO traffic is blocked.',
  'Anomaly Route': 'Backup check that sends unusual flows to Tier 2 even if Tier 1 called them normal.',
  'MITRE ATT&CK': 'A public catalogue of real attacker techniques (like T1498 for network floods).',
}

export function GlossaryTooltip({ term }: { term: string }) {
  const [open, setOpen] = useState(false)
  const text = GLOSSARY[term]
  if (!text) return <span>{term}</span>

  return (
    <span className="relative inline-flex items-center gap-1">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        className="inline-flex items-center gap-1 border-b border-dotted border-cyan-400/70 text-cyan-200 hover:text-cyan-100 focus:outline-none focus:ring-2 focus:ring-cyan-400 rounded"
        aria-label={`Explain ${term}`}
      >
        <span>{term}</span>
        <HelpCircle className="h-3.5 w-3.5 text-cyan-400" aria-hidden="true" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-1/2 z-50 mb-2 w-64 -translate-x-1/2 rounded-lg border border-cyan-400/30 bg-navy-900 p-2.5 text-xs text-slate-200 shadow-xl"
        >
          {text}
        </span>
      )}
    </span>
  )
}
