/**
 * API 服务 - 带认证支持
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'
import { message } from 'antd'

// API 基础路径（支持子路径部署）
const BASE_URL = import.meta.env.BASE_URL
  ? `${import.meta.env.BASE_URL}api`
  : '/rag/api'

// Token 存储
const TOKEN_KEY = 'rag_access_token'
const REFRESH_TOKEN_KEY = 'rag_refresh_token'

// 创建 axios 实例
const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 获取存储的 Token
export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

// 存储 Token
export function setTokens(accessToken: string, refreshToken: string): void {
  localStorage.setItem(TOKEN_KEY, accessToken)
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken)
}

// 清除 Token
export function clearTokens(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

// 检查是否已登录
export function isAuthenticated(): boolean {
  return !!getAccessToken()
}

// 请求拦截器 - 添加认证头
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = getAccessToken()
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error: AxiosError) => {
    return Promise.reject(error)
  }
)

// 响应拦截器 - 处理认证错误
api.interceptors.response.use(
  (response) => {
    return response.data
  },
  async (error: AxiosError<any>) => {
    const { response, config } = error

    if (response) {
      const status = response.status
      const errorCode = response.data?.error?.code

      switch (status) {
        case 401:
          // Token 过期，尝试刷新
          if (errorCode === 'TOKEN_EXPIRED') {
            try {
              const refreshToken = getRefreshToken()
              if (refreshToken) {
                const result = await authApi.refresh(refreshToken)
                setTokens(result.access_token, result.refresh_token)

                // 重试原请求
                const originalConfig = config as InternalAxiosRequestConfig
                if (originalConfig.headers) {
                  originalConfig.headers.Authorization = `Bearer ${result.access_token}`
                }
                return api(originalConfig)
              }
            } catch (refreshError) {
              // 刷新失败，清除 Token 并跳转登录
              clearTokens()
              window.location.href = '/rag/login'
            }
          } else {
            // 其他 401 错误
            clearTokens()
            message.error('请先登录')
            window.location.href = '/rag/login'
          }
          break

        case 403:
          message.error('权限不足')
          break

        case 429:
          const retryAfter = response.data?.error?.details?.retry_after || 60
          message.warning(`请求过于频繁，请 ${retryAfter} 秒后重试`)
          break

        case 500:
          const errorMsg = response.data?.error?.message || '服务器内部错误'
          message.error(errorMsg)
          break

        default:
          const msg = response.data?.error?.message || '网络错误'
          message.error(msg)
      }
    } else if (error.request) {
      message.error('网络连接失败，请检查网络设置')
    } else {
      message.error('请求配置错误')
    }

    return Promise.reject(error)
  }
)

// ==================== 认证 API ====================
export const authApi = {
  login: async (username: string, password: string) => {
    const result = await api.post('/auth/login', { username, password }) as any
    if (result.token) {
      setTokens(result.token.access_token, result.token.refresh_token)
    }
    return result
  },

  register: async (username: string, password: string, email?: string) => {
    return api.post('/auth/register', { username, password, email })
  },

  logout: async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      clearTokens()
    }
  },

  refresh: async (refreshToken: string) => {
    const result = await api.post('/auth/refresh', { refresh_token: refreshToken }) as any
    return result
  },
}

// ==================== 聊天 API ====================
export const chatApi = {
  ask: (question: string, history?: any[]) => {
    return api.post('/chat/ask', { question, history })
  },

  askStream: async (question: string, history?: any[]) => {
    const token = getAccessToken()
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    }

    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    const baseUrl = import.meta.env.BASE_URL || '/rag/'
    return fetch(`${baseUrl}api/chat/ask/stream`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ question, history }),
    })
  },

  // 公开接口（无需认证）
  askPublic: (question: string, history?: any[]) => {
    return api.post('/chat/ask/public', { question, history })
  },
}

// ==================== 知识库 API ====================
export const knowledgeApi = {
  getStatus: () => {
    return api.get('/knowledge/status')
  },

  uploadDocument: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/knowledge/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
  },

  rebuild: () => {
    return api.post('/knowledge/rebuild')
  },

  clear: () => {
    return api.delete('/knowledge/clear')
  },
}

export default api
