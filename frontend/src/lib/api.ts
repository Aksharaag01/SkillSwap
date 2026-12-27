import axios, { AxiosError } from 'axios'

/** Every failed request becomes one of these. The server's error shape is in docs/06-api.md. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

function firstText(value: unknown): string {
  if (typeof value === 'string') return value
  if (value && typeof value === 'object') return firstText(Object.values(value)[0])
  return ''
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error
  if (!(error instanceof AxiosError) || !error.response) {
    return new ApiError('We could not reach SkillSwap. Check your connection and try again.', 0, 'network')
  }
  const { status, data } = error.response
  const body = data?.error
  if (!body?.message) {
    return new ApiError('Something went wrong on our side. Try again in a moment.', status, 'server_error')
  }
  const fields = Object.fromEntries(
    Object.entries(body.fields ?? {}).map(([name, value]) => [name, firstText(value)]),
  )
  return new ApiError(body.message, status, body.code, fields)
}

export const http = axios.create({
  baseURL: '/api/v1',
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
  withXSRFToken: true,
  timeout: 20_000,
})

http.interceptors.request.use(async (config) => {
  const isWrite = !['get', 'head', 'options'].includes(config.method ?? 'get')
  if (isWrite && !document.cookie.includes('csrftoken=')) await axios.get('/api/v1/auth/csrf/')
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(toApiError(error)),
)

export type Params = Record<string, string | number | undefined>

export const get = async <T>(path: string, params?: Params) => (await http.get<T>(path, { params })).data
export const post = async <T = void>(path: string, body?: unknown) => (await http.post<T>(path, body)).data
export const patch = async <T = void>(path: string, body: unknown) => (await http.patch<T>(path, body)).data
export const put = async <T = void>(path: string, body: unknown) => (await http.put<T>(path, body)).data
export const del = async (path: string) => {
  await http.delete(path)
}
/** Send a file as multipart form data. */
export const upload = <T>(path: string, fields: Record<string, string | Blob>) => {
  const form = new FormData()
  for (const [name, value] of Object.entries(fields)) form.append(name, value)
  return post<T>(path, form)
}
