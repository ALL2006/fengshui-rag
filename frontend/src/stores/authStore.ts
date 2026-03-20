/**
 * 认证状态管理
 */
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import {
  authApi,
  getAccessToken,
  setTokens,
  clearTokens,
  isAuthenticated as checkAuth,
} from '../services/api'

interface User {
  id: string
  username: string
  email?: string
  role: string
  is_active: boolean
  created_at: string
}

interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null

  // Actions
  login: (username: string, password: string) => Promise<boolean>
  logout: () => Promise<void>
  register: (username: string, password: string, email?: string) => Promise<boolean>
  checkAuth: () => void
  clearError: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      login: async (username: string, password: string) => {
        set({ isLoading: true, error: null })

        try {
          const result = await authApi.login(username, password) as any

          set({
            user: result.user,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          })

          return true
        } catch (error: any) {
          const errorMessage = error?.response?.data?.error?.message || '登录失败'
          set({
            isLoading: false,
            error: errorMessage,
          })
          return false
        }
      },

      logout: async () => {
        try {
          await authApi.logout()
        } catch (error) {
          console.error('Logout error:', error)
        } finally {
          set({
            user: null,
            isAuthenticated: false,
            error: null,
          })
        }
      },

      register: async (username: string, password: string, email?: string) => {
        set({ isLoading: true, error: null })

        try {
          await authApi.register(username, password, email)
          // 注册成功后自动登录
          return get().login(username, password)
        } catch (error: any) {
          const errorMessage = error?.response?.data?.error?.message || '注册失败'
          set({
            isLoading: false,
            error: errorMessage,
          })
          return false
        }
      },

      checkAuth: () => {
        const isAuth = checkAuth()
        set({ isAuthenticated: isAuth })
      },

      clearError: () => {
        set({ error: null })
      },
    }),
    {
      name: 'rag-auth-storage',
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

// 初始化时检查认证状态
useAuthStore.getState().checkAuth()
