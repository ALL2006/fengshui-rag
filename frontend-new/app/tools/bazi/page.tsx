"use client"

import { useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  Sparkles, Sun, Moon, LogOut, User, Loader2, ChevronLeft,
  Calendar, Clock, Users
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { useTheme } from "next-themes"
import { useAuthStore } from "@/stores/auth-store"
import { baziApi, authApi } from "@/lib/api/client"
import { BaziChartResponse } from "@/types"

// 五行颜色映射
const WUXING_COLORS: Record<string, string> = {
  '金': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
  '木': 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
  '水': 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
  '火': 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
  '土': 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200',
}

// 天干颜色
const STEM_COLORS: Record<string, string> = {
  '甲': 'text-green-600', '乙': 'text-green-500',
  '丙': 'text-red-600', '丁': 'text-red-500',
  '戊': 'text-amber-600', '己': 'text-amber-500',
  '庚': 'text-yellow-600', '辛': 'text-yellow-500',
  '壬': 'text-blue-600', '癸': 'text-blue-500',
}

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
            <span>八字排盘</span>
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

function InputForm({
  onSubmit,
  loading
}: {
  onSubmit: (data: {
    name?: string
    gender: 'male' | 'female'
    birth_type: 'solar' | 'lunar'
    birth_year: number
    birth_month: number
    birth_day: number
    birth_hour: number
    birth_minute: number
  }) => void
  loading: boolean
}) {
  const [name, setName] = useState('')
  const [gender, setGender] = useState<'male' | 'female'>('male')
  const [birthType, setBirthType] = useState<'solar' | 'lunar'>('solar')
  const [year, setYear] = useState(1990)
  const [month, setMonth] = useState(1)
  const [day, setDay] = useState(1)
  const [hour, setHour] = useState(12)
  const [minute, setMinute] = useState(0)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      name: name || undefined,
      gender,
      birth_type: birthType,
      birth_year: year,
      birth_month: month,
      birth_day: day,
      birth_hour: hour,
      birth_minute: minute,
    })
  }

  // 生成时辰选项
  const hourOptions = Array.from({ length: 24 }, (_, i) => i)
  const minuteOptions = [0, 15, 30, 45]

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Users className="h-5 w-5" />
          出生信息
        </CardTitle>
        <CardDescription>请输入准确的出生时间以获得准确的排盘结果</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* 基本信息 */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="name">姓名（可选）</Label>
              <Input
                id="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="请输入姓名"
              />
            </div>
            <div className="space-y-2">
              <Label>性别</Label>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant={gender === 'male' ? 'default' : 'outline'}
                  className="flex-1"
                  onClick={() => setGender('male')}
                >
                  男
                </Button>
                <Button
                  type="button"
                  variant={gender === 'female' ? 'default' : 'outline'}
                  className="flex-1"
                  onClick={() => setGender('female')}
                >
                  女
                </Button>
              </div>
            </div>
          </div>

          {/* 历法类型 */}
          <div className="space-y-2">
            <Label>历法类型</Label>
            <div className="flex gap-2">
              <Button
                type="button"
                variant={birthType === 'solar' ? 'default' : 'outline'}
                className="flex-1"
                onClick={() => setBirthType('solar')}
              >
                <Calendar className="h-4 w-4 mr-2" />
                公历
              </Button>
              <Button
                type="button"
                variant={birthType === 'lunar' ? 'default' : 'outline'}
                className="flex-1"
                onClick={() => setBirthType('lunar')}
              >
                <Calendar className="h-4 w-4 mr-2" />
                农历
              </Button>
            </div>
          </div>

          {/* 出生日期 */}
          <div className="space-y-2">
            <Label>出生日期</Label>
            <div className="grid grid-cols-3 gap-2">
              <div className="space-y-1">
                <select
                  className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={year}
                  onChange={(e) => setYear(Number(e.target.value))}
                >
                  {Array.from({ length: 200 }, (_, i) => 1901 + i).map(y => (
                    <option key={y} value={y}>{y}年</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <select
                  className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={month}
                  onChange={(e) => setMonth(Number(e.target.value))}
                >
                  {Array.from({ length: 12 }, (_, i) => i + 1).map(m => (
                    <option key={m} value={m}>{m}月</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <select
                  className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={day}
                  onChange={(e) => setDay(Number(e.target.value))}
                >
                  {Array.from({ length: 31 }, (_, i) => i + 1).map(d => (
                    <option key={d} value={d}>{d}日</option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {/* 出生时间 */}
          <div className="space-y-2">
            <Label className="flex items-center gap-2">
              <Clock className="h-4 w-4" />
              出生时间
            </Label>
            <div className="grid grid-cols-2 gap-2">
              <select
                className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={hour}
                onChange={(e) => setHour(Number(e.target.value))}
              >
                {hourOptions.map(h => (
                  <option key={h} value={h}>{h.toString().padStart(2, '0')}时</option>
                ))}
              </select>
              <select
                className="w-full h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={minute}
                onChange={(e) => setMinute(Number(e.target.value))}
              >
                {minuteOptions.map(m => (
                  <option key={m} value={m}>{m.toString().padStart(2, '0')}分</option>
                ))}
              </select>
            </div>
          </div>

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                排盘中...
              </>
            ) : (
              '开始排盘'
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}

function PillarCard({
  name,
  pillar,
  tenGod,
  isDayMaster
}: {
  name: string
  pillar: { stem: string; branch: string; nayin: string; wuxing: string; is_day_master?: boolean }
  tenGod?: string
  isDayMaster?: boolean
}) {
  return (
    <Card className={`text-center ${isDayMaster ? 'ring-2 ring-primary' : ''}`}>
      <CardHeader className="py-2 px-4">
        <CardDescription className="text-xs">{name}柱</CardDescription>
        {tenGod && (
          <Badge variant="outline" className="text-xs mt-1">{tenGod}</Badge>
        )}
        {isDayMaster && (
          <Badge className="text-xs mt-1">日主</Badge>
        )}
      </CardHeader>
      <CardContent className="py-4 px-2">
        <div className={`text-3xl font-bold mb-2 ${STEM_COLORS[pillar.stem] || ''}`}>
          {pillar.stem}
        </div>
        <div className="text-2xl font-bold text-muted-foreground mb-2">
          {pillar.branch}
        </div>
        <Badge className={WUXING_COLORS[pillar.wuxing]}>
          {pillar.wuxing}
        </Badge>
        <div className="text-xs text-muted-foreground mt-2">
          {pillar.nayin}
        </div>
      </CardContent>
    </Card>
  )
}

function FiveElementsChart({ elements }: { elements: Record<string, number> }) {
  const total = Object.values(elements).reduce((a, b) => a + b, 0)

  return (
    <Card>
      <CardHeader className="py-3 px-4">
        <CardTitle className="text-base">五行统计</CardTitle>
      </CardHeader>
      <CardContent className="py-2 px-4">
        <div className="space-y-3">
          {Object.entries(elements).map(([element, count]) => (
            <div key={element} className="flex items-center gap-3">
              <Badge className={`${WUXING_COLORS[element]} w-8 justify-center`}>
                {element}
              </Badge>
              <div className="flex-1 h-2 bg-muted rounded-full overflow-hidden">
                <div
                  className={`h-full ${
                    element === '金' ? 'bg-yellow-500' :
                    element === '木' ? 'bg-green-500' :
                    element === '水' ? 'bg-blue-500' :
                    element === '火' ? 'bg-red-500' :
                    'bg-amber-500'
                  }`}
                  style={{ width: `${(count / total) * 100}%` }}
                />
              </div>
              <span className="text-sm text-muted-foreground w-8 text-right">{count}</span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

function ShenshaList({ shensha }: { shensha: Array<{ name: string; position: string }> }) {
  if (shensha.length === 0) return null

  return (
    <Card>
      <CardHeader className="py-3 px-4">
        <CardTitle className="text-base">神煞</CardTitle>
      </CardHeader>
      <CardContent className="py-2 px-4">
        <div className="flex flex-wrap gap-2">
          {shensha.map((s, i) => (
            <Badge key={i} variant="secondary">
              {s.name}（{s.position}）
            </Badge>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

function DayunTable({ dayun }: { dayun: Array<{ order: number; stem: string; branch: string; age_range: string }> }) {
  return (
    <Card>
      <CardHeader className="py-3 px-4">
        <CardTitle className="text-base">大运</CardTitle>
      </CardHeader>
      <CardContent className="py-2 px-4">
        <div className="overflow-x-auto">
          <div className="flex gap-2 min-w-max">
            {dayun.map((d) => (
              <div key={d.order} className="text-center p-2 rounded bg-muted min-w-[60px]">
                <div className="text-xs text-muted-foreground mb-1">{d.age_range}岁</div>
                <div className={`text-lg font-bold ${STEM_COLORS[d.stem]}`}>
                  {d.stem}
                </div>
                <div className="text-lg font-bold text-muted-foreground">
                  {d.branch}
                </div>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function LiunianTable({ liunian }: { liunian: Record<string, { stem: string; branch: string }> }) {
  const years = Object.entries(liunian)

  return (
    <Card>
      <CardHeader className="py-3 px-4">
        <CardTitle className="text-base">流年</CardTitle>
      </CardHeader>
      <CardContent className="py-2 px-4">
        <div className="overflow-x-auto">
          <div className="flex gap-2 min-w-max">
            {years.map(([year, value]) => (
              <div key={year} className="text-center p-2 rounded bg-muted min-w-[50px]">
                <div className="text-xs text-muted-foreground mb-1">{year}</div>
                <div className={`font-bold ${STEM_COLORS[value.stem]}`}>
                  {value.stem}
                </div>
                <div className="font-bold text-muted-foreground">
                  {value.branch}
                </div>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function ChartResult({ chart }: { chart: BaziChartResponse }) {
  const { four_pillars, five_elements, ten_gods, shensha, dayun, liunian, basic_info } = chart

  return (
    <div className="space-y-6">
      {/* 基本信息 */}
      <Card className="bg-gradient-to-r from-primary/5 to-primary/10">
        <CardContent className="py-4 px-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold">{basic_info.name || '八字命盘'}</h2>
              <p className="text-muted-foreground">{basic_info.birth_time}</p>
              <p className="text-sm text-muted-foreground">{basic_info.lunar_time}</p>
            </div>
            <Badge variant="outline" className="text-base px-4 py-2">
              {basic_info.gender === 'male' ? '乾造' : '坤造'}
            </Badge>
          </div>
        </CardContent>
      </Card>

      {/* 四柱 */}
      <Card>
        <CardHeader className="py-3 px-4">
          <CardTitle className="text-base">四柱八字</CardTitle>
        </CardHeader>
        <CardContent className="py-4 px-4">
          <div className="grid grid-cols-4 gap-2 md:gap-4">
            <PillarCard name="年" pillar={four_pillars.year} tenGod={ten_gods.year} />
            <PillarCard name="月" pillar={four_pillars.month} tenGod={ten_gods.month} />
            <PillarCard name="日" pillar={four_pillars.day} isDayMaster />
            <PillarCard name="时" pillar={four_pillars.hour} tenGod={ten_gods.hour} />
          </div>
        </CardContent>
      </Card>

      {/* 五行和神煞 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <FiveElementsChart elements={five_elements} />
        <ShenshaList shensha={shensha} />
      </div>

      {/* 大运 */}
      <DayunTable dayun={dayun} />

      {/* 流年 */}
      <LiunianTable liunian={liunian} />

      <Separator />

      <p className="text-xs text-muted-foreground text-center">
        本排盘结果仅供参考，如需深度分析请联系专业命理师
      </p>
    </div>
  )
}

export default function BaziPage() {
  const { checkAuth } = useAuthStore()
  const [loading, setLoading] = useState(false)
  const [chart, setChart] = useState<BaziChartResponse | null>(null)
  const [error, setError] = useState('')

  useState(() => {
    checkAuth()
  })

  const handleSubmit = async (data: {
    name?: string
    gender: 'male' | 'female'
    birth_type: 'solar' | 'lunar'
    birth_year: number
    birth_month: number
    birth_day: number
    birth_hour: number
    birth_minute: number
  }) => {
    setLoading(true)
    setError('')

    try {
      const result = await baziApi.createChart({
        name: data.name,
        gender: data.gender,
        birth_type: data.birth_type,
        birth_year: data.birth_year,
        birth_month: data.birth_month,
        birth_day: data.birth_day,
        birth_hour: data.birth_hour,
        birth_minute: data.birth_minute,
      })
      setChart(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : '排盘失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header />

      <main className="flex-1 container py-6">
        <div className="max-w-4xl mx-auto space-y-6">
          {error && (
            <Card className="border-destructive bg-destructive/10">
              <CardContent className="py-3 px-4">
                <p className="text-destructive text-sm">{error}</p>
              </CardContent>
            </Card>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-1">
              <InputForm onSubmit={handleSubmit} loading={loading} />
            </div>

            <div className="lg:col-span-2">
              {chart ? (
                <ChartResult chart={chart} />
              ) : (
                <Card className="h-full flex items-center justify-center min-h-[400px]">
                  <CardContent className="text-center py-12">
                    <Sparkles className="h-16 w-16 text-muted-foreground/50 mx-auto mb-4" />
                    <h3 className="text-lg font-medium text-muted-foreground mb-2">
                      输入出生信息开始排盘
                    </h3>
                    <p className="text-sm text-muted-foreground">
                      支持公历和农历两种历法
                    </p>
                  </CardContent>
                </Card>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
