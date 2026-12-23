import { useEffect, useState } from 'react'
import { Activity, Shield } from 'lucide-react'
import { fetchStatus, fetchTenants } from './lib/api'
import type { AudienceMode, PageId, SystemStatus, Tenant } from './lib/types'
import { AnalystDesk } from './pages/AnalystDesk'
import { LiveLab } from './pages/LiveLab'

const NAV_ITEMS: { id: PageId; label: string }[] = [
  { id: 'live-lab', label: 'Live Lab' },
  { id: 'analyst-desk', label: 'Analyst Desk' },
  { id: 'why-accuracy-lies', label: 'Why Accuracy Lies' },
  { id: 'research', label: 'Research' },
  { id: 'our-results', label: 'Our Results' },
  { id: 'upload-test', label: 'Upload & Test' },
  { id: 'about', label: 'About' },
]

export function App() {
  const [page, setPage] = useState<PageId>('live-lab')
  const [mode, setMode] = useState<AudienceMode>('simple')
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [tenants, setTenants] = useState<Tenant[]>([])

  useEffect(() => {
    fetchStatus().then(setStatus).catch(() => setStatus(null))
    fetchTenants().then(setTenants).catch(() => setTenants([]))
  }, [])

  return (
    <div className="min-h-screen bg-gradient-to-b from-navy-950 via-navy-900 to-navy-950 text-slate-100">
      {/* Honesty notice bar */}
      <div className="border-b border-cyan-400/20 bg-navy-950/90 px-4 py-1.5 text-center text-[11px] text-slate-300">
        Recorded dataset replay (not live cloud traffic) • Simulated tenant names • First prototype of a conceptual architecture proposal
      </div>

      {/* Navigation */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-navy-950/85 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 font-bold text-white">
            <Shield className="h-5 w-5 text-cyan-400" />
            <span>CloudShield</span>
          </div>

          <nav className="flex flex-wrap gap-1.5" aria-label="Primary navigation">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                onClick={() => setPage(item.id)}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition ${
                  page === item.id
                    ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-400/40'
                    : 'text-slate-300 hover:bg-navy-800 border border-transparent'
                }`}
              >
                {item.label}
              </button>
            ))}
          </nav>

          {/* Simple / Expert switch */}
          <div className="flex items-center rounded-lg border border-slate-700 bg-navy-900 p-0.5 text-xs">
            <button
              onClick={() => setMode('simple')}
              className={`rounded-md px-2.5 py-1 transition ${
                mode === 'simple' ? 'bg-cyan-500 text-navy-950 font-semibold' : 'text-slate-300'
              }`}
            >
              Simple
            </button>
            <button
              onClick={() => setMode('expert')}
              className={`rounded-md px-2.5 py-1 transition ${
                mode === 'expert' ? 'bg-cyan-500 text-navy-950 font-semibold' : 'text-slate-300'
              }`}
            >
              Expert
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6">
        {page === 'live-lab' && <LiveLab mode={mode} status={status} tenants={tenants} />}
        {page === 'analyst-desk' && (
          <AnalystDesk mode={mode} tenants={tenants} onTenantsChange={setTenants} />
        )}
        {page !== 'live-lab' && page !== 'analyst-desk' && (
          <div className="glass rounded-xl p-10 text-center space-y-2">
            <Activity className="h-8 w-8 text-cyan-400 mx-auto" />
            <h2 className="text-lg font-semibold text-white">Coming in Phase 5</h2>
            <p className="text-sm text-slate-400">
              This page ({page}) will be built next while keeping all numbers traced to the paper or <code>metrics.json</code>.
            </p>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
