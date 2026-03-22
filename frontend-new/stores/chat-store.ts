import { create } from 'zustand'
import { Message, Source } from '@/types'

interface ChatState {
  messages: Message[]
  isLoading: boolean
  currentAnswer: string
  sources: Source[]

  addMessage: (message: Message) => void
  setCurrentAnswer: (answer: string) => void
  setSources: (sources: Source[]) => void
  setLoading: (loading: boolean) => void
  clearMessages: () => void
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  isLoading: false,
  currentAnswer: '',
  sources: [],

  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),

  setCurrentAnswer: (answer) => set({ currentAnswer: answer }),

  setSources: (sources) => set({ sources }),

  setLoading: (loading) => set({ isLoading: loading }),

  clearMessages: () => set({ messages: [], currentAnswer: '', sources: [] }),
}))
