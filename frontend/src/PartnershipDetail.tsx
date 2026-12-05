import { useCallback, useState, type FormEvent } from 'react'
import { api } from './api'
import { Deliverables } from './Deliverables'
import { Recaps } from './Recaps'
import { stages, type Activity, type Partnership, type Staff } from './types'
import { cents, dollars, Feedback, Field, form, id, OwnerOptions, useAction, useResource, usd, value } from './ui'

const fieldNames: Record<string, string> = {
  stage: 'Stage', owner_id: 'Owner', follow_up: 'Follow-up date', next_action: 'Next action',
  proposed_cents: 'Proposed amount', agreed_cents: 'Agreed amount', deliverable_id: 'Deliverable',
  proof_url: 'Proof URL', due_on: 'Due date', recap_id: 'Recap',
}

function describe(field: string, value: unknown, staff: Staff[]) {
  if (value === null || value === '') return '—'
  if (field === 'owner_id') return staff.find(person => person.id === value)?.name || `Staff #${value}`
  if (field.endsWith('_cents') && typeof value === 'number') return usd.format(value / 100)
  return String(value)
}

function changesSummary(changes: Activity['changes'], staff: Staff[]) {
  return Object.entries(changes).map(([field, value]) => {
    const label = fieldNames[field] ?? field.replaceAll('_', ' ')
    if (typeof value === 'object' && value !== null && 'before' in value && 'after' in value) {
      return `${label}: ${describe(field, value.before, staff)} → ${describe(field, value.after, staff)}`
    }
    return `${label}: ${describe(field, value, staff)}`
  })
}

export function PartnershipDetail({ partnershipId, staff, refreshDashboard }: {
  partnershipId: number; staff: Staff[]; refreshDashboard: () => void
}) {
  const [revision, setRevision] = useState(0)
  const [notice, setNotice] = useState('')
  const info = useResource<Partnership>(`/partnerships/${partnershipId}`, revision)
  const history = useResource<Activity[]>(`/partnerships/${partnershipId}/activity`, revision)
  const row = info.data
  const focusHeading = useCallback((node: HTMLHeadingElement | null) => node?.focus(), [])

  function refresh(message?: string) {
    setRevision(previous => previous + 1)
    setNotice(message || '')
    refreshDashboard()
  }

  return <section id="partnership-detail" aria-labelledby="detail-heading" className="detail-stack">
    <Feedback error={info.error} notice={notice} />
    {!row && !info.error && <p role="status">Loading partnership…</p>}
    {row && <>
      <div className="panel detail-grid">
        <div>
          <h2 id="detail-heading" tabIndex={-1} ref={focusHeading}>{row.organization}</h2>
          <p><strong>{row.contact_name}</strong> · <a href={`mailto:${row.email}`}>{row.email}</a></p>
          <p className="muted">{row.interest}</p>
          {row.message && <p className="inquiry-message">{row.message}</p>}
          <PipelineForm key={row.version} row={row} staff={staff} refresh={refresh} />
        </div>
        <aside className="timeline" aria-labelledby="timeline-heading">
          <h3 id="timeline-heading">Activity timeline</h3>
          <Feedback error={history.error} />
          {!history.data && !history.error && <p role="status">Loading activity…</p>}
          {history.data?.length === 0 && <p>No activity recorded.</p>}
          <ol>{history.data?.map(item => <li key={item.id}>
            <strong>{item.action}</strong>
            <small>{item.actor} · <time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></small>
            {changesSummary(item.changes, staff).map(change => <p key={change}>{change}</p>)}
          </li>)}</ol>
        </aside>
      </div>
      <Deliverables partnershipId={partnershipId} confirmed={row.stage === 'Confirmed'} staff={staff} revision={revision} refresh={refresh} />
      <Recaps partnershipId={partnershipId} confirmed={row.stage === 'Confirmed'} staff={staff} revision={revision} refresh={refresh} />
    </>}
  </section>
}

function PipelineForm({ row, staff, refresh }: { row: Partnership; staff: Staff[]; refresh: (message?: string) => void }) {
  const action = useAction()
  function submit(event: FormEvent<HTMLFormElement>) {
    const data = form(event)
    void action.run(async () => {
      await api(`/partnerships/${row.id}`, { method: 'PATCH', data: {
        version: row.version, stage: value(data, 'stage'), owner_id: id(data, 'owner_id'),
        follow_up: value(data, 'follow_up') || null, next_action: value(data, 'next_action'),
        proposed_cents: cents(value(data, 'proposed_cents')), agreed_cents: cents(value(data, 'agreed_cents')),
      } })
      refresh('Pipeline changes saved.')
    })
  }
  return <form onSubmit={submit} className="pipeline-form">
    <h3>Edit pipeline</h3><Feedback error={action.error} />
    <fieldset className="form-grid" disabled={action.pending}>
      <Field name="stage" label="Stage"><select id="stage" name="stage" defaultValue={row.stage}>
        {stages.map(stage => <option key={stage}>{stage}</option>)}</select></Field>
      <Field name="partner-owner" label="Partnership owner"><select id="partner-owner" name="owner_id" defaultValue={row.owner_id ?? ''}>
        <OwnerOptions staff={staff} /></select></Field>
      <Field name="follow_up" label="Follow-up date"><input id="follow_up" name="follow_up" type="date" defaultValue={row.follow_up ?? ''} /></Field>
      <Field name="next_action" label="Next action"><input id="next_action" name="next_action" maxLength={240} defaultValue={row.next_action} /></Field>
      <Field name="proposed_cents" label="Proposed amount (USD)"><input id="proposed_cents" name="proposed_cents" inputMode="decimal" defaultValue={dollars(row.proposed_cents)} /></Field>
      <Field name="agreed_cents" label="Agreed amount (USD)"><input id="agreed_cents" name="agreed_cents" inputMode="decimal" defaultValue={dollars(row.agreed_cents)} /></Field>
      <div className="actions wide"><button className="primary">{action.pending ? 'Saving…' : 'Save pipeline changes'}</button></div>
    </fieldset>
  </form>
}
