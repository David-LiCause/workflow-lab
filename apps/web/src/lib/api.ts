// Shared fetch helper. Paths are relative to /api, which Vite proxies to the FastAPI app.

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
  }
}

export async function apiGet<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined && value !== "") query.set(key, String(value))
  }
  const url = `/api${path}${query.size ? `?${query}` : ""}`
  const response = await fetch(url)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(response.status, body?.detail ?? `${response.status} ${response.statusText}`)
  }
  return response.json() as Promise<T>
}
