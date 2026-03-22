"use client"

import { useState, useRef, useEffect } from "react"
import { Send, Loader2, Sparkles, BookOpen, Menu, User, LogOut, Sun, Moon, Compass, Settings, Database, X, ChevronDown, Copy, Check, RotateCcw, Zap, Shield, Brain, ArrowRight, Home as HomeIcon, Briefcase } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { useTheme } from "next-themes"
import { useAuthStore } from "@/stores/auth-store"
import { useChatStore } from "@/stores/chat-store"
import { chatApi, authApi } from "@/lib/api/client"
import { Message, Source } from "@/types"
import Link from "next/link"
import { useRouter, usePathname } from "next/navigation"
import { toast } from "sonner"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"

function Header() {
  const { theme, setTheme } = useTheme()
  const { isAuthenticated, user, logout } = useAuthStore()
  const router = useRouter()
  const pathname = usePathname()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [adminMenuOpen, setAdminMenuOpen] = useState(false)

  const isAdmin = user?.role === "ADMIN"

  const handleLogout = async () => {
    await authApi.logout()
    logout()
    toast.success("已退出登录")
  }

  const navLinks = [
    { href: "/", label: "首页", icon: Sparkles },
    { href: "/tools/bazi", label: "八字排盘", icon: Compass },
  ]

  const adminLinks = [
    { href: "/admin/knowledge", label: "知识库管理", icon: Database },
    { href: "/admin/users", label: "用户管理", icon: User },
    { href: "/admin/stats", label: "系统统计", icon: Settings },
  ]

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/80 backdrop-blur-md supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2 font-bold text-xl group">
          <div className="relative">
            <Sparkles className="h-6 w-6 text-primary transition-transform group-hover:scale-110" />
            <div className="absolute inset-0 blur-sm bg-primary/50 rounded-full animate-pulse" />
          </div>
          <span className="hidden sm:inline bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">
            风水知识问答
          </span>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-1">
          {navLinks.map((link) => (
            <Button
              key={link.href}
              variant={pathname === link.href ? "secondary" : "ghost"}
              size="sm"
              asChild
              className="relative overflow-hidden group"
            >
              <Link href={link.href} className="flex items-center gap-2">
                <link.icon className="h-4 w-4 transition-transform group-hover:scale-110" />
                {link.label}
              </Link>
            </Button>
          ))}

          {/* Admin Dropdown */}
          {isAuthenticated && isAdmin && (
            <div className="relative">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setAdminMenuOpen(!adminMenuOpen)}
                className="flex items-center gap-2"
              >
                <Settings className="h-4 w-4" />
                管理中心
                <ChevronDown className={`h-4 w-4 transition-transform duration-200 ${adminMenuOpen ? "rotate-180" : ""}`} />
              </Button>
              {adminMenuOpen && (
                <div className="absolute top-full left-0 mt-1 w-48 bg-popover/95 backdrop-blur border rounded-lg shadow-xl py-1 animate-in fade-in-0 zoom-in-95">
                  {adminLinks.map((link) => (
                    <Link
                      key={link.href}
                      href={link.href}
                      onClick={() => setAdminMenuOpen(false)}
                      className={`flex items-center gap-2 px-4 py-2 text-sm hover:bg-muted transition-colors ${
                        pathname === link.href ? "bg-muted" : ""
                      }`}
                    >
                      <link.icon className="h-4 w-4" />
                      {link.label}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          )}
        </nav>

        {/* Right Side */}
        <div className="flex items-center gap-2">
          {/* Theme Toggle */}
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            className="relative overflow-hidden"
          >
            <Sun className="h-5 w-5 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
            <Moon className="absolute h-5 w-5 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
          </Button>

          {/* User Menu */}
          {isAuthenticated ? (
            <div className="flex items-center gap-2">
              <Link href="/user">
                <Button variant="ghost" size="sm" className="hidden sm:flex items-center gap-2">
                  <User className="h-4 w-4" />
                  <span>{user?.username}</span>
                </Button>
              </Link>
              <Button variant="ghost" size="icon" onClick={handleLogout} title="退出登录">
                <LogOut className="h-5 w-5" />
              </Button>
            </div>
          ) : (
            <Button asChild size="sm" className="bg-gradient-to-r from-primary to-primary/80 hover:from-primary/90 hover:to-primary/70">
              <Link href="/auth/login">登录</Link>
            </Button>
          )}

          {/* Mobile Menu Toggle */}
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>
      </div>

      {/* Mobile Navigation */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t bg-background/95 backdrop-blur animate-in slide-in-from-top-2">
          <nav className="container py-4 space-y-2">
            {navLinks.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${
                  pathname === link.href ? "bg-muted" : "hover:bg-muted"
                }`}
              >
                <link.icon className="h-4 w-4" />
                {link.label}
              </Link>
            ))}

            {isAuthenticated && isAdmin && (
              <>
                <Separator className="my-2" />
                <p className="px-4 text-sm text-muted-foreground">管理中心</p>
                {adminLinks.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${
                      pathname === link.href ? "bg-muted" : "hover:bg-muted"
                    }`}
                  >
                    <link.icon className="h-4 w-4" />
                    {link.label}
                  </Link>
                ))}
              </>
            )}
          </nav>
        </div>
      )}
    </header>
  )
}

function MessageItem({ message, onCopy }: { message: Message; onCopy: (text: string) => void }) {
  const isUser = message.role === "user"
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className={`flex gap-3 animate-in slide-in-from-bottom-2 ${isUser ? "flex-row-reverse" : ""}`}>
      <Avatar className="h-8 w-8 ring-2 ring-background shadow-md">
        <AvatarFallback className={isUser ? "bg-gradient-to-br from-primary to-primary/70 text-primary-foreground" : "bg-muted"}>
          {isUser ? "我" : "AI"}
        </AvatarFallback>
      </Avatar>
      <div className={`flex-1 ${isUser ? "text-right" : ""}`}>
        <div className={`inline-block rounded-2xl px-4 py-3 max-w-[85%] shadow-sm ${
          isUser
            ? "bg-gradient-to-br from-primary to-primary/80 text-primary-foreground"
            : "bg-muted/80 backdrop-blur-sm"
        }`}>
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="prose prose-sm dark:prose-invert max-w-none">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
          )}
        </div>
        {!isUser && (
          <div className="mt-1 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6"
              onClick={handleCopy}
            >
              {copied ? <Check className="h-3 w-3 text-green-500" /> : <Copy className="h-3 w-3" />}
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}

function SourceDisplay({ sources }: { sources: Source[] }) {
  const [expanded, setExpanded] = useState(false)

  if (!sources || sources.length === 0) return null

  return (
    <div className="mt-4 p-4 bg-gradient-to-br from-muted/50 to-muted/30 rounded-xl border backdrop-blur-sm animate-in fade-in-0">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between text-sm font-medium mb-2"
      >
        <span className="flex items-center gap-2">
          <BookOpen className="h-4 w-4 text-primary" />
          参考来源 ({sources.length})
        </span>
        <ChevronDown className={`h-4 w-4 transition-transform ${expanded ? "rotate-180" : ""}`} />
      </button>
      {expanded && (
        <div className="space-y-2 animate-in slide-in-from-top-2">
          {sources.map((source, index) => (
            <div key={index} className="text-sm flex justify-between items-center p-2 bg-background/50 rounded-lg">
              <span className="text-muted-foreground truncate flex-1">{source.title || source.file}</span>
              <Badge variant="outline" className="ml-2 bg-primary/10 text-primary border-primary/20">
                {(source.similarity * 100).toFixed(0)}%
              </Badge>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function FeatureCard({ icon: Icon, title, description, href, gradient }: {
  icon: React.ElementType
  title: string
  description: string
  href?: string
  gradient: string
}) {
  const content = (
    <Card className="group cursor-pointer hover:shadow-xl transition-all duration-300 hover:-translate-y-1 overflow-hidden border-0 bg-gradient-to-br from-background to-muted/20">
      <div className={`absolute inset-0 opacity-0 group-hover:opacity-10 transition-opacity duration-300 bg-gradient-to-br ${gradient}`} />
      <CardContent className="p-6 text-center relative">
        <div className={`mx-auto mb-4 w-14 h-14 rounded-2xl flex items-center justify-center bg-gradient-to-br ${gradient} shadow-lg group-hover:scale-110 transition-transform duration-300`}>
          <Icon className="h-7 w-7 text-white" />
        </div>
        <h3 className="font-semibold mb-2 group-hover:text-primary transition-colors">{title}</h3>
        <p className="text-sm text-muted-foreground">{description}</p>
        <ArrowRight className="h-4 w-4 mx-auto mt-3 opacity-0 group-hover:opacity-100 transition-opacity text-primary" />
      </CardContent>
    </Card>
  )

  if (href) {
    return <Link href={href}>{content}</Link>
  }
  return content
}

function TypingIndicator() {
  return (
    <div className="flex gap-3 animate-in slide-in-from-bottom-2">
      <Avatar className="h-8 w-8 ring-2 ring-background shadow-md">
        <AvatarFallback className="bg-muted">
          AI
        </AvatarFallback>
      </Avatar>
      <div className="bg-muted/80 backdrop-blur-sm rounded-2xl px-4 py-3 shadow-sm">
        <div className="flex gap-1">
          <span className="w-2 h-2 bg-primary/60 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
          <span className="w-2 h-2 bg-primary/60 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
          <span className="w-2 h-2 bg-primary/60 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
        </div>
      </div>
    </div>
  )
}

export default function Home() {
  const { isAuthenticated, checkAuth } = useAuthStore()
  const { messages, currentAnswer, sources, isLoading, addMessage, setCurrentAnswer, setSources, setLoading, clearMessages } = useChatStore()
  const [input, setInput] = useState("")
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const currentAnswerRef = useRef<string>("")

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
            const newAnswer = currentAnswerRef.current + chunk.content
            currentAnswerRef.current = newAnswer
            setCurrentAnswer(newAnswer)
          } else if (chunk.type === "sources" && chunk.sources) {
            setSources(chunk.sources)
          } else if (chunk.type === "done") {
            addMessage({ role: "assistant", content: currentAnswerRef.current })
            setCurrentAnswer("")
            setLoading(false)
          }
        },
        (error) => {
          toast.error(error.message)
          addMessage({ role: "assistant", content: `错误: ${error.message}` })
          setLoading(false)
        }
      )
    } catch (error) {
      toast.error("发生错误，请重试")
      addMessage({ role: "assistant", content: "发生错误，请重试" })
      setLoading(false)
    }
  }

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text)
    toast.success("已复制到剪贴板")
  }

  const features = [
    {
      icon: Home,
      title: "住宅风水",
      description: "户型、朝向、布局的专业分析",
      gradient: "from-blue-500 to-cyan-500"
    },
    {
      icon: Briefcase,
      title: "办公风水",
      description: "提升事业运势的办公布局",
      gradient: "from-purple-500 to-pink-500"
    },
    {
      icon: Compass,
      title: "八字排盘",
      description: "个人命理深度解析",
      href: "/tools/bazi",
      gradient: "from-amber-500 to-orange-500"
    },
  ]

  const highlights = [
    { icon: Brain, title: "AI 智能分析", desc: "基于深度学习的风水知识引擎" },
    { icon: Shield, title: "专业可靠", desc: "源自经典风水著作与专家经验" },
    { icon: Zap, title: "即时响应", desc: "秒级生成专业解答与建议" },
  ]

  return (
    <div className="min-h-screen flex flex-col">
      <Header />

      <main className="flex-1">
        <div className="max-w-4xl mx-auto">
          {messages.length === 0 && !currentAnswer ? (
            <div className="py-12 px-4">
              {/* Hero Section */}
              <div className="text-center mb-12 relative">
                <div className="absolute inset-0 -z-10">
                  <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-primary/20 rounded-full blur-3xl animate-pulse" />
                  <div className="absolute top-1/3 left-1/4 w-64 h-64 bg-purple-500/10 rounded-full blur-3xl" />
                  <div className="absolute top-2/3 right-1/4 w-64 h-64 bg-amber-500/10 rounded-full blur-3xl" />
                </div>

                <div className="relative">
                  <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary/10 text-primary text-sm font-medium mb-6 animate-in fade-in-0 slide-in-from-bottom-4">
                    <Sparkles className="h-4 w-4" />
                    AI 驱动的风水知识平台
                  </div>

                  <h1 className="text-4xl md:text-5xl font-bold mb-4 animate-in fade-in-0 slide-in-from-bottom-6" style={{ animationDelay: "100ms" }}>
                    <span className="bg-gradient-to-r from-foreground via-primary to-foreground bg-clip-text text-transparent">
                      风水知识问答
                    </span>
                  </h1>

                  <p className="text-lg text-muted-foreground mb-8 max-w-2xl mx-auto animate-in fade-in-0 slide-in-from-bottom-6" style={{ animationDelay: "200ms" }}>
                    融合传统风水智慧与现代 AI 技术，为您提供专业、精准的风水解答与建议
                  </p>
                </div>
              </div>

              {/* Feature Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-12">
                {features.map((feature, index) => (
                  <div key={feature.title} className="animate-in fade-in-0 slide-in-from-bottom-6" style={{ animationDelay: `${300 + index * 100}ms` }}>
                    <FeatureCard {...feature} />
                  </div>
                ))}
              </div>

              {/* Highlights */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
                {highlights.map((item, index) => (
                  <div key={item.title} className="flex items-start gap-3 p-4 rounded-xl bg-muted/30 animate-in fade-in-0 slide-in-from-bottom-4" style={{ animationDelay: `${600 + index * 100}ms` }}>
                    <div className="p-2 rounded-lg bg-primary/10">
                      <item.icon className="h-5 w-5 text-primary" />
                    </div>
                    <div>
                      <h4 className="font-medium">{item.title}</h4>
                      <p className="text-sm text-muted-foreground">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>

              {/* Quick Start */}
              <div className="text-center animate-in fade-in-0 slide-in-from-bottom-4" style={{ animationDelay: "900ms" }}>
                <p className="text-sm text-muted-foreground mb-4">快速开始提问</p>
                <div className="flex flex-wrap justify-center gap-2">
                  {[
                    "住宅大门朝向哪个方向最好？",
                    "办公桌应该怎么摆放？",
                    "卧室有哪些风水禁忌？"
                  ].map((q) => (
                    <button
                      key={q}
                      onClick={() => {
                        setInput(q)
                        inputRef.current?.focus()
                      }}
                      className="px-4 py-2 text-sm bg-muted/50 hover:bg-muted rounded-full transition-colors hover:scale-105"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="py-6 px-4">
              <div className="space-y-6 mb-6">
                {messages.map((message, index) => (
                  <div key={index} className="group">
                    <MessageItem message={message} onCopy={handleCopy} />
                  </div>
                ))}
                {isLoading && !currentAnswer && <TypingIndicator />}
                {currentAnswer && (
                  <>
                    <MessageItem message={{ role: "assistant", content: currentAnswer }} onCopy={handleCopy} />
                    {sources.length > 0 && <SourceDisplay sources={sources} />}
                  </>
                )}
                <div ref={messagesEndRef} />
              </div>
            </div>
          )}

          {/* Input Area */}
          <div className="sticky bottom-0 p-4 bg-gradient-to-t from-background via-background/95 to-transparent">
            <Card className="border-0 shadow-2xl bg-background/80 backdrop-blur-xl">
              <CardContent className="p-4">
                <div className="flex gap-3">
                  <div className="flex-1 relative">
                    <Input
                      ref={inputRef}
                      placeholder="输入您的风水问题..."
                      value={input}
                      onChange={(e) => setInput(e.target.value)}
                      onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
                      disabled={isLoading}
                      className="pr-12 h-12 text-base bg-muted/30 border-0 focus-visible:ring-2 focus-visible:ring-primary/50"
                    />
                    {messages.length > 0 && (
                      <Button
                        variant="ghost"
                        size="icon"
                        className="absolute right-2 top-1/2 -translate-y-1/2 h-8 w-8 opacity-50 hover:opacity-100"
                        onClick={clearMessages}
                        title="清空对话"
                      >
                        <RotateCcw className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                  <Button
                    onClick={handleSend}
                    disabled={isLoading || !input.trim()}
                    size="icon"
                    className="h-12 w-12 rounded-xl bg-gradient-to-r from-primary to-primary/80 hover:from-primary/90 hover:to-primary/70 shadow-lg shadow-primary/25"
                  >
                    {isLoading ? (
                      <Loader2 className="h-5 w-5 animate-spin" />
                    ) : (
                      <Send className="h-5 w-5" />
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
