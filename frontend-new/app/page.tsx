"use client"

import { useState, useRef, useEffect, useCallback } from "react"
import { Send, Loader2, Sparkles, BookOpen, Menu, User, LogOut, Sun, Moon, Compass } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { useTheme } from "next-themes"
import { useAuthStore } from "@/stores/auth-store"
import { useChatStore } from "@/stores/chat-store"
import { chatApi, authApi } from "@/lib/api/client"
import { Message, Source } from "@/types"
import Link from "next/link"
import { useRouter } from "next/navigation"

function Header() {
  const { theme, setTheme } = useTheme()
  const { isAuthenticated, user, logout } = useAuthStore()
  const router = useRouter()

  const handleLogout = async () => {
    await authApi.logout()
    logout()
  }

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur">
      <div className="container flex h-16 items-center justify-between">
        <Link href="/" className="flex items-center gap-2 font-bold text-xl">
          <Sparkles className="h-6 w-6 text-primary" />
          <span>风水知识问答</span>
        </Link>

        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          >
            <Sun className="h-5 w-5 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
            <Moon className="absolute h-5 w-5 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
          </Button>

          {isAuthenticated ? (
            <div className="flex items-center gap-2">
              <Avatar className="h-8 w-8">
                <AvatarFallback>{user?.username?.[0]?.toUpperCase() || "U"}</AvatarFallback>
              </Avatar>
              <span className="text-sm hidden md:inline">{user?.username}</span>
              <Button variant="ghost" size="icon" onClick={handleLogout}>
                <LogOut className="h-5 w-5" />
              </Button>
            </div>
          ) : (
            <Button asChild>
              <Link href="/auth/login">登录</Link>
            </Button>
          )}
        </div>
      </div>
    </header>
  )
}

function MessageItem({ message }: { message: Message }) {
  const isUser = message.role === "user"

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      <Avatar className="h-8 w-8">
        <AvatarFallback className={isUser ? "bg-primary text-primary-foreground" : "bg-muted"}>
          {isUser ? "我" : "AI"}
        </AvatarFallback>
      </Avatar>
      <div className={`flex-1 ${isUser ? "text-right" : ""}`}>
        <div className={`inline-block rounded-lg px-4 py-2 max-w-[80%] ${
          isUser ? "bg-primary text-primary-foreground" : "bg-muted"
        }`}>
          <p className="whitespace-pre-wrap">{message.content}</p>
        </div>
      </div>
    </div>
  )
}

function SourceDisplay({ sources }: { sources: Source[] }) {
  if (!sources || sources.length === 0) return null

  return (
    <div className="mt-4 p-4 bg-muted/50 rounded-lg">
      <h4 className="text-sm font-medium mb-2 flex items-center gap-2">
        <BookOpen className="h-4 w-4" />
        参考来源
      </h4>
      <div className="space-y-2">
        {sources.map((source, index) => (
          <div key={index} className="text-sm flex justify-between">
            <span className="text-muted-foreground">{source.title || source.file}</span>
            <Badge variant="outline">{(source.similarity * 100).toFixed(0)}%</Badge>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function Home() {
  const { isAuthenticated, checkAuth } = useAuthStore()
  const { messages, currentAnswer, sources, isLoading, addMessage, setCurrentAnswer, setSources, setLoading, clearMessages } = useChatStore()
  const [input, setInput] = useState("")
  const messagesEndRef = useRef<HTMLDivElement>(null)

  // 使用ref来解决闭包问题
  const currentAnswerRef = useRef<string>("")

  // 同步currentAnswer到ref
  useEffect(() => {
    currentAnswerRef.current = currentAnswer
  }, [currentAnswer])

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, currentAnswer])

  const handleSend = async () => {
    if (!input.trim() || isLoading) return

    const question = input.trim()
    setInput("")
    addMessage({ role: "user", content: question })
    setLoading(true)
    setCurrentAnswer("")
    setSources([])
    currentAnswerRef.current = ""

    try {
      const history = messages.map(m => ({ role: m.role, content: m.content }))

      await chatApi.askStream(
        { question, history },
        (chunk) => {
          if (chunk.type === "content" && chunk.content) {
            // 使用ref获取最新值，然后更新状态
            const newAnswer = currentAnswerRef.current + chunk.content
            currentAnswerRef.current = newAnswer
            setCurrentAnswer(newAnswer)
          } else if (chunk.type === "sources" && chunk.sources) {
            setSources(chunk.sources)
          } else if (chunk.type === "done") {
            // 使用ref中的完整答案
            addMessage({ role: "assistant", content: currentAnswerRef.current })
            setCurrentAnswer("")
            setLoading(false)
          }
        },
        (error) => {
          addMessage({ role: "assistant", content: `错误: ${error.message}` })
          setLoading(false)
        }
      )
    } catch (error) {
      addMessage({ role: "assistant", content: "发生错误，请重试" })
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header />

      <main className="flex-1 container py-6">
        <div className="max-w-4xl mx-auto">
          {messages.length === 0 && !currentAnswer ? (
            <div className="text-center py-20">
              <Sparkles className="h-16 w-16 text-primary mx-auto mb-4" />
              <h1 className="text-3xl font-bold mb-2">风水知识问答</h1>
              <p className="text-muted-foreground mb-8">
                基于RAG技术的智能问答系统，为您解答风水相关问题
              </p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto">
                {[
                  { name: "住宅风水", icon: BookOpen },
                  { name: "办公风水", icon: BookOpen },
                  { name: "八字排盘", icon: Compass, href: "/tools/bazi" },
                ].map((item) => (
                  item.href ? (
                    <Link key={item.name} href={item.href}>
                      <Card className="cursor-pointer hover:bg-muted/50 transition-colors">
                        <CardContent className="p-4 text-center">
                          <item.icon className="h-6 w-6 mx-auto mb-2 text-primary" />
                          <p className="font-medium">{item.name}</p>
                        </CardContent>
                      </Card>
                    </Link>
                  ) : (
                    <Card key={item.name} className="cursor-pointer hover:bg-muted/50 transition-colors">
                      <CardContent className="p-4 text-center">
                        <item.icon className="h-6 w-6 mx-auto mb-2 text-muted-foreground" />
                        <p className="font-medium">{item.name}</p>
                      </CardContent>
                    </Card>
                  )
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-6 mb-6">
              {messages.map((message, index) => (
                <MessageItem key={index} message={message} />
              ))}
              {currentAnswer && (
                <>
                  <MessageItem message={{ role: "assistant", content: currentAnswer }} />
                  {sources.length > 0 && <SourceDisplay sources={sources} />}
                </>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}

          <div className="sticky bottom-6">
            <Card>
              <CardContent className="p-4">
                <div className="flex gap-2">
                  <Input
                    placeholder="输入您的问题..."
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSend()}
                    disabled={isLoading}
                  />
                  <Button onClick={handleSend} disabled={isLoading || !input.trim()}>
                    {isLoading ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Send className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>
    </div>
  )
}
