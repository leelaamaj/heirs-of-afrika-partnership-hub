import { type FormEvent } from 'react'
import { api } from './api'
import { interests, type EventEdition } from './types'
import { Feedback, Field, form, useAction, useResource, value } from './ui'

export function PublicInquiry() {
  const editions = useResource<EventEdition[]>('/public/events')
  const action = useAction()

  function submit(event: FormEvent<HTMLFormElement>) {
    const data = form(event)
    void action.run(async () => {
      await api('/inquiries', {
        method: 'POST',
        data: {
          event_id: Number(data.get('event_id')), organization: value(data, 'organization'),
          contact_name: value(data, 'contact_name'), email: value(data, 'email'),
          interest: value(data, 'interest'), message: value(data, 'message'),
        },
      })
    }, 'Your inquiry was received.')
  }

  function errorProps(name: string) {
    const issue = action.error?.fields[name]
    return { 'aria-invalid': issue ? true : undefined, 'aria-describedby': issue ? `${name}-error` : undefined }
  }

  return <main id="main" className="inquiry-layout">
    <section className="inquiry-hero">
      <p className="edition-name">International Women of Power</p>
      <h1>Explore a partnership</h1>
      <p>Tell us about your organization and what you’d like to bring to the event.</p>
    </section>
    <section className="inquiry-panel">
      {editions.error ? <Feedback error={editions.error} /> : !editions.data ? <p role="status">Loading event editions…</p>
        : !editions.data.length ? <p>There are no editions accepting inquiries right now.</p>
        : action.notice ? <div className="confirmation">
          <h2 ref={node => node?.focus()} tabIndex={-1}>Your inquiry was received.</h2>
          <p role="status">Thank you for reaching out. The partnerships team can now review your inquiry.</p>
          <a href="/">Submit another inquiry</a>
        </div> : <form onSubmit={submit}>
          <h2>Sponsor inquiry</h2>
          <p className="muted">Use fictional contact details in this portfolio demo.</p>
          <Feedback error={action.error} />
          <fieldset disabled={action.pending} className="form-grid">
            <Field name="event_id" label="Event edition" error={action.error?.fields.event_id}>
              <select id="event_id" name="event_id" required {...errorProps('event_id')}>
                {editions.data.map(edition => <option key={edition.id} value={edition.id}>{edition.name}</option>)}
              </select>
            </Field>
            <Field name="interest" label="Partnership interest" error={action.error?.fields.interest}>
              <select id="interest" name="interest" required defaultValue="" {...errorProps('interest')}>
                <option value="" disabled>Choose an interest</option>
                {interests.map(interest => <option key={interest}>{interest}</option>)}
              </select>
            </Field>
            <Field name="organization" label="Organization" error={action.error?.fields.organization}>
              <input id="organization" name="organization" maxLength={100} autoComplete="organization" required {...errorProps('organization')} />
            </Field>
            <Field name="contact_name" label="Contact name" error={action.error?.fields.contact_name}>
              <input id="contact_name" name="contact_name" maxLength={100} autoComplete="name" required {...errorProps('contact_name')} />
            </Field>
            <Field name="email" label="Work email" error={action.error?.fields.email}>
              <input id="email" name="email" type="email" maxLength={160} autoComplete="email" required {...errorProps('email')} />
            </Field>
            <div className="wide"><Field name="message" label="What would you like to explore? (optional)" error={action.error?.fields.message}>
              <textarea id="message" name="message" maxLength={1200} rows={4} {...errorProps('message')} />
            </Field></div>
            <div className="wide"><button className="primary">{action.pending ? 'Submitting…' : 'Submit inquiry'}</button></div>
          </fieldset>
        </form>}
    </section>
  </main>
}
