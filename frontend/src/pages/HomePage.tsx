import { ArrowRight, Layers, ShieldCheck, Sparkles, TriangleAlert } from 'lucide-react'
import { NetworkGlobeHero } from '../components/NetworkGlobeHero'
import { WhosWhoPanel } from '../components/WhosWhoPanel'
import type { AudienceMode, PageId } from '../lib/types'

export function HomePage({
  mode,
  onNavigate,
}: {
  mode: AudienceMode
  onNavigate: (page: PageId) => void
}) {
  const steps =
    mode === 'simple'
      ? [
          { title: '1. The Shared Cloud', body: 'Many companies share one cloud building — like many passengers using the same airport.' },
          { title: '2. Trouble Arrives', body: 'Floods, port scans, or stolen passwords hide inside normal everyday traffic.' },
          { title: '3. Quick Walk-Through (Tier 1)', body: 'A fast scanner checks every flow quickly. Safe traffic passes right through.' },
          { title: '4. Detailed Bag Check (Tier 2)', body: 'Only suspicious or unusual flows go to the slower, deeper check — keeping delay low.' },
        ]
      : [
          { title: '1. Multi-Tenant Cloud', body: 'Shared infrastructure widens the attack surface; static signatures miss novel attacks.' },
          { title: '2. Recorded Flow Replay', body: 'CICIDS2017 & CSE-CIC-IDS2018 flows are cleaned (Engelen et al., 2021) and split chronologically.' },
          { title: '3. Tier 1 + Anomaly Route', body: 'Random Forest tuned for high recall plus an IsolationForest trained on normal flows only.' },
          { title: '4. Tier 2 + Explainability', body: 'HistGradientBoosting + PyTorch Autoencoder, SHAP clues, verified MITRE ATT&CK IDs, Shadow Mode.' },
        ]

  return (
    <div className="space-y-8">
      <section className="glass rounded-2xl p-6 md:p-10 relative overflow-hidden">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-center">
          <div className="lg:col-span-2 space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3 py-1 text-xs text-cyan-200">
              <Sparkles className="h-3.5 w-3.5" />
              Research Prototype • BS CS / DevOps Project
            </div>
            <h1 className="text-3xl md:text-4xl font-bold text-white max-w-3xl leading-tight">
              {mode === 'simple'
                ? 'Airport-style security for shared cloud networks — explained in 60 seconds.'
                : 'CloudShield: Two-Tier ML Intrusion Detection Prototype'}
            </h1>
            <p className="text-sm md:text-base text-slate-300 max-w-2xl leading-relaxed">
              {mode === 'simple'
                ? 'Instead of making every harmless visitor wait in the slow bag-check line, CloudShield screens fast first and sends only risky or unusual traffic to the deep check.'
                : 'Interactive prototype of the conceptual tiered architecture proposed in "Cloud-Based Intrusion Detection Using Machine Learning: A Systematic Review, Comparative Analysis, and Research Roadmap."'}
            </p>

            <div className="flex flex-wrap gap-3 pt-1">
              <button
                onClick={() => onNavigate('live-lab')}
                className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-5 py-2.5 text-sm font-semibold text-navy-950 hover:bg-cyan-400 transition"
              >
                <ShieldCheck className="h-4 w-4" />
                Open Live Lab
                <ArrowRight className="h-4 w-4" />
              </button>
              <button
                onClick={() => onNavigate('why-accuracy-lies')}
                className="inline-flex items-center gap-2 rounded-lg border border-slate-600 bg-navy-900 px-5 py-2.5 text-sm font-medium text-slate-100 hover:border-cyan-400/50 transition"
              >
                <TriangleAlert className="h-4 w-4 text-amber-400" />
                Why 97% Accuracy Lies
              </button>
            </div>
          </div>

          <div className="hidden sm:flex justify-center">
            <NetworkGlobeHero />
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {steps.map((s) => (
          <div key={s.title} className="glass rounded-xl p-4 space-y-2">
            <Layers className="h-5 w-5 text-cyan-400" />
            <h2 className="text-sm font-semibold text-white">{s.title}</h2>
            <p className="text-xs text-slate-300 leading-relaxed">{s.body}</p>
          </div>
        ))}
      </section>

      <WhosWhoPanel />
    </div>
  )
}
