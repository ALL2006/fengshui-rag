import { create } from 'zustand'
import { User } from '@/types'
import { getAccessToken, setTokens, clearTokens } from '@/lib/api/client'

interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  setUser: (user: User | null) => void
  login: (accessToken: string, refreshToken: string, user: User) => void
  logout: () => void
  checkAuth: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  // 初始化为false，避免服务端/客户端hydration不一致
  isAuthenticated: false,
  isLoading: true,

  setUser: (user) => set({ user }),

  login: (accessToken, refreshToken, user) => {
    setTokens(accessToken, refreshToken)
    set({ user, isAuthenticated: true })
  },

  logout: () => {
    clearTokens()
    set({ user: null, isAuthenticated: false })
  },

  checkAuth: () => {
    const hasToken = !!getAccessToken()
    set({ isAuthenticated: hasToken, isLoading: false })
  },
}))
