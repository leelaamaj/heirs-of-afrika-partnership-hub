export class ApiError extends Error {
  constructor(public status: number, message: string, public fields: Record<string, string> = {}) {
    super(message)
  }
}

export async function api<T>(path: string, options: { method?: string; data?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const { method = 'GET', data, signal } = options
  const response = await fetch(`/api${path}`, {
    method, signal,
    headers: method === 'GET' ? {} : { 'Content-Type': 'application/json', 'X-Hub-Request': '1' },
    body: data === undefined ? undefined : JSON.stringify(data),
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    const detail: unknown = payload.detail
    if (Array.isArray(detail)) {
      const fields: Record<string, string> = {}
      const general: string[] = []
      for (const item of detail) {
        const field = item.loc.at(-1)
        const message = String(item.msg).replace(/^Value error, /, '')
        if (field !== 'body') fields[field] = message
        else general.push(message)
      }
      throw new ApiError(response.status, general.join(' ') || Object.values(fields).join(' '), fields)
    }
    throw new ApiError(response.status, typeof detail === 'string' ? detail : 'The server could not complete the request.')
  }
  return response.status === 204 ? undefined as T : response.json() as Promise<T>
}
