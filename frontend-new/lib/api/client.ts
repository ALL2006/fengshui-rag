import { LoginResponse, LoginRequest, RegisterRequest, ChatResponse, ChatRequest, KnowledgeStatus, StreamChunk } from '@/types'

const BASE_URL = '/rag/api'
const TOKEN_KEY = 'rag_access_token'
const REFRESH_TOKEN_KEY = 'rag_refresh_token'

// Token管理
export function getAccessToken(): string | null {
  if (typeof window === 'undefined') return null
  return localStorage.getItem(TOKEN_KEY)
}

export function getRefreshToken(): string | null {
  if (typeof window === 'undefined') return null
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function setTokens(accessToken: string, refreshToken: string): void {
  localStorage.setItem(TOKEN_KEY, accessToken)
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken)
}

export function clearTokens(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

export function isAuthenticated(): boolean {
  return !!getAccessToken()
}

// 基础请求函数
async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAccessToken()

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ message: '请求失败' }))
    throw new Error(error.message || error.detail || '请求失败')
  }

  return response.json()
}

// 认证API
export const authApi = {
  login: async (data: LoginRequest): Promise<LoginResponse> => {
    const result = await request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    })
    if (result.token) {
      setTokens(result.token.access_token, result.token.refresh_token)
    }
    return result
  },

  register: async (data: RegisterRequest): Promise<{ message: string }> => {
    return request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  logout: async (): Promise<void> => {
    try {
      await request('/auth/logout', { method: 'POST' })
    } finally {
      clearTokens()
    }
  },

  refresh: async (): Promise<void> => {
    const refreshToken = getRefreshToken()
    if (!refreshToken) throw new Error('No refresh token')

    const response = await fetch(`${BASE_URL}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    })

    if (!response.ok) {
      clearTokens()
      throw new Error('Token refresh failed')
    }

    const data = await response.json()
    setTokens(data.access_token, data.refresh_token)
  },
}

// 聊天API
export const chatApi = {
  ask: async (data: ChatRequest): Promise<ChatResponse> => {
    return request('/chat/ask', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  askStream: async (
    data: ChatRequest,
    onChunk: (chunk: StreamChunk) => void,
    onError: (error: Error) => void
  ): Promise<void> => {
    const token = getAccessToken()
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    }
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    try {
      const response = await fetch(`${BASE_URL}/chat/ask/stream`, {
        method: 'POST',
        headers,
        body: JSON.stringify(data),
      })

      if (!response.ok) {
        throw new Error('请求失败')
      }

      const reader = response.body?.getReader()
      if (!reader) throw new Error('No reader')

      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            if (data === '[DONE]') {
              onChunk({ type: 'done' })
              return
            }
            try {
              const parsed = JSON.parse(data)
              onChunk(parsed)
            } catch {
              // 忽略解析错误
            }
          }
        }
      }
    } catch (error) {
      onError(error instanceof Error ? error : new Error('Unknown error'))
    }
  },

  askPublic: async (data: ChatRequest): Promise<ChatResponse> => {
    return request('/chat/ask/public', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },
}

// 知识库API
export const knowledgeApi = {
  getStatus: async (): Promise<KnowledgeStatus> => {
    return request('/knowledge/status')
  },

  // 上传文档（异步模式）
  upload: async (file: File): Promise<{ status: string; message: string; task_id: string }> => {
    const formData = new FormData()
    formData.append('file', file)

    const token = getAccessToken()
    const response = await fetch(`${BASE_URL}/knowledge/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ message: '上传失败' }))
      throw new Error(error.message || '上传失败')
    }

    return response.json()
  },

  // 重建知识库（异步模式）
  rebuild: async (): Promise<{ status: string; message: string; task_id: string }> => {
    return request('/knowledge/rebuild', { method: 'POST' })
  },

  // 查询任务状态
  getTaskStatus: async (taskId: string): Promise<{
    status: string
    data: {
      task_id: string
      task_type: string
      status: 'pending' | 'running' | 'completed' | 'failed'
      progress: number
      message: string
      result?: Record<string, unknown>
      error?: string
      created_at?: string
      started_at?: string
      completed_at?: string
    }
  }> => {
    return request(`/knowledge/task/${taskId}`)
  },

  // 轮询任务直到完成
  pollTask: async (
    taskId: string,
    onProgress?: (progress: number, message: string) => void,
    intervalMs: number = 1000,
    maxAttempts: number = 300
  ): Promise<{
    success: boolean
    result?: Record<string, unknown>
    error?: string
  }> => {
    for (let i = 0; i < maxAttempts; i++) {
      const response = await knowledgeApi.getTaskStatus(taskId)
      const task = response.data

      if (onProgress) {
        onProgress(task.progress, task.message)
      }

      if (task.status === 'completed') {
        return { success: true, result: task.result }
      }

      if (task.status === 'failed') {
        return { success: false, error: task.error }
      }

      // 等待后继续轮询
      await new Promise(resolve => setTimeout(resolve, intervalMs))
    }

    return { success: false, error: '轮询超时' }
  },

  // 列出所有任务
  listTasks: async (taskType?: string): Promise<{
    status: string
    data: Array<{
      task_id: string
      task_type: string
      status: string
      progress: number
      message: string
      created_at?: string
    }>
  }> => {
    const query = taskType ? `?task_type=${taskType}` : ''
    return request(`/knowledge/tasks${query}`)
  },
}
