"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { useAuthStore } from "@/stores/auth-store"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import {
  Database,
  FileText,
  Home,
  LogOut,
  Menu,
  X,
  Users,
  BarChart3
} from "lucide-react"
import { useState } from "react"
import { authApi } from "@/lib/api/client"

const navItems = [
  { href: "/admin/users", label: "用户管理", icon: Users },
  { href: "/admin/stats", label: "数据统计", icon: BarChart3 },
  { href: "/admin/knowledge", label: "知识库管理", icon: Database },
  { href: "/admin/documents", label: "文档管理", icon: FileText },
]

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const router = useRouter()
  const { isAuthenticated, user, logout, checkAuth } = useAuthStore()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  useEffect(() => {
    // 未登录或非管理员，重定向到首页
    if (!isAuthenticated || user?.role !== "ADMIN") {
      router.push("/auth/login")
    }
  }, [isAuthenticated, user, router])

  const handleLogout = async () => {
    await authApi.logout()
    logout()
    router.push("/")
  }

  // 加载中或无权限时不显示内容
  if (!isAuthenticated || user?.role !== "ADMIN") {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-muted-foreground">加载中...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex">
      {/* 侧边栏 - 桌面端 */}
      <aside className="hidden md:flex w-64 flex-col border-r bg-muted/30">
        <div className="p-6">
          <Link href="/" className="flex items-center gap-2 font-bold text-xl">
            <Database className="h-6 w-6 text-primary" />
            <span>管理后台</span>
          </Link>
        </div>
        <Separator />
        <nav className="flex-1 p-4 space-y-2">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-muted transition-colors"
            >
              <item.icon className="h-5 w-5" />
              <span>{item.label}</span>
            </Link>
          ))}
        </nav>
        <Separator />
        <div className="p-4 space-y-2">
          <Link href="/">
            <Button variant="ghost" className="w-full justify-start gap-3">
              <Home className="h-5 w-5" />
              返回首页
            </Button>
          </Link>
          <Button
            variant="ghost"
            className="w-full justify-start gap-3 text-destructive hover:text-destructive"
            onClick={handleLogout}
          >
            <LogOut className="h-5 w-5" />
            退出登录
          </Button>
        </div>
      </aside>

      {/* 移动端侧边栏 */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div
            className="absolute inset-0 bg-black/50"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="absolute left-0 top-0 h-full w-64 bg-background border-r">
            <div className="p-6 flex items-center justify-between">
              <Link href="/" className="flex items-center gap-2 font-bold text-xl">
                <Database className="h-6 w-6 text-primary" />
                <span>管理后台</span>
              </Link>
              <Button variant="ghost" size="icon" onClick={() => setSidebarOpen(false)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <Separator />
            <nav className="flex-1 p-4 space-y-2">
              {navItems.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className="flex items-center gap-3 px-4 py-2 rounded-lg hover:bg-muted transition-colors"
                  onClick={() => setSidebarOpen(false)}
                >
                  <item.icon className="h-5 w-5" />
                  <span>{item.label}</span>
                </Link>
              ))}
            </nav>
            <Separator />
            <div className="p-4 space-y-2">
              <Link href="/" onClick={() => setSidebarOpen(false)}>
                <Button variant="ghost" className="w-full justify-start gap-3">
                  <Home className="h-5 w-5" />
                  返回首页
                </Button>
              </Link>
              <Button
                variant="ghost"
                className="w-full justify-start gap-3 text-destructive hover:text-destructive"
                onClick={handleLogout}
              >
                <LogOut className="h-5 w-5" />
                退出登录
              </Button>
            </div>
          </aside>
        </div>
      )}

      {/* 主内容区 */}
      <div className="flex-1 flex flex-col">
        {/* 移动端顶栏 */}
        <header className="md:hidden sticky top-0 z-40 border-b bg-background/95 backdrop-blur">
          <div className="flex items-center justify-between p-4">
            <Button variant="ghost" size="icon" onClick={() => setSidebarOpen(true)}>
              <Menu className="h-5 w-5" />
            </Button>
            <span className="font-bold">管理后台</span>
            <div className="w-10" />
          </div>
        </header>

        {/* 内容 */}
        <main className="flex-1 p-6">
          {children}
        </main>
      </div>
    </div>
  )
}
