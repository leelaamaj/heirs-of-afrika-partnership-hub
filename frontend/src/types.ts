export const interests = ['Event sponsorship', 'Brand activation', 'In-kind partnership', 'Media partnership', 'Other'] as const
export const stages = ['New', 'Prospect', 'Contacted', 'Meeting booked', 'Proposal sent', 'Negotiating', 'Confirmed', 'Declined'] as const
export const statuses = ['Planned', 'In progress', 'Delivered', 'Canceled'] as const
export type EventEdition = { id: number; name: string; timezone: string }
export type Staff = { id: number; name: string }
export type PipelineRow = {
  id: number; organization: string; stage: typeof stages[number]; owner_id: number | null
  follow_up: string | null; next_action: string; agreed_cents: number | null
  proposed_cents: number | null; version: number
}
export type Partnership = PipelineRow & { contact_name: string; email: string; interest: string; message: string }
export type Commitment = {
  id: number; partnership_id: number; title: string; status: typeof statuses[number]
}
export type Deliverable = Commitment & {
  owner_id: number | null; due_on: string | null; proof_url: string | null; notes: string; version: number
}
export type Dashboard = {
  as_of: string; timezone: string; open_ids: number[]; overdue_ids: number[]
  confirmed_ids: number[]; confirmed_cents: number; delivered_count: number; commitments: Commitment[]
}
export type Activity = { id: number; action: string; actor: string; created_at: string; changes: Record<string, unknown> }
export type Recap = {
  id: number; version: number; source: 'model' | 'simulated' | 'template'; prompt_version: string
  body: string; warning: string | null; created_at: string; approved_at: string | null; approver_id: number | null
  evidence: { deliverable_id: number; statement: string; proof_url: string }[]
  gaps: { deliverable_id: number; title: string; reason: string }[]
}
