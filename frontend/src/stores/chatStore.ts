import { create } from 'zustand'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

interface SourceInfo {
  title: string
  file: string
  similarity: number
}

interface KnowledgeStatus {
  status: string
  total_documents: number
  total_chunks: number
  last_updated: string
}

interface ChatState {
  // Chat state
  messages: Message[]
  sources: SourceInfo[]
  isLoading: boolean
  isStreaming: boolean

  // Knowledge state
  knowledgeStatus: KnowledgeStatus | null

  // Actions
  addMessage: (message: Message) => void
  clearMessages: () => void
  setSources: (sources: SourceInfo[]) => void
  setLoading: (loading: boolean) => void
  setStreaming: (streaming: boolean) => void
  setKnowledgeStatus: (status: KnowledgeStatus) => void
}

export const useChatStore = create<ChatState>((set, get) => ({
  // Initial state
  messages: [],
  sources: [],
  isLoading: false,
  isStreaming: false,
  knowledgeStatus: null,

  // Actions
  addMessage: (message) =>
    set((state) => ({
      messages: [...state.messages, message],
    })),

  clearMessages: () => set({ messages: [], sources: [] }),

  setSources: (sources) => set({ sources }),

  setLoading: (isLoading) => set({ isLoading }),

  setStreaming: (isStreaming) => set({ isStreaming }),

  setKnowledgeStatus: (knowledgeStatus) => set({ knowledgeStatus }),
}))