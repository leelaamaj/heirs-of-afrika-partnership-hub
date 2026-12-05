import { useState, type FormEvent } from 'react'
import { api, ApiError } from './api'
import { PartnershipDetail } from './PartnershipDetail'
import type { Dashboard, EventEdition, PipelineRow, Staff } from './types'
import { Feedback, Field, form, usd, useAction, useResource, value } from './ui'

export function StaffWorkspace() {
  const session = useResource<Staff>('/auth/session')
  const [signedIn, setSignedIn] = useState<Staff>()
  const staff = signedIn || session.data
  const logout = useAction()

  if (staff) return <main id="main" className="workspace">
    <div className="staff-bar"><span>Signed in as <strong>{staff.name}</strong></span>
      <button className="text-button" type="button" disabled={logout.pending} onClick={() => void logout.run(async () => {
        await api('/auth/logout', { method: 'POST' })
        window.location.assign('/staff')
      })}>Sign out</button></div>
    <Feedback error={logout.error} />
    <EditionWorkspace />
  </main>
  if (session.error instanceof ApiError && session.error.status === 401) return <Login signedIn={setSignedIn} />
  return <main id="main" className="workspace">
    {session.error ? <Feedback error={session.error} /> : <p role="status">Checking your staff session…</p>}
  </main>
}

function Login({ signedIn }: { signedIn: (staff: Staff) => void }) {
  const action = useAction()
  function submit(event: FormEvent<HTMLFormElement>) {
    const data = form(event)
    void action.run(async () => {
      signedIn(await api<Staff>('/auth/login', { method: 'POST', data: {
        email: value(data, 'email'), password: value(data, 'password'),
      } }))
    })
  }

  return <main id="main" className="login-layout">
    <section className="panel">
      <h1>Staff sign in</h1>
      <Feedback error={action.error} />
      <form onSubmit={submit}>
        <fieldset className="form-grid" disabled={action.pending}>
          <Field name="staff-email" label="Staff email">
            <input id="staff-email" name="email" type="email" autoComplete="username" required />
          </Field>
          <Field name="staff-password" label="Password">
            <input id="staff-password" name="password" type="password" autoComplete="current-password" required />
          </Field>
          <div><button className="primary">{action.pending ? 'Signing in…' : 'Sign in'}</button></div>
        </fieldset>
      </form>
    </section>
  </main>
}

function EditionWorkspace() {
  const events = useResource<EventEdition[]>('/events')
  const staff = useResource<Staff[]>('/staff')
  const [selected, setSelected] = useState<number>()
  const current = selected ?? events.data?.[0]?.id
  const error = events.error || staff.error

  return <>
    <div className="section-heading dashboard-heading"><h1>Event dashboard</h1>
      {!!events.data?.length && <Field name="edition" label="Edition">
        <select id="edition" value={current} onChange={event => setSelected(Number(event.target.value))}>
          {events.data.map(edition => <option key={edition.id} value={edition.id}>{edition.name}</option>)}
        </select>
      </Field>}
    </div>
    <Feedback error={error} />
    {!error && (!events.data || !staff.data) && <p role="status">Loading the staff workspace…</p>}
    {events.data?.length === 0 && <p>No event editions available.</p>}
    {current && staff.data && <EventWorkspace key={current} eventId={current} staff={staff.data} />}
  </>
}

type Filter = 'open' | 'overdue' | 'confirmed' | 'delivery'

const labels: Record<Filter, string> = {
  open: 'Open inquiries', overdue: 'Overdue follow-ups', confirmed: 'Confirmed sponsorships', delivery: 'Delivery progress',
}

function EventWorkspace({ eventId, staff }: { eventId: number; staff: Staff[] }) {
  const [revision, setRevision] = useState(0)
  const [filter, setFilter] = useState<Filter>()
  const [selected, setSelected] = useState<number>()
  const dashboard = useResource<Dashboard>(`/events/${eventId}/dashboard`, revision)
  const partners = useResource<PipelineRow[]>(`/partnerships?event_id=${eventId}`, revision)
  const stats = dashboard.data
  const error = dashboard.error || partners.error

  const metricValues: Record<Filter, number | string> | undefined = stats && {
    open: stats.open_ids.length, overdue: stats.overdue_ids.length,
    confirmed: usd.format(stats.confirmed_cents / 100),
    delivery: `${stats.delivered_count} / ${stats.commitments.length}`,
  }
  const appliedIds = stats && {
    open: stats.open_ids, overdue: stats.overdue_ids, confirmed: stats.confirmed_ids,
    delivery: stats.commitments.map(item => item.partnership_id),
  }
  const filtered = filter && appliedIds ? partners.data?.filter(row => appliedIds[filter].includes(row.id)) : partners.data
  const refresh = () => setRevision(previous => previous + 1)

  return <>
    <Feedback error={error} />
    {!error && (!stats || !partners.data) && <p role="status">Loading event records…</p>}
    {metricValues && stats && <section aria-label="Event metrics">
      <div className="metric-ribbon">
        {(Object.keys(labels) as Filter[]).map(key => <button key={key} type="button" className="metric"
          aria-controls="pipeline" aria-pressed={filter === key} onClick={() => setFilter(filter === key ? undefined : key)}>
          <span>{labels[key]}</span><strong>{metricValues[key]}</strong>
        </button>)}
      </div>
      <p className="meta metric-date">As of <time dateTime={stats.as_of}>{stats.as_of}</time> · {stats.timezone}</p>
    </section>}
    {partners.data && <section id="pipeline" aria-labelledby="pipeline-heading">
      <div className="section-heading"><h2 id="pipeline-heading">Partnership pipeline</h2>
        <div className="actions">
          {filter && <button type="button" className="secondary" onClick={() => setFilter(undefined)}>Clear {labels[filter].toLowerCase()} filter</button>}
          <a className="button gold" href="/">Submit an inquiry</a>
        </div></div>
      {filter && <p role="status" className="muted">Showing {labels[filter].toLowerCase()} · {filtered?.length ?? 0} partnerships</p>}
      {filtered?.length ? <div className="table-box" tabIndex={0} role="region" aria-label="Partnership records">
        <table>
          <thead><tr><th scope="col">Partner</th><th scope="col">Stage</th><th scope="col">Owner</th>
            <th scope="col">Follow-up</th>{filter === 'confirmed' && <th scope="col">Agreed amount</th>}</tr></thead>
          <tbody>{filtered.map(row => <tr key={row.id} className={selected === row.id ? 'selected-row' : undefined}>
            <th scope="row"><button className="text-button" aria-controls="partnership-detail" aria-expanded={selected === row.id}
              type="button" onClick={() => setSelected(selected === row.id ? undefined : row.id)}>{row.organization}</button></th>
            <td><span className="stage-label">{row.stage}</span></td>
            <td>{staff.find(person => person.id === row.owner_id)?.name || 'Unassigned'}</td>
            <td>{row.follow_up ? <time dateTime={row.follow_up}>{row.follow_up}</time> : '—'}</td>
            {filter === 'confirmed' && <td>{usd.format((row.agreed_cents ?? 0) / 100)}</td>}
          </tr>)}</tbody>
        </table>
      </div> : <p className="empty">{filter ? 'No records contribute to this metric.' : 'No partnerships for this edition yet.'}</p>}
      {filter === 'delivery' && !!stats?.commitments.length && <div className="panel delivery-trace">
        <h3>Commitments included in delivery progress</h3>
        <ul className="item-list">{stats.commitments.map(row => <li key={row.id}><div>
          <strong>{row.title}</strong><small>{row.status}</small></div>
          <button className="text-button" type="button" onClick={() => setSelected(row.partnership_id)}>
            {partners.data?.find(partner => partner.id === row.partnership_id)?.organization}
          </button>
        </li>)}</ul>
      </div>}
    </section>}
    {selected && <PartnershipDetail key={selected} partnershipId={selected} staff={staff} refreshDashboard={refresh} />}
  </>
}
