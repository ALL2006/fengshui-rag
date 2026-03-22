// 认证相关
export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  password: string
  email?: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface LoginResponse {
  message: string
  token: TokenResponse
  user: User
}

export interface User {
  id: number
  username: string
  email?: string
  role: 'ADMIN' | 'USER' | 'GUEST'
  created_at: string
}

// 聊天相关
export interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp?: string
}

export interface ChatRequest {
  question: string
  history?: Message[]
}

export interface Source {
  title: string
  file: string
  similarity: number
}

export interface ChatResponse {
  answer: string
  sources: Source[]
  context_used: boolean
}

export interface StreamChunk {
  type: 'content' | 'sources' | 'error' | 'done'
  content?: string
  sources?: Source[]
  message?: string
  code?: string
}

// 知识库相关
export interface KnowledgeStatus {
  documents: number
  chunks: number
  bm25_chunks?: number
  vocabulary?: number
  last_update: string
}

export interface UploadResponse {
  message: string
  filename: string
  chunks?: number
}

// 八字排盘相关
export interface BaziChartRequest {
  name?: string
  gender: 'male' | 'female'
  birth_type: 'solar' | 'lunar'
  birth_year: number
  birth_month: number
  birth_day: number
  birth_hour: number
  birth_minute: number
}

export interface BaziPillar {
  stem: string
  branch: string
  nayin: string
  wuxing: string
  is_day_master?: boolean
}

export interface BaziChartResponse {
  chart_id: string
  basic_info: {
    name: string | null
    gender: string
    birth_time: string
    lunar_time: string
  }
  four_pillars: {
    year: BaziPillar
    month: BaziPillar
    day: BaziPillar
    hour: BaziPillar
  }
  five_elements: Record<string, number>
  ten_gods: Record<string, string>
  shensha: Array<{ name: string; position: string }>
  dayun: Array<{
    order: number
    stem: string
    branch: string
    age_range: string
  }>
  liunian: Record<string, { stem: string; branch: string }>
}

export interface BaziAnalyzeRequest {
  chart_id?: string
  birth_data?: BaziChartRequest
  analysis_type: 'full' | 'basic' | 'career' | 'marriage'
}

export interface BaziAnalyzeResponse {
  chart_id: string
  analysis: {
    day_master: {
      element: string
      strength: string
      score: number
      explanation: string
    }
    geju: {
      type: string
      explanation: string
    }
    yongshen: {
      yong: string
      xi: string
      ji: string
      explanation: string
    }
    personality: string
    career: string
    marriage: string
    health: string
  }
  sources: Array<{ book: string; reference: string }>
  note: string
}

// ==================== 用户相关类型 ====================

export interface UserProfile {
  id: string
  username: string
  email?: string
  role: string
  is_active: boolean
  created_at: string
  last_login?: string
  stats: {
    questions: number
    charts: number
    favorites: number
  }
}

export interface UserProfileUpdate {
  email?: string
}

export interface ChartHistory {
  id: string
  chart_type: string
  chart_data: Record<string, unknown>
  name?: string
  created_at: string
}

export interface ChartHistoryListResponse {
  total: number
  page: number
  page_size: number
  items: ChartHistory[]
}

export interface UserFavorite {
  id: string
  target_type: string
  target_id: string
  title?: string
  created_at: string
}

export interface UserFavoriteListResponse {
  total: number
  items: UserFavorite[]
}

export interface UserFavoriteCreate {
  target_type: string
  target_id: string
  title?: string
}

export interface UserSettings {
  theme: string
  notifications_enabled: boolean
  language: string
  updated_at: string
}

export interface UserSettingsUpdate {
  theme?: string
  notifications_enabled?: boolean
  language?: string
}

// ==================== 管理后台类型 ====================

export interface AdminUser {
  id: string
  username: string
  email?: string
  role: string
  is_active: boolean
  created_at: string
  last_login?: string
  chart_count: number
  favorite_count: number
}

export interface AdminUserListResponse {
  total: number
  page: number
  page_size: number
  items: AdminUser[]
}

export interface AdminStats {
  total_users: number
  active_users: number
  total_charts: number
  total_favorites: number
  users_today: number
  charts_today: number
}
