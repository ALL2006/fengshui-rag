"use client"

import { useState, useEffect, useRef } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  Sparkles, Sun, Moon, LogOut, Loader2, ChevronLeft,
  Settings, History, Star, MessageCircle, Trash2, Shield,
  Camera, Check, Bell, Globe, Palette
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { Switch } from "@/components/ui/switch"
import { useTheme } from "next-themes"
import { useAuthStore } from "@/stores/auth-store"
import { userApi, authApi } from "@/lib/api/client"
import { UserProfile, ChartHistory, UserFavorite, UserSettings } from "@/types"
import { toast } from "sonner"

function Header() {
  const { theme, setTheme } = useTheme()
  const { isAuthenticated, user, logout } = useAuthStore()
  const router = useRouter()

  const handleLogout = async () => {
    await authApi.logout()
    logout()
    toast.success("已退出登录")
  }

  return (
    <header className="sticky top-0 z-50 w-full border-b bg-background/80 backdrop-blur-md supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => router.push('/')} className="hover:bg-muted">
            <ChevronLeft className="h-5 w-5" />
          </Button>
          <Link href="/" className="flex items-center gap-2 font-bold text-xl group">
            <div className="relative">
              <Sparkles className="h-6 w-6 text-primary transition-transform group-hover:scale-110" />
            </div>
            <span>个人中心</span>
          </Link>
        </div>

        <div className="flex items-center gap-2">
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

function ProfileSkeleton() {
  return (
    <Card className="bg-gradient-to-r from-primary/5 to-primary/10">
      <CardContent className="py-6 px-6">
        <div className="flex flex-wrap items-center gap-6">
          <Skeleton className="h-16 w-16 rounded-full" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-6 w-32" />
            <Skeleton className="h-4 w-24" />
          </div>
        </div>
        <div className="grid grid-cols-3 gap-4 mt-6">
          <Skeleton className="h-16" />
          <Skeleton className="h-16" />
          <Skeleton className="h-16" />
        </div>
      </CardContent>
    </Card>
  )
}

function ProfileCard({ profile, onAvatarChange }: { profile: UserProfile; onAvatarChange?: (file: File) => void }) {
  const { user } = useAuthStore()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [avatarPreview, setAvatarPreview] = useState<string | null>(null)

  const handleAvatarClick = () => {
    fileInputRef.current?.click()
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      const reader = new FileReader()
      reader.onload = (event) => {
        setAvatarPreview(event.target?.result as string)
      }
      reader.readAsDataURL(file)
      onAvatarChange?.(file)
    }
  }

  return (
    <Card className="bg-gradient-to-br from-primary/5 via-primary/10 to-primary/5 border-primary/20 overflow-hidden relative">
      <div className="absolute top-0 right-0 w-32 h-32 bg-primary/10 rounded-full -translate-y-1/2 translate-x-1/2" />
      <CardContent className="py-6 px-6 relative">
        <div className="flex flex-wrap items-center gap-6">
          <div className="relative group">
            <Avatar className="h-16 w-16 ring-4 ring-background shadow-lg">
              <AvatarImage src={avatarPreview || undefined} />
              <AvatarFallback className="text-2xl bg-gradient-to-br from-primary to-primary/70 text-primary-foreground">
                {user?.username?.[0]?.toUpperCase() || "U"}
              </AvatarFallback>
            </Avatar>
            <button
              onClick={handleAvatarClick}
              className="absolute inset-0 flex items-center justify-center bg-black/50 rounded-full opacity-0 group-hover:opacity-100 transition-opacity"
            >
              <Camera className="h-5 w-5 text-white" />
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleFileChange}
            />
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold">{user?.username}</h2>
            <div className="flex items-center gap-2 text-muted-foreground mt-1">
              <Badge variant="outline" className="border-primary/30">
                {user?.role === 'ADMIN' ? '管理员' : '用户'}
              </Badge>
              <Badge variant={profile.is_active ? "default" : "secondary"} className={profile.is_active ? "bg-green-500" : ""}>
                {profile.is_active ? '活跃' : '已禁用'}
              </Badge>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-4 mt-6">
          <div className="text-center p-3 rounded-xl bg-background/50 backdrop-blur-sm">
            <div className="text-2xl font-bold bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">{profile.stats.charts}</div>
            <div className="text-sm text-muted-foreground">排盘次数</div>
          </div>
          <div className="text-center p-3 rounded-xl bg-background/50 backdrop-blur-sm">
            <div className="text-2xl font-bold bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">{profile.stats.favorites}</div>
            <div className="text-sm text-muted-foreground">收藏数量</div>
          </div>
          <div className="text-center p-3 rounded-xl bg-background/50 backdrop-blur-sm">
            <div className="text-2xl font-bold bg-gradient-to-r from-primary to-primary/60 bg-clip-text text-transparent">{profile.stats.questions}</div>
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
      <Card className="border-dashed">
        <CardContent className="py-12 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-muted flex items-center justify-center">
            <History className="h-8 w-8 text-muted-foreground" />
          </div>
          <p className="text-muted-foreground mb-4">暂无排盘记录</p>
          <Button asChild>
            <Link href="/tools/bazi">开始排盘</Link>
          </Button>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-3">
      {charts.map((chart) => (
        <Card key={chart.id} className="group hover:shadow-md transition-all hover:-translate-y-0.5">
          <CardContent className="py-4 px-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                  chart.chart_type === 'bazi' ? 'bg-purple-500/10 text-purple-500' :
                  chart.chart_type === 'liuyao' ? 'bg-blue-500/10 text-blue-500' :
                  'bg-amber-500/10 text-amber-500'
                }`}>
                  <Sparkles className="h-5 w-5" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="text-xs">
                      {chart.chart_type === 'bazi' ? '八字' :
                       chart.chart_type === 'liuyao' ? '六爻' : '梅花'}
                    </Badge>
                    <span className="font-medium">{chart.name || '未命名'}</span>
                  </div>
                  <p className="text-sm text-muted-foreground mt-1">
                    {new Date(chart.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => onDelete(chart.id)}
                className="opacity-0 group-hover:opacity-100 transition-opacity text-destructive hover:text-destructive hover:bg-destructive/10"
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
      <Card className="border-dashed">
        <CardContent className="py-12 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-muted flex items-center justify-center">
            <Star className="h-8 w-8 text-muted-foreground" />
          </div>
          <p className="text-muted-foreground">暂无收藏</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-3">
      {favorites.map((fav) => (
        <Card key={fav.id} className="group hover:shadow-md transition-all hover:-translate-y-0.5">
          <CardContent className="py-4 px-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                  fav.target_type === 'knowledge' ? 'bg-green-500/10 text-green-500' :
                  fav.target_type === 'case' ? 'bg-blue-500/10 text-blue-500' :
                  'bg-amber-500/10 text-amber-500'
                }`}>
                  <Star className="h-5 w-5 fill-current" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="outline" className="text-xs">
                      {fav.target_type === 'knowledge' ? '知识' :
                       fav.target_type === 'case' ? '案例' : '命盘'}
                    </Badge>
                    <span className="font-medium">{fav.title || '未命名'}</span>
                  </div>
                  <p className="text-sm text-muted-foreground mt-1">
                    收藏于 {new Date(fav.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => onRemove(fav.id)}
                className="opacity-0 group-hover:opacity-100 transition-opacity text-destructive hover:text-destructive hover:bg-destructive/10"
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
  const { setTheme: setAppTheme } = useTheme()
  const [formData, setFormData] = useState({
    theme: settings.theme,
    notifications_enabled: settings.notifications_enabled,
    language: settings.language,
  })
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)

    try {
      const result = await userApi.updateSettings(formData)
      onUpdate(result)
      setAppTheme(formData.theme)
      toast.success("设置已保存")
    } catch (err) {
      toast.error(err instanceof Error ? err.message : '保存失败')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Palette className="h-4 w-4" />
            外观设置
          </CardTitle>
          <CardDescription>自定义应用的外观和主题</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div>
              <Label className="text-sm">主题模式</Label>
              <div className="flex gap-2 mt-2">
                {[
                  { value: 'light', label: '浅色', icon: Sun },
                  { value: 'dark', label: '深色', icon: Moon },
                  { value: 'system', label: '跟随系统', icon: Settings },
                ].map((t) => (
                  <Button
                    key={t.value}
                    type="button"
                    variant={formData.theme === t.value ? 'default' : 'outline'}
                    onClick={() => setFormData({ ...formData, theme: t.value })}
                    className="flex-1"
                  >
                    <t.icon className="h-4 w-4 mr-2" />
                    {t.label}
                  </Button>
                ))}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Globe className="h-4 w-4" />
            语言设置
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2">
            <Button
              type="button"
              variant={formData.language === 'zh-CN' ? 'default' : 'outline'}
              onClick={() => setFormData({ ...formData, language: 'zh-CN' })}
              className="flex-1"
            >
              简体中文
            </Button>
            <Button
              type="button"
              variant={formData.language === 'en-US' ? 'default' : 'outline'}
              onClick={() => setFormData({ ...formData, language: 'en-US' })}
              className="flex-1"
            >
              English
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Bell className="h-4 w-4" />
            通知设置
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between">
            <div>
              <Label>系统通知</Label>
              <p className="text-sm text-muted-foreground">接收系统更新和提醒</p>
            </div>
            <Switch
              checked={formData.notifications_enabled}
              onCheckedChange={(checked) => setFormData({ ...formData, notifications_enabled: checked })}
            />
          </div>
        </CardContent>
      </Card>

      <Button type="submit" className="w-full bg-gradient-to-r from-primary to-primary/80" disabled={saving}>
        {saving ? (
          <>
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            保存中...
          </>
        ) : (
          <>
            <Check className="h-4 w-4 mr-2" />
            保存设置
          </>
        )}
      </Button>
    </form>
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
        toast.error('获取用户数据失败')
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
      toast.success('已删除排盘记录')
    } catch (err) {
      console.error('删除失败:', err)
      toast.error('删除失败')
    }
  }

  const handleRemoveFavorite = async (favoriteId: string) => {
    try {
      await userApi.removeFavorite(favoriteId)
      setFavorites(favorites.filter(f => f.id !== favoriteId))
      toast.success('已取消收藏')
    } catch (err) {
      console.error('取消收藏失败:', err)
      toast.error('取消收藏失败')
    }
  }

  const handleAvatarChange = async (file: File) => {
    toast.info('头像上传功能开发中...')
  }

  if (!isAuthenticated) {
    return null
  }

  return (
    <div className="min-h-screen flex flex-col bg-muted/20">
      <Header />

      <main className="flex-1 container py-6">
        <div className="max-w-4xl mx-auto space-y-6">
          {loading ? (
            <ProfileSkeleton />
          ) : profile ? (
            <ProfileCard profile={profile} onAvatarChange={handleAvatarChange} />
          ) : null}

          <Tabs defaultValue="charts" className="w-full">
            <TabsList className="grid w-full grid-cols-3 h-12">
              <TabsTrigger value="charts" className="gap-2">
                <History className="h-4 w-4" />
                <span className="hidden sm:inline">排盘历史</span>
              </TabsTrigger>
              <TabsTrigger value="favorites" className="gap-2">
                <Star className="h-4 w-4" />
                <span className="hidden sm:inline">我的收藏</span>
              </TabsTrigger>
              <TabsTrigger value="settings" className="gap-2">
                <Settings className="h-4 w-4" />
                <span className="hidden sm:inline">账户设置</span>
              </TabsTrigger>
            </TabsList>

            <TabsContent value="charts" className="mt-6">
              {loading ? (
                <div className="space-y-3">
                  {[1, 2, 3].map(i => (
                    <Card key={i}>
                      <CardContent className="py-4">
                        <div className="flex items-center gap-4">
                          <Skeleton className="h-10 w-10 rounded-lg" />
                          <div className="flex-1 space-y-2">
                            <Skeleton className="h-4 w-32" />
                            <Skeleton className="h-3 w-48" />
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              ) : (
                <ChartHistoryTab charts={charts} onDelete={handleDeleteChart} />
              )}
            </TabsContent>

            <TabsContent value="favorites" className="mt-6">
              {loading ? (
                <div className="space-y-3">
                  {[1, 2].map(i => (
                    <Card key={i}>
                      <CardContent className="py-4">
                        <div className="flex items-center gap-4">
                          <Skeleton className="h-10 w-10 rounded-lg" />
                          <div className="flex-1 space-y-2">
                            <Skeleton className="h-4 w-32" />
                            <Skeleton className="h-3 w-48" />
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              ) : (
                <FavoritesTab favorites={favorites} onRemove={handleRemoveFavorite} />
              )}
            </TabsContent>

            <TabsContent value="settings" className="mt-6">
              {loading ? (
                <div className="space-y-4">
                  <Card><CardContent className="py-8"><Skeleton className="h-32 w-full" /></CardContent></Card>
                  <Card><CardContent className="py-8"><Skeleton className="h-24 w-full" /></CardContent></Card>
                </div>
              ) : settings ? (
                <SettingsTab settings={settings} onUpdate={setSettings} />
              ) : null}
            </TabsContent>
          </Tabs>
        </div>
      </main>
    </div>
  )
}
