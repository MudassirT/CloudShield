import { useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  Eye,
  Pause,
  Play,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Sparkles,
  UserCheck,
} from 'lucide-react'
import { FlowInspector } from '../components/FlowInspector'
import { GlossaryTooltip } from '../components/GlossaryTooltip'
import { WS_REPLAY_URL } from '../lib/api'
import type { AudienceMode, FlowEvent, SystemStatus, Tenant } from '../lib/types'

const REPLAY_BUTTONS = [
  { key: 'Normal', label: 'Normal', tone: 'cyan' },
  { key: 'DDoS', label: 'DDoS', tone: 'red' },
  { key: 'PortScan', label: 'Port Scan', tone: 'amber' },
  { key: 'BruteForce', label: 'Brute Force', tone: 'red' },
  { key: 'WebAttack', label: 'Web Attack', tone: 'red' },
  { key: 'Botnet', label: 'Botnet', tone: 'amber' },
  { key: 'Unknown', label: 'Unknown attack', tone: 'red' },
]

export function LiveLab({
  mode,
  status,
  tenants,
}: {
  mode: AudienceMode
  status: SystemStatus | null
  tenants: Tenant[]
}) {
  const [running, setRunning] = useState(false)
  const [speed, setSpeed] = useState<'slow' | 'normal' | 'fast'>('normal')
  const [selectedTenant, setSelectedTenant] = useState<string>('tenant-a')
  const [activeFamily, setActiveFamily] = useState<string | null>(null)
  const [flows, setFlows] = useState<FlowEvent[]>([])
  const [selectedFlow, setSelectedFlow] = useState<FlowEvent | null>(null)
  const [wsNotice, setWsNotice] = useState<string | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  const stages =
    mode === 'simple'
      ? [
          { id: 1, title: '1. Collect', sub: 'Passengers arrive', icon: Database },
          { id: 2, title: '2. Prepare', sub: 'Check boarding pass', icon: Sliders },
          { id: 3, title: '3. Tier 1', sub: 'Quick walk-through', icon: Activity },
          { id: 4, title: '4. Tier 2', sub: 'Detailed bag check', icon: Eye },
          { id: 5, title: '5. Explain & Map', sub: 'Write short reason', icon: Sparkles },
          { id: 6, title: '6. Analyst', sub: 'Officer reviews alert', icon: UserCheck },
        ]
      : [
          { id: 1, title: '1. Collect', sub: 'NetFlow / CICFlowMeter', icon: Database },
          { id: 2, title: '2. Prepare', sub: 'Drop IDs, RobustScaler', icon: Sliders },
          { id: 3, title: '3. Tier 1', sub: 'RF screen + ISO route', icon: Activity },
          { id: 4, title: '4. Tier 2', sub: 'HGB + PyTorch AE', icon: Eye },
          { id: 5, title: '5. Explain & Map', sub: 'SHAP + ATT&CK ID', icon: Sparkles },
          { id: 6, title: '6. Analyst', sub: 'Shadow mode queue', icon: UserCheck },
        ]

  useEffect(() => {
    if (!running) {
      wsRef.current?.close()
      wsRef.current = null
      return
    }
    const ws = new WebSocket(WS_REPLAY_URL)
    wsRef.current = ws
    setWsNotice(null)

    ws.onmessage = (ev) => {
      try {
        const msg: FlowEvent = JSON.parse(ev.data)
        if (msg.type === 'status') {
          setWsNotice(msg.message || 'Replay stream awaiting real dataset.')
          setRunning(false)
          return
        }
        const enriched = { ...msg, receivedAt: Date.now() }
        setFlows((prev) => [enriched, ...prev].slice(0, 40))
      } catch {
        // ignore malformed frame
      }
    }
    ws.onerror = () => {
      setWsNotice('Could not connect to WebSocket /ws/replay. Start the FastAPI backend on port 8000.')
      setRunning(false)
    }
    ws.onclose = () => {
      if (wsRef.current === ws) wsRef.current = null
    }
    return () => {
      ws.close()
    }
  }, [running])

  const sendReplayRequest = (family: string) => {
    const mapped = family === 'Unknown' ? 'Botnet' : family
    setActiveFamily(family)
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ family: mapped, tenant_id: selectedTenant, speed }))
    } else if (!running) {
      setRunning(true)
    }
  }

  useEffect(() => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ speed, tenant_id: selectedTenant }))
    }
  }, [speed, selectedTenant])

  const latest = flows[0]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-cyan-400" />
            <span>{mode === 'simple' ? 'Live Lab (Airport Security View)' : 'Live Lab — 6-Stage Tiered Pipeline'}</span>
          </h1>
          <p className="text-sm text-slate-300 mt-1">
            {mode === 'simple'
              ? 'Watch recorded network flows move from arrival to officer review. Click any row to open its inspection ticket.'
              : 'WebSocket replay of CICIDS2017 test/holdout records through Tier 1, IsolationForest anomaly route, and Tier 2.'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setRunning((r) => !r)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-navy-950 hover:bg-cyan-400 transition"
          >
            {running ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
            <span>{running ? 'Pause' : 'Start Replay'}</span>
          </button>

          <select
            value={speed}
            onChange={(e) => setSpeed(e.target.value as 'slow' | 'normal' | 'fast')}
            aria-label="Replay speed"
            className="rounded-lg border border-slate-700 bg-navy-900 px-3 py-2 text-xs text-slate-100"
          >
            <option value="slow">Speed: Slow</option>
            <option value="normal">Speed: Normal</option>
            <option value="fast">Speed: Fast</option>
          </select>

          <select
            value={selectedTenant}
            onChange={(e) => setSelectedTenant(e.target.value)}
            aria-label="Simulated tenant"
            className="rounded-lg border border-slate-700 bg-navy-900 px-3 py-2 text-xs text-slate-100"
          >
            {tenants.length === 0 ? (
              <option value="tenant-a">Tenant A (Simulated)</option>
            ) : (
              tenants.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))
            )}
          </select>
        </div>
      </div>

      {/* Honest status banner when dataset or model isn't ready */}
      {(wsNotice || (status && !status.replay_pool_available)) && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-400/40 bg-amber-500/10 p-4 text-sm text-amber-100">
          <AlertTriangle className="h-5 w-5 shrink-0 text-amber-400 mt-0.5" />
          <div>
            <div className="font-semibold">Honest status: waiting for real dataset replay pool</div>
            <p className="text-xs text-amber-200/90 mt-1">
              {wsNotice ||
                'No fake flows are generated. Download CICIDS2017 CSVs (see ml/download_instructions.md), then run ml/prepare_data.py and ml/train_evaluate.py to activate live replay.'}
            </p>
          </div>
        </div>
      )}

      {/* 6-Stage Pipeline */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {stages.map((s) => {
          const Icon = s.icon
          const active =
            latest &&
            ((s.id <= 3) ||
              (s.id === 4 && latest.tier_reached !== 'tier1') ||
              (s.id >= 5 && latest.is_alert))
          return (
            <div
              key={s.id}
              className={`glass rounded-xl p-3 transition border ${
                active ? 'border-cyan-400/70 bg-cyan-500/10' : 'border-slate-700/50'
              }`}
            >
              <Icon className={`h-5 w-5 ${active ? 'text-cyan-300' : 'text-slate-400'}`} />
              <div className="mt-2 text-xs font-semibold text-white">{s.title}</div>
              <div className="text-[11px] text-slate-400 mt-0.5">{s.sub}</div>
            </div>
          )
        })}
      </div>

      {/* Replay Buttons */}
      <div className="glass rounded-xl p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div className="text-xs font-semibold text-slate-200">
            Replay labelled test-set flows (no attack generation — safe replay only):
          </div>
          <div className="text-xs text-slate-400">
            Uses <GlossaryTooltip term="Tier 1" />, <GlossaryTooltip term="Anomaly Route" />, and{' '}
            <GlossaryTooltip term="Tier 2" />
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {REPLAY_BUTTONS.map((btn) => (
            <button
              key={btn.key}
              onClick={() => sendReplayRequest(btn.key)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                activeFamily === btn.key
                  ? 'border-cyan-300 bg-cyan-500/20 text-white'
                  : btn.tone === 'red'
                    ? 'border-red-400/40 bg-red-500/10 text-red-200 hover:bg-red-500/20'
                    : btn.tone === 'amber'
                      ? 'border-amber-400/40 bg-amber-500/10 text-amber-200 hover:bg-amber-500/20'
                      : 'border-cyan-400/40 bg-cyan-500/10 text-cyan-200 hover:bg-cyan-500/20'
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      {/* Stream + Flow Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-700/60 flex items-center justify-between">
            <span className="text-sm font-semibold text-white">Recent Replayed Flows</span>
            <span className="text-xs text-slate-400">{flows.length} shown</span>
          </div>
          {flows.length === 0 ? (
            <div className="p-8 text-center text-sm text-slate-400">
              No flows received yet. Press <strong>Start Replay</strong> once datasets are prepared.
            </div>
          ) : (
            <div className="divide-y divide-slate-800 max-h-[420px] overflow-auto">
              {flows.map((f, i) => (
                <button
                  key={`${f.receivedAt}-${i}`}
                  onClick={() => setSelectedFlow(f)}
                  className="w-full px-4 py-2.5 flex items-center justify-between gap-3 text-left hover:bg-navy-800/60 transition text-xs"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    {f.is_alert ? (
                      <ShieldAlert className="h-4 w-4 shrink-0 text-red-400" aria-label="Attack alert" />
                    ) : f.tier_reached === 'anomaly_route' ? (
                      <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" aria-label="Suspicious" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-cyan-400" aria-label="Safe" />
                    )}
                    <div className="truncate">
                      <span className="font-semibold text-slate-100">{f.predicted_family}</span>
                      <span className="text-slate-400 ml-2">true: {f.true_label}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0 font-mono text-[11px]">
                    <span className="text-cyan-300">T1 {(f.tier1_score ?? 0).toFixed(2)}</span>
                    <span className="rounded bg-navy-800 px-2 py-0.5 text-slate-300">
                      {f.tier_reached}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <div>
          {selectedFlow ? (
            <FlowInspector flow={selectedFlow} mode={mode} onClose={() => setSelectedFlow(null)} />
          ) : (
            <div className="glass rounded-xl p-6 text-center text-xs text-slate-400">
              Click any replayed flow on the left to inspect its features, Tier 1/2 scores, explanation, ATT&CK ID, and true label.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
