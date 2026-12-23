import { useState } from 'react'
import { Building2, Cloud, Eye, Shield, Skull, User, UserCheck } from 'lucide-react'

const CHARACTERS = [
  {
    name: 'Cloud Provider',
    role: 'Owns the building and physical network',
    icon: Cloud,
    iaas: 'Sees hardware, host OS, virtual network flows. Cannot read tenant app data inside encrypted VMs.',
    paas: 'Sees platform runtime, host OS, network, and platform logs. Cannot see tenant business logic internals.',
    saas: 'Sees infrastructure, app, and service logs. Manages nearly the entire stack.',
  },
  {
    name: 'Tenants (Simulated)',
    role: 'Companies renting space in the cloud',
    icon: Building2,
    iaas: 'Sees own VMs, OS, apps, and own firewall logs. Cannot see other tenants or physical switches.',
    paas: 'Sees own app code, requests, and app logs. Cannot see host OS or hypervisor.',
    saas: 'Sees own user accounts, data, and audit events. Cannot see servers, OS, or network packets.',
  },
  {
    name: 'Normal Users',
    role: 'Regular customers visiting apps',
    icon: User,
    iaas: 'Sees only the public service they use.',
    paas: 'Sees only the public service they use.',
    saas: 'Sees only the app interface and their own data.',
  },
  {
    name: 'Attacker',
    role: 'Tries floods, scans, stolen passwords, or exploits',
    icon: Skull,
    iaas: 'Probes exposed ports, VMs, and APIs. Cannot see internal detectors directly unless noisy feedback leaks.',
    paas: 'Targets app endpoints, credentials, and exposed APIs.',
    saas: 'Targets user logins, phishing, API abuse, and misconfigurations.',
  },
  {
    name: 'Detector (CloudShield)',
    role: 'Airport security scanners (Tier 1 + Tier 2)',
    icon: Shield,
    iaas: 'Inspects network flow summaries (sizes, timings, flags) without reading private payloads.',
    paas: 'Inspects flow summaries and gateway/runtime request stats.',
    saas: 'Inspects API/auth metadata and anomaly patterns.',
  },
  {
    name: 'Security Analyst',
    role: 'Human officer making the final call',
    icon: UserCheck,
    iaas: 'Sees alerts, SHAP clues, ATT&CK IDs, and marks each alert correct or false alarm.',
    paas: 'Sees alerts scoped to platform/app tenants.',
    saas: 'Sees account/API alerts and approves response actions.',
  },
]

export function WhosWhoPanel() {
  const [model, setModel] = useState<'iaas' | 'paas' | 'saas'>('iaas')

  return (
    <section className="glass rounded-2xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Eye className="h-5 w-5 text-cyan-400" />
            Who&apos;s Who &amp; What Each Can See
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Switch cloud service model to see visibility limits across IaaS, PaaS, and SaaS.
          </p>
        </div>
        <div className="flex rounded-lg border border-slate-700 bg-navy-950 p-0.5 text-xs">
          {(['iaas', 'paas', 'saas'] as const).map((m) => (
            <button
              key={m}
              onClick={() => setModel(m)}
              className={`rounded-md px-3 py-1 font-medium uppercase transition ${
                model === m ? 'bg-cyan-500 text-navy-950 font-semibold' : 'text-slate-300'
              }`}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {CHARACTERS.map((c) => {
          const Icon = c.icon
          return (
            <div key={c.name} className="rounded-xl border border-slate-700/60 bg-navy-950/60 p-3.5 space-y-1.5">
              <div className="flex items-center gap-2">
                <Icon className="h-4 w-4 text-cyan-400 shrink-0" />
                <div>
                  <div className="text-sm font-semibold text-white">{c.name}</div>
                  <div className="text-[11px] text-slate-400">{c.role}</div>
                </div>
              </div>
              <p className="text-xs text-slate-200 leading-relaxed pt-1">{c[model]}</p>
            </div>
          )
        })}
      </div>
    </section>
  )
}
