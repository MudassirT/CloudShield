import { useEffect, useState } from 'react'
import { BookOpen, Compass } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { fetchPaperData } from '../lib/api'

export function ResearchPage() {
  const [paper, setPaper] = useState<any | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selectedSituation, setSelectedSituation] = useState(0)

  useEffect(() => {
    fetchPaperData()
      .then(setPaper)
      .catch(() => setError('Backend unreachable. Start FastAPI on port 8000 to load cited paper data.'))
  }, [])

  if (error) {
    return (
      <div className="glass rounded-xl p-6 text-sm text-amber-200">{error}</div>
    )
  }
  if (!paper) {
    return (
      <div className="glass rounded-xl p-6 text-sm text-slate-400">Loading cited paper data…</div>
    )
  }

  const startRows = paper.table_6_where_to_start.rows
  const picked = startRows[selectedSituation]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <BookOpen className="h-6 w-6 text-cyan-400" />
          Research Summary ({paper.corpus_summary.unique_studies} Studies, {paper.corpus_summary.years_span})
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Source: <em>{paper.title}</em> — {paper.author}. {paper.corpus_summary.pct_2025_2026}% of reviewed studies are from 2025–2026.
        </p>
      </div>

      {/* Charts: Category & Year */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass rounded-xl p-4 space-y-3">
          <h2 className="text-sm font-semibold text-white">Table I — Studies by Category</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={paper.table_1_corpus_by_category} layout="vertical" margin={{ left: 20, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="category" stroke="#cbd5e1" fontSize={10} width={150} />
                <Tooltip contentStyle={{ backgroundColor: '#071022', borderColor: '#22d3ee55' }} />
                <Bar dataKey="count" fill="#22d3ee" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass rounded-xl p-4 space-y-3">
          <h2 className="text-sm font-semibold text-white">Studies by Publication Year</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={paper.studies_by_year}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="year" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#071022', borderColor: '#22d3ee55' }} />
                <Bar dataKey="count" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Four-axis taxonomy */}
      <div className="glass rounded-xl p-4 space-y-3">
        <h2 className="text-sm font-semibold text-white">Four-Axis Taxonomy</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          {paper.taxonomy_four_axes.map((t: any) => (
            <div key={t.axis} className="rounded-lg border border-slate-700/60 bg-navy-950/60 p-3">
              <div className="font-semibold text-cyan-200 mb-1.5">{t.axis}</div>
              <div className="flex flex-wrap gap-1.5">
                {t.values.map((v: string) => (
                  <span key={v} className="rounded bg-navy-800 px-2 py-0.5 text-slate-200">{v}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Table III: Reported results by OTHER studies */}
      <div className="glass rounded-xl overflow-hidden">
        <div className="px-4 py-3 border-b border-amber-400/30 bg-amber-500/10">
          <h2 className="text-sm font-semibold text-amber-100">
            Table III — {paper.table_3_reported_results.section_label}
          </h2>
          <p className="text-[11px] text-amber-200/90 mt-0.5">{paper.table_3_reported_results.footnote}</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-navy-950/80 text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Ref.</th>
                <th className="px-4 py-2.5">Method</th>
                <th className="px-4 py-2.5">Reported Result</th>
                <th className="px-4 py-2.5">Setting</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {paper.table_3_reported_results.rows.map((r: any) => (
                <tr key={r.ref}>
                  <td className="px-4 py-2 font-mono text-amber-200">{r.ref}</td>
                  <td className="px-4 py-2 text-slate-100">{r.method}</td>
                  <td className="px-4 py-2 font-mono text-slate-100">{r.result}</td>
                  <td className="px-4 py-2 text-slate-400">{r.setting}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Table IV & Table V (Author's judgement) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-700/60">
            <h2 className="text-sm font-semibold text-white">Table IV — Method Family Comparison</h2>
            <p className="text-[11px] text-slate-400">{paper.table_4_family_comparison.disclaimer}</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-navy-950/80 text-slate-400">
                <tr>
                  <th className="px-3 py-2">Family</th>
                  <th className="px-3 py-2">Acc.</th>
                  <th className="px-3 py-2">Cost</th>
                  <th className="px-3 py-2">Explainable</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {paper.table_4_family_comparison.rows.map((r: any) => (
                  <tr key={r.family}>
                    <td className="px-3 py-2 font-medium text-white">{r.family}</td>
                    <td className="px-3 py-2 text-slate-300">{r.accuracy}</td>
                    <td className="px-3 py-2 text-slate-300">{r.cost}</td>
                    <td className="px-3 py-2 text-slate-300">{r.explainable}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass rounded-xl p-4 space-y-2">
          <h2 className="text-sm font-semibold text-white">Table V — Attention by Topic</h2>
          <p className="text-[11px] text-slate-400">{paper.table_5_attention_by_topic.disclaimer}</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1 text-xs">
            {paper.table_5_attention_by_topic.rows.map((r: any) => (
              <div key={r.topic} className="flex items-center justify-between rounded-lg bg-navy-950/60 px-3 py-1.5 border border-slate-800">
                <span className="text-slate-200">{r.topic}</span>
                <span
                  className={`font-semibold ${
                    r.attention.startsWith('High')
                      ? 'text-cyan-300'
                      : r.attention.startsWith('Medium')
                        ? 'text-amber-300'
                        : 'text-red-300'
                  }`}
                >
                  {r.attention}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Interactive Where to Start chooser */}
      <div className="glass rounded-xl p-5 space-y-3">
        <div className="flex items-center gap-2">
          <Compass className="h-5 w-5 text-cyan-400" />
          <h2 className="text-sm font-semibold text-white">Table VI — Where to Start Chooser</h2>
        </div>
        <p className="text-[11px] text-slate-400">{paper.table_6_where_to_start.disclaimer}</p>
        <div className="flex flex-wrap gap-2">
          {startRows.map((r: any, idx: number) => (
            <button
              key={r.situation}
              onClick={() => setSelectedSituation(idx)}
              className={`rounded-lg px-3 py-1.5 text-xs border transition ${
                selectedSituation === idx
                  ? 'border-cyan-300 bg-cyan-500/20 text-white'
                  : 'border-slate-700 bg-navy-950/60 text-slate-300 hover:border-cyan-400/50'
              }`}
            >
              {r.situation}
            </button>
          ))}
        </div>
        {picked && (
          <div className="rounded-lg border border-cyan-400/30 bg-navy-950/70 p-3 text-sm text-cyan-100">
            Suggested starting point for <strong>{picked.situation}</strong>: {picked.start_with}
          </div>
        )}
      </div>
    </div>
  )
}
