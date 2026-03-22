"use client"

import { useState, useEffect } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  Sparkles, Sun, Moon, LogOut, Loader2, ChevronLeft,
  Settings, History, Star, MessageCircle, Trash2, Shield
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useTheme } from "next-themes"
import { useAuthStore } from "@/stores/auth-store"
import { userApi, authApi } from "@/lib/api/client"
import { UserProfile, ChartHistory, UserFavorite, UserSettings } from "@/types"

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
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => router.push('/')}>
            <ChevronLeft className="h-5 w-5" />
          </Button>
          <Link href="/" className="flex items-center gap-2 font-bold text-xl">
            <Sparkles className="h-6 w-6 text-primary" />
            <span>个人中心</span>
          </Link>
        </div>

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

function ProfileCard({ profile }: { profile: UserProfile }) {
  const { user } = useAuthStore()

  return (
    <Card className="bg-gradient-to-r from-primary/5 to-primary/10">
      <CardContent className="py-6 px-6">
        <div className="flex flex-wrap items-center gap-6">
          <Avatar className="h-16 w-16">
            <AvatarFallback className="text-2xl">
              {user?.username?.[0]?.toUpperCase() || "U"}
            </AvatarFallback>
          </Avatar>
          <div className="flex-1">
            <h2 className="text-xl font-bold">{user?.username}</h2>
            <div className="flex items-center gap-2 text-muted-foreground mt-1">
              <Badge variant="outline">
                {user?.role === 'ADMIN' ? '管理员' : '用户'}
              </Badge>
              <Badge variant={profile.is_active ? "default" : "secondary"}>
                {profile.is_active ? '活跃' : '已禁用'}
              </Badge>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-4 mt-6">
          <div className="text-center">
            <div className="text-2xl font-bold text-primary">{profile.stats.charts}</div>
            <div className="text-sm text-muted-foreground">排盘次数</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-primary">{profile.stats.favorites}</div>
            <div className="text-sm text-muted-foreground">收藏数量</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-primary">{profile.stats.questions}</div>
            <div className="text-sm text-muted-foreground">提问次数</div>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function ChartHistoryTab({
  charts,
  onDelete
}: {
  charts: ChartHistory[]
  onDelete: (id: string) => void
}) {
  if (charts.length === 0) {
    return (
      <Card>
        <CardContent className="py-12 text-center text-muted-foreground">
          <History className="h-12 w-12 mx-auto mb-4 opacity-50" />
          <p>暂无排盘记录</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-3">
      {charts.map((chart) => (
        <Card key={chart.id} className="hover:shadow-md transition-shadow">
          <CardContent className="py-4 px-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Badge>
                    {chart.chart_type === 'bazi' ? '八字' :
                     chart.chart_type === 'liuyao' ? '六爻' : '梅花'}
                  </Badge>
                  <span className="font-medium">{chart.name || '未命名'}</span>
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                  {new Date(chart.created_at).toLocaleString()}
                </p>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => onDelete(chart.id)}
                className="text-destructive hover:text-destructive"
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function FavoritesTab({
  favorites,
  onRemove
}: {
  favorites: UserFavorite[]
  onRemove: (id: string) => void
}) {
  if (favorites.length === 0) {
    return (
      <Card>
        <CardContent className="py-12 text-center text-muted-foreground">
          <Star className="h-12 w-12 mx-auto mb-4 opacity-50" />
          <p>暂无收藏</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-3">
      {favorites.map((fav) => (
        <Card key={fav.id} className="hover:shadow-md transition-shadow">
          <CardContent className="py-4 px-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Badge variant="secondary">
                    {fav.target_type === 'knowledge' ? '知识' :
                     fav.target_type === 'case' ? '案例' : '命盘'}
                  </Badge>
                  <span className="font-medium">{fav.title || '未命名'}</span>
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                  收藏于 {new Date(fav.created_at).toLocaleString()}
                </p>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => onRemove(fav.id)}
                className="text-destructive hover:text-destructive"
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function SettingsTab({
  settings,
  onUpdate
}: {
  settings: UserSettings
  onUpdate: (s: UserSettings) => void
}) {
  const [formData, setFormData] = useState({
    theme: settings.theme,
    notifications_enabled: settings.notifications_enabled,
    language: settings.language,
  })
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setMessage('')

    try {
      const result = await userApi.updateSettings(formData)
      onUpdate(result)
      setMessage('保存成功')
    } catch (err) {
      setMessage(err instanceof Error ? err.message : '保存失败')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">账户设置</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <Label>主题</Label>
            <div className="flex gap-2">
              {['light', 'dark', 'system'].map((t) => (
                <Button
                  key={t}
                  type="button"
                  variant={formData.theme === t ? 'default' : 'outline'}
                  onClick={() => setFormData({ ...formData, theme: t })}
                >
                  {t === 'light' ? '浅色' : t === 'dark' ? '深色' : '跟随系统'}
                </Button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>语言</Label>
            <div className="flex gap-2">
              <Button
                type="button"
                variant={formData.language === 'zh-CN' ? 'default' : 'outline'}
                onClick={() => setFormData({ ...formData, language: 'zh-CN' })}
              >
                简体中文
              </Button>
              <Button
                type="button"
                variant={formData.language === 'en-US' ? 'default' : 'outline'}
                onClick={() => setFormData({ ...formData, language: 'en-US' })}
              >
                English
              </Button>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <Label>通知</Label>
              <p className="text-sm text-muted-foreground">接收系统通知</p>
            </div>
            <Button
              type="button"
              variant={formData.notifications_enabled ? 'default' : 'outline'}
              onClick={() => setFormData({ ...formData, notifications_enabled: !formData.notifications_enabled })}
            >
              {formData.notifications_enabled ? '已开启' : '已关闭'}
            </Button>
          </div>

          {message && (
            <p className={`text-sm ${message === '保存成功' ? 'text-green-600' : 'text-destructive'}`}>
              {message}
            </p>
          )}

          <Button type="submit" className="w-full" disabled={saving}>
            {saving ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                保存中...
              </>
            ) : (
              <>
                <Shield className="h-4 w-4 mr-2" />
                保存设置
              </>
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}

export default function UserPage() {
  const { isAuthenticated, user, checkAuth } = useAuthStore()
  const router = useRouter()

  const [profile, setProfile] = useState<UserProfile | null>(null)
  const [charts, setCharts] = useState<ChartHistory[]>([])
  const [favorites, setFavorites] = useState<UserFavorite[]>([])
  const [settings, setSettings] = useState<UserSettings | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/auth/login')
      return
    }

    const fetchData = async () => {
      setLoading(true)
      try {
        const [profileData, chartsData, favoritesData, settingsData] = await Promise.all([
          userApi.getProfile(),
          userApi.getCharts(),
          userApi.getFavorites(),
          userApi.getSettings(),
        ])
        setProfile(profileData)
        setCharts(chartsData.items || [])
        setFavorites(favoritesData.items || [])
        setSettings(settingsData)
      } catch (err) {
        console.error('获取用户数据失败:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [isAuthenticated, router])

  const handleDeleteChart = async (chartId: string) => {
    try {
      await userApi.deleteChart(chartId)
      setCharts(charts.filter(c => c.id !== chartId))
    } catch (err) {
      console.error('删除失败:', err)
    }
  }

  const handleRemoveFavorite = async (favoriteId: string) => {
    try {
      await userApi.removeFavorite(favoriteId)
      setFavorites(favorites.filter(f => f.id !== favoriteId))
    } catch (err) {
      console.error('取消收藏失败:', err)
    }
  }

  if (loading || !isAuthenticated) {
    return (
      <div className="min-h-screen flex flex-col">
        <Header />
        <main className="flex-1 flex items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </main>
      </div>
    )
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header />

      <main className="flex-1 container py-6">
        <div className="max-w-4xl mx-auto space-y-6">
          {profile && <ProfileCard profile={profile} />}

          <Tabs defaultValue="charts">
            <TabsList className="grid w-full grid-cols-3">
              <TabsTrigger value="charts">
                <History className="h-4 w-4 mr-2" />
                排盘历史
              </TabsTrigger>
              <TabsTrigger value="favorites">
                <Star className="h-4 w-4 mr-2" />
                我的收藏
              </TabsTrigger>
              <TabsTrigger value="settings">
                <Settings className="h-4 w-4 mr-2" />
                账户设置
              </TabsTrigger>
            </TabsList>

            <TabsContent value="charts" className="mt-4">
              <ChartHistoryTab charts={charts} onDelete={handleDeleteChart} />
            </TabsContent>

            <TabsContent value="favorites" className="mt-4">
              <FavoritesTab favorites={favorites} onRemove={handleRemoveFavorite} />
            </TabsContent>

            <TabsContent value="settings" className="mt-4">
              {settings && <SettingsTab settings={settings} onUpdate={setSettings} />}
            </TabsContent>
          </Tabs>
        </div>
      </main>
    </div>
  )
}
