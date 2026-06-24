const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

function getToken() {
  if (typeof window === 'undefined') return null
  return localStorage.getItem('token')
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let res: Response
  try {
    res = await fetch(`${API_URL}${path}`, { ...options, headers })
  } catch {
    throw new Error('Cannot reach the server. Start the backend: uvicorn app.main:app --reload --port 8000')
  }
  const data = await res.json().catch(() => ({}))

  if (res.status === 401 && typeof window !== 'undefined') {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    window.location.href = '/login'
  }

  if (!res.ok) throw new Error(data.detail || 'Request failed')
  return data as T
}

export const api = {
  register: (body: { username: string; email: string; password: string }) =>
    request('/register', { method: 'POST', body: JSON.stringify(body) }),
  login: (body: { email: string; password: string }) =>
    request('/login', { method: 'POST', body: JSON.stringify(body) }),
  getProfile: () => request('/profile'),
  getHistory: () => request<{ conversations: Conversation[]; total: number }>('/history'),
  getChat: (id: string) => request<ConversationDetail>(`/chat/${id}`),
  deleteChat: (id: string) => request(`/chat/${id}`, { method: 'DELETE' }),
  sendChat: (body: { message: string; conversation_id?: string; agent_type?: string }) =>
    request('/chat', { method: 'POST', body: JSON.stringify(body) }),
  generateImage: (prompt: string) =>
    request<{ url: string; prompt: string }>('/image/generate', { method: 'POST', body: JSON.stringify({ prompt }) }),
  listDatasets: () => request<DatasetInfo[]>('/data/datasets'),
  uploadDataset: async (file: File): Promise<DatasetUpload> => {
    const token = getToken()
    const form = new FormData()
    form.append('file', file)
    const res = await fetch(`${API_URL}/data/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      const detail = data.detail || 'Upload failed'
      if (res.status === 404) {
        throw new Error('Data Lab API not found. Restart the backend: uvicorn app.main:app --reload --port 8000')
      }
      throw new Error(detail)
    }
    return data as DatasetUpload
  },
  analyzeDataset: (datasetId: string) =>
    request<DatasetAnalysis>(`/data/analyze/${datasetId}`, { method: 'POST' }),
  deleteDataset: (datasetId: string) =>
    request(`/data/datasets/${datasetId}`, { method: 'DELETE' }),
}

export type User = { id: string; username: string; email: string; created_at: string }
export type Conversation = { id: string; title: string; agent_type: string; created_at: string; updated_at: string; message_count: number }
export type Message = { id?: string; role: string; content: string; agent_used?: string; created_at?: string }
export type ConversationDetail = { id: string; title: string; agent_type: string; messages: Message[]; created_at: string; updated_at: string }

export type DatasetInfo = { id: string; filename: string }
export type DatasetUpload = {
  dataset_id: string
  filename: string
  rows: number
  column_count: number
  columns: { name: string; dtype: string }[]
  preview: Record<string, string>[]
}
export type DatasetAnalysis = {
  dataset_id: string
  rows: number
  column_count: number
  duplicate_rows: number
  missing_total: number
  numeric_columns: string[]
  report_markdown: string
  charts: { title: string; image_base64: string }[]
}

export async function streamChat(
  body: { message: string; conversation_id?: string; agent_type?: string; dataset_id?: string },
  onEvent: (event: StreamEvent) => void
) {
  const token = getToken()
  const res = await fetch(`${API_URL}/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  })

  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Stream failed')
  }

  const reader = res.body?.getReader()
  if (!reader) throw new Error('No stream')

  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          onEvent(JSON.parse(line.slice(6)))
        } catch { /* skip */ }
      }
    }
  }
}

export type StreamEvent =
  | { type: 'start'; agent: string }
  | { type: 'token'; content: string; agent: string }
  | { type: 'done'; conversation_id: string; title: string; agent: string }
  | { type: 'error'; content: string }
