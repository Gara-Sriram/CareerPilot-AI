import axios from 'axios'

export const api = axios.create({ baseURL: '/api', withCredentials: true, timeout: 45000 })

export async function get<T>(path: string): Promise<T> {
  return (await api.get<T>(path)).data
}

export async function post<T>(path: string, data?: unknown): Promise<T> {
  return (await api.post<T>(path, data)).data
}

export function message(error: unknown) {
  if (axios.isAxiosError(error)) {
    if (typeof error.response?.data?.detail === 'string') return error.response.data.detail
    if (error.code === 'ECONNABORTED') return 'The request took too long. Please try again.'
    if (!error.response) return 'Unable to reach CareerPilot. Check the server and try again.'
  }
  return 'Something went wrong. Please try again.'
}

export function dateLabel(value: string, time = false) {
  return new Intl.DateTimeFormat('en-IN', time
    ? { hour: 'numeric', minute: '2-digit' }
    : { month: 'short', day: 'numeric' }).format(new Date(value.length === 10 ? value + 'T00:00:00' : value))
}

export const percent = (value: number | null | undefined) => value == null ? '—' : `${value}%`
export const terminal = (status: string) => ['completed', 'failed', 'interrupted'].includes(status)
