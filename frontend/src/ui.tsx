import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { api, ApiError } from './api'
import type { Staff } from './types'

export function useResource<T>(url: string, revision = 0) {
  const [result, setResult] = useState<{ url: string; data?: T; error?: Error }>({ url })
  useEffect(() => {
    const request = new AbortController()
    api<T>(url, { signal: request.signal }).then(
      data => setResult({ url, data }),
      error => { if (!request.signal.aborted) setResult({ url, error }) },
    )
    return () => request.abort()
  }, [url, revision])
  return result.url === url ? result : { url }
}

export function useAction() {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<ApiError | undefined>()
  const [notice, setNotice] = useState('')
  async function run(action: () => Promise<void>, message = '') {
    setPending(true)
    setError(undefined)
    setNotice('')
    try {
      await action()
      setNotice(message)
    } catch (failure) {
      setError(failure instanceof ApiError ? failure : new ApiError(0, 'The Hub could not be reached. Try again.'))
    } finally {
      setPending(false)
    }
  }
  return { pending, error, notice, run }
}

export function Feedback({ error, notice }: { error?: Error; notice?: string }) {
  return <>{error && <p className="feedback error" role="alert">{error.message}</p>}
    {notice && <p className="feedback success" role="status">{notice}</p>}</>
}

export function Field({ name, label, error, children }: {
  name: string; label: string; error?: string; children: ReactNode
}) {
  return <div className="field"><label htmlFor={name}>{label}</label>
    {children}
    {error && <small id={`${name}-error`} className="error-text">{error}</small>}
  </div>
}

export function OwnerOptions({ staff }: { staff: Staff[] }) {
  return <><option value="">Unassigned</option>
    {staff.map(person => <option key={person.id} value={person.id}>{person.name}</option>)}</>
}

export function form(event: FormEvent<HTMLFormElement>) {
  event.preventDefault()
  return new FormData(event.currentTarget)
}

export function value(data: FormData, name: string) {
  return String(data.get(name) || '')
}

export function id(data: FormData, name: string) {
  return Number(value(data, name)) || null
}

export function cents(raw: string) {
  if (!raw) return null
  if (!/^\d{1,9}(\.\d{1,2})?$/.test(raw)) throw new ApiError(422, 'Use dollars with up to two decimal places.')
  const [dollars, fraction = ''] = raw.split('.')
  return Number(dollars) * 100 + Number(fraction.padEnd(2, '0'))
}

export function dollars(centsValue: number | null) {
  return centsValue === null ? '' : (centsValue / 100).toFixed(2)
}

export const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
