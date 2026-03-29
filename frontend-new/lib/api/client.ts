import { LoginResponse, LoginRequest, RegisterRequest, ChatResponse, ChatRequest, KnowledgeStatus, StreamChunk, BaziChartRequest, BaziChartResponse, BaziAnalyzeRequest, BaziAnalyzeResponse, UserProfile, UserProfileUpdate, ChartHistoryListResponse, UserFavoriteListResponse, UserFavoriteCreate, UserFavorite, UserSettings, UserSettingsUpdate, AdminUserListResponse, AdminUser, AdminStats } from '@/types'

const BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || '/rag/api'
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

// 八字排盘API
export const baziApi = {
  // 创建八字命盘
  createChart: async (data: BaziChartRequest): Promise<BaziChartResponse> => {
    return request('/tools/bazi/chart', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  // 分析八字命盘
  analyzeChart: async (data: BaziAnalyzeRequest): Promise<BaziAnalyzeResponse> => {
    return request('/tools/bazi/analyze', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },
}

// 用户API
export const userApi = {
  // 获取用户信息
  getProfile: async (): Promise<UserProfile> => {
    return request('/user/profile')
  },

  // 更新用户信息
  updateProfile: async (data: UserProfileUpdate): Promise<UserProfile> => {
    return request('/user/profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  },

  // 获取排盘历史
  getCharts: async (params?: { chart_type?: string; page?: number; page_size?: number }): Promise<ChartHistoryListResponse> => {
    const query = new URLSearchParams()
    if (params?.chart_type) query.set('chart_type', params.chart_type)
    if (params?.page) query.set('page', params.page.toString())
    if (params?.page_size) query.set('page_size', params.page_size.toString())
    const queryStr = query.toString()
    return request(`/user/charts${queryStr ? '?' + queryStr : ''}`)
  },

  // 删除排盘历史
  deleteChart: async (chartId: string): Promise<void> => {
    return request(`/user/charts/${chartId}`, { method: 'DELETE' })
  },

  // 获取收藏列表
  getFavorites: async (targetType?: string): Promise<UserFavoriteListResponse> => {
    const query = targetType ? `?target_type=${targetType}` : ''
    return request(`/user/favorites${query}`)
  },

  // 添加收藏
  addFavorite: async (data: UserFavoriteCreate): Promise<UserFavorite> => {
    return request('/user/favorites', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },

  // 删除收藏
  removeFavorite: async (favoriteId: string): Promise<void> => {
    return request(`/user/favorites/${favoriteId}`, { method: 'DELETE' })
  },

  // 获取用户设置
  getSettings: async (): Promise<UserSettings> => {
    return request('/user/settings')
  },

  // 更新用户设置
  updateSettings: async (data: UserSettingsUpdate): Promise<UserSettings> => {
    return request('/user/settings', {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  },
}

// 管理后台API
export const adminApi = {
  // 获取用户列表
  getUsers: async (params?: { page?: number; page_size?: number; role?: string; is_active?: boolean; search?: string }): Promise<AdminUserListResponse> => {
    const query = new URLSearchParams()
    if (params?.page) query.set('page', params.page.toString())
    if (params?.page_size) query.set('page_size', params.page_size.toString())
    if (params?.role) query.set('role', params.role)
    if (params?.is_active !== undefined) query.set('is_active', params.is_active.toString())
    if (params?.search) query.set('search', params.search)
    const queryStr = query.toString()
    return request(`/admin/users${queryStr ? '?' + queryStr : ''}`)
  },

  // 获取用户详情
  getUser: async (userId: string): Promise<AdminUser> => {
    return request(`/admin/users/${userId}`)
  },

  // 禁用用户
  deactivateUser: async (userId: string): Promise<void> => {
    return request(`/admin/users/${userId}/deactivate`, { method: 'POST' })
  },

  // 激活用户
  activateUser: async (userId: string): Promise<void> => {
    return request(`/admin/users/${userId}/activate`, { method: 'POST' })
  },

  // 获取系统统计
  getStats: async (): Promise<AdminStats> => {
    return request('/admin/stats')
  },
}
