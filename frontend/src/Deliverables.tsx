import { useState, type FormEvent } from 'react'
import { api } from './api'
import { statuses, type Deliverable, type Staff } from './types'
import { Feedback, Field, form, id, OwnerOptions, useAction, useResource, value } from './ui'

export function Deliverables({ partnershipId, confirmed, staff, revision, refresh }: {
  partnershipId: number; confirmed: boolean; staff: Staff[]; revision: number; refresh: (message?: string) => void
}) {
  const rows = useResource<Deliverable[]>(`/partnerships/${partnershipId}/deliverables`, revision)
  const [selected, setSelected] = useState<number | 'new' | null>(null)
  const deliverable = rows.data?.find(row => row.id === selected)

  return <section className="panel" aria-labelledby="deliverable-heading">
    <div className="section-heading"><h3 id="deliverable-heading">Deliverables</h3>
      {confirmed && <button type="button" className="secondary" onClick={() => setSelected('new')}>Add deliverable</button>}
    </div>
    {!confirmed && <p className="muted">Confirm the sponsorship to add commitments.</p>}
    <Feedback error={rows.error} />
    {!rows.error && !rows.data && <p role="status">Loading deliverables…</p>}
    {rows.data?.length === 0 && <p className="muted">No deliverables recorded.</p>}
    {!!rows.data?.length && <ul className="item-list">{rows.data.map(row =>
      <li key={row.id} id={`deliverable-${row.id}`}>
        <div><strong>{row.title}</strong><small>{row.status}{row.due_on ? ` · Due ${row.due_on}` : ''}</small>
          {row.proof_url && <a href={row.proof_url}>View proof for {row.title}</a>}</div>
        <button type="button" className="text-button" aria-label={`Edit ${row.title}`} onClick={() => setSelected(row.id)}>Edit</button>
      </li>)}</ul>}
    {(selected === 'new' || deliverable) && <CommitmentForm key={String(deliverable?.version) + ':' + selected}
      row={deliverable} staff={staff} partnershipId={partnershipId} saved={refresh} close={() => setSelected(null)} />}
  </section>
}

function CommitmentForm({ partnershipId, row, staff, close, saved }: {
  partnershipId: number; row?: Deliverable; staff: Staff[]; close: () => void; saved: (message?: string) => void
}) {
  const action = useAction()
  function submit(event: FormEvent<HTMLFormElement>) {
    const data = form(event)
    const payload = {
      title: value(data, 'title'), status: value(data, 'status'), owner_id: id(data, 'owner_id'),
      due_on: value(data, 'due_on') || null, proof_url: value(data, 'proof_url') || null, notes: value(data, 'notes'),
    }
    void action.run(async () => {
      if (row) await api(`/deliverables/${row.id}`, { method: 'PATCH', data: { ...payload, version: row.version } })
      else await api(`/partnerships/${partnershipId}/deliverables`, { method: 'POST', data: payload })
      saved(row ? "Deliverable updated." : "Deliverable added.")
      close()
    })
  }
  return <form className="inset-form" onSubmit={submit}>
    <h4>{row ? 'Edit deliverable' : 'New deliverable'}</h4>
    <Feedback error={action.error} />
    <fieldset disabled={action.pending} className="form-grid">
      <Field name="commitment-title" label="Deliverable title">
        <input id="commitment-title" name="title" defaultValue={row?.title} maxLength={140} required />
      </Field>
      <Field name="commitment-status" label="Delivery status"><select id="commitment-status" name="status" defaultValue={row?.status}>
        {statuses.map(status => <option key={status}>{status}</option>)}</select></Field>
      <Field name="commitment-owner" label="Deliverable owner"><select id="commitment-owner" name="owner_id" defaultValue={row?.owner_id ?? ''}>
        <OwnerOptions staff={staff} /></select></Field>
      <Field name="commitment-due" label="Due date"><input id="commitment-due" name="due_on" type="date" defaultValue={row?.due_on ?? ''} /></Field>
      <Field name="commitment-proof" label="Proof URL"><input id="commitment-proof" name="proof_url" type="url"
        maxLength={2048} defaultValue={row?.proof_url ?? ''} /></Field>
      <Field name="commitment-notes" label="Deliverable notes"><input id="commitment-notes" name="notes"
        maxLength={1000} defaultValue={row?.notes ?? ''} /></Field>
      <div className="actions wide"><button className="primary">{action.pending ? 'Saving…' : 'Save deliverable'}</button>
        <button className="secondary" type="button" onClick={close}>Cancel</button></div>
    </fieldset>
  </form>
}
