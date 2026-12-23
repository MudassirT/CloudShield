import { useEffect, useState } from 'react'
import { AnimatePresence, MotionConfig, motion } from 'framer-motion'
import { Shield } from 'lucide-react'
import { fetchStatus, fetchTenants } from './lib/api'
import type { AudienceMode, PageId, SystemStatus, Tenant } from './lib/types'
import { AboutPage } from './pages/AboutPage'
import { AnalystDesk } from './pages/AnalystDesk'
import { HomePage } from './pages/HomePage'
import { LiveLab } from './pages/LiveLab'
import { OurResults } from './pages/OurResults'
import { ResearchPage } from './pages/ResearchPage'
import { UploadTest } from './pages/UploadTest'
import { WhyAccuracyLies } from './pages/WhyAccuracyLies'

const NAV_ITEMS: { id: PageId; label: string }[] = [
  { id: 'home', label: 'Home' },
  { id: 'live-lab', label: 'Live Lab' },
  { id: 'analyst-desk', label: 'Analyst Desk' },
  { id: 'why-accuracy-lies', label: 'Why Accuracy Lies' },
  { id: 'research', label: 'Research' },
  { id: 'our-results', label: 'Our Results' },
  { id: 'upload-test', label: 'Upload & Test' },
  { id: 'about', label: 'About' },
]

export function App() {
  const [page, setPage] = useState<PageId>('home')
  const [mode, setMode] = useState<AudienceMode>('simple')
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [tenants, setTenants] = useState<Tenant[]>([])

  useEffect(() => {
    fetchStatus().then(setStatus).catch(() => setStatus(null))
    fetchTenants().then(setTenants).catch(() => setTenants([]))
  }, [])

  return (
    <div className="min-h-screen bg-gradient-to-b from-navy-950 via-navy-900 to-navy-950 text-slate-100">
      <div className="border-b border-cyan-400/20 bg-navy-950/90 px-4 py-1.5 text-center text-[11px] text-slate-300">
        Recorded dataset replay (not live cloud traffic) • Simulated tenant names • First prototype of a conceptual architecture proposal
      </div>

      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-navy-950/85 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <button
            onClick={() => setPage('home')}
            className="flex items-center gap-2 font-bold text-white"
          >
            <Shield className="h-5 w-5 text-cyan-400" />
            <span>CloudShield</span>
          </button>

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

      <MotionConfig reducedMotion="user">
      <main className="mx-auto max-w-7xl px-4 py-6">
        <AnimatePresence mode="wait">
          <motion.div
            key={page}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.18 }}
          >
            {page === 'home' && <HomePage mode={mode} onNavigate={setPage} />}
            {page === 'live-lab' && <LiveLab mode={mode} status={status} tenants={tenants} />}
            {page === 'analyst-desk' && (
              <AnalystDesk mode={mode} tenants={tenants} onTenantsChange={setTenants} />
            )}
            {page === 'why-accuracy-lies' && <WhyAccuracyLies mode={mode} />}
            {page === 'research' && <ResearchPage />}
            {page === 'our-results' && <OurResults />}
            {page === 'upload-test' && <UploadTest />}
            {page === 'about' && <AboutPage />}
          </motion.div>
        </AnimatePresence>
      </main>
      </MotionConfig>
    </div>
  )
}

export default App
