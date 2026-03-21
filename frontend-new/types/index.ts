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
