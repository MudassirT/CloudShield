export type AudienceMode = 'simple' | 'expert'

export type PageId =
  | 'home'
  | 'live-lab'
  | 'analyst-desk'
  | 'why-accuracy-lies'
  | 'research'
  | 'our-results'
  | 'upload-test'
  | 'about'

export interface SystemStatus {
  status: string
  model_loaded: boolean
  metrics_available: boolean
  replay_pool_available: boolean
  replay_pool_rows: number
  traffic_source: string
  tenants_simulated: boolean
}

export interface Tenant {
  id: string
  name: string
  simulated: boolean
  service_model: 'IaaS' | 'PaaS' | 'SaaS'
  threshold: number
  shadow_mode: boolean
}

export interface FlowEvent {
  type: 'flow' | 'status'
  status?: string
  message?: string
  source?: string
  tenant_id?: string
  shadow_mode?: boolean
  true_label?: string
  predicted_family?: string
  is_alert?: boolean
  tier_reached?: 'tier1' | 'tier2' | 'anomaly_route'
  tier1_score?: number
  tier2_score?: number | null
  anomaly_flag?: boolean
  ae_flag?: boolean
  mitre_id?: string | null
  mitre_name?: string | null
  mitre_url?: string | null
  explanation?: string
  features?: Record<string, number>
  alert_id?: number
  receivedAt?: number
}

export interface AlertItem {
  id: number
  created_at: string
  tenant_id: string
  true_label: string
  predicted_family: string
  tier_reached: 'tier1' | 'tier2' | 'anomaly_route'
  tier1_score: number
  tier2_score: number | null
  anomaly_flag: boolean
  shadow_mode: boolean
  mitre_id: string | null
  mitre_name: string | null
  explanation: string
  features: Record<string, number>
  feedback: 'correct' | 'false_alarm' | null
  feedback_note: string | null
}
