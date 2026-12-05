import { useState, type FormEvent } from 'react'
import { api } from './api'
import type { Recap, Staff } from './types'
import { Feedback, form, useAction, useResource, value } from './ui'

const labels = { model: 'Model draft', simulated: 'Simulated AI draft', template: 'Plain template' }

export function Recaps({ partnershipId, confirmed, revision, refresh, staff }: {
  partnershipId: number; confirmed: boolean; revision: number; refresh: (message?: string) => void; staff: Staff[]
}) {
  const drafts = useResource<Recap[]>(`/partnerships/${partnershipId}/recaps`, revision)
  const action = useAction()
  const [selected, setSelected] = useState<number>()
  const recap = drafts.data?.find(row => row.id === selected) || drafts.data?.[0]
  function generate(mode: 'draft' | 'template') {
    void action.run(async () => {
      const created = await api<Recap>(`/partnerships/${partnershipId}/recaps`, { method: 'POST', data: { mode } })
      setSelected(created.id)
      refresh('Recap draft generated.')
    })
  }

  return <section className="panel" aria-labelledby="recap-heading">
    <div className="section-heading"><h3 id="recap-heading">Sponsor recap</h3>
      {confirmed && <div className="actions">
        <button type="button" className="primary" disabled={action.pending} onClick={() => generate('draft')}>
          {action.pending ? 'Generating…' : 'Generate draft'}
        </button>
        <button type="button" className="secondary" disabled={action.pending} onClick={() => generate('template')}>Generate plain template</button>
      </div>}
    </div>
    {!confirmed && <p className="muted">Confirm the sponsorship to generate a recap.</p>}
    <Feedback error={action.error || drafts.error} />
    {!drafts.data && !drafts.error && <p role="status">Loading recaps…</p>}
    {drafts.data?.length === 0 && <p className="muted">No recaps yet. Drafts use completed commitments with proof.</p>}
    {recap && <><label className="field revision-select">Recap revision
      <select value={recap.id} onChange={event => setSelected(Number(event.target.value))}>
        {drafts.data?.map(row => <option key={row.id} value={row.id}>
          {labels[row.source]} · {row.approved_at ? 'Approved' : 'Draft'} · #{row.id}
        </option>)}
      </select></label>
      <RecapEditor key={`${recap.id}:${recap.version}`} recap={recap} refresh={refresh} staff={staff} /></>}
  </section>
}

function RecapEditor({ recap, refresh, staff }: { recap: Recap; refresh: (message?: string) => void; staff: Staff[] }) {
  const [body, setBody] = useState(recap.body)
  const dirty = body !== recap.body
  const action = useAction()
  const approval = recap.approved_at
  const approver = staff.find(person => person.id === recap.approver_id)?.name || `Staff #${recap.approver_id}`

  function save(event: FormEvent<HTMLFormElement>) {
    const data = form(event)
    void action.run(async () => {
      await api(`/recaps/${recap.id}`, { method: 'PATCH', data: { body: value(data, 'body'), version: recap.version } })
      refresh('Recap changes saved.')
    })
  }

  function approve() {
    void action.run(async () => {
      await api(`/recaps/${recap.id}/approve`, { method: 'POST', data: { version: recap.version } })
      refresh('Recap approved.')
    })
  }

  return <div className="recap-grid">
    <div>
      <p className="meta"><strong>{labels[recap.source]}</strong> · {recap.prompt_version}</p>
      {recap.warning && <p className="feedback warning" role="status">{recap.warning}</p>}
      <Feedback error={action.error} />
      {approval ? <>
        <p className="feedback success"><strong>Approved</strong> by {approver} on {new Date(approval).toLocaleString()}.</p>
        <div className="recap-body">{recap.body}</div>
      </> : <form onSubmit={save}>
        <label className="field">Recap text<textarea name="body" rows={9} required maxLength={30000}
          value={body} onChange={event => setBody(event.target.value)} disabled={action.pending} /></label>
        <p className="muted">Review your edits against the linked evidence before approval.</p>
        <div className="actions">
          <button className="secondary" disabled={!dirty || action.pending}>Save recap edits</button>
          <button className="primary" type="button" disabled={dirty || action.pending} onClick={approve}>Approve recap</button>
        </div>
      </form>}
    </div>
    <aside className="evidence" aria-label="Recap evidence">
      <h4>Supporting records</h4>
      {recap.evidence.length === 0 ? <p>No completed commitments with proof.</p> :
        <ul>{recap.evidence.map(item => <li key={item.deliverable_id}>
          <a href={`#deliverable-${item.deliverable_id}`}>{item.statement}</a><br />
          <a href={item.proof_url}>View proof</a></li>)}</ul>}
      <h4>Evidence gaps</h4>
      {recap.gaps.length === 0 ? <p>No evidence gaps in this snapshot.</p> :
        <ul>{recap.gaps.map(gap => <li key={gap.deliverable_id}>
          <a href={`#deliverable-${gap.deliverable_id}`}>{gap.title}</a><br /><small>{gap.reason}</small></li>)}</ul>}
    </aside>
  </div>
}
