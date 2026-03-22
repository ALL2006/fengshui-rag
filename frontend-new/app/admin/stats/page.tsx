"use client"

import { useState, useEffect } from "react"
import {
  Users, History, Star, TrendingUp, Calendar,
  Loader2, BarChart3, Activity, FileText, Database
} from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { adminApi, knowledgeApi } from "@/lib/api/client"
import { AdminStats, KnowledgeStatus } from "@/types"
import {
  LineChart, Line, AreaChart, Area, BarChart, Bar,
  PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer
} from "recharts"

// 模拟趋势数据（实际应从API获取）
const generateTrendData = () => {
  const days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
  return days.map((day, index) => ({
    day,
    questions: Math.floor(Math.random() * 50) + 20,
    charts: Math.floor(Math.random() * 30) + 10,
    users: Math.floor(Math.random() * 10) + 1,
  }))
}

const COLORS = ['#22c55e', '#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6']

const userActivityData = [
  { name: '活跃用户', value: 65 },
  { name: '沉默用户', value: 35 },
]

const knowledgeCategoryData = [
  { name: '住宅风水', value: 40 },
  { name: '办公风水', value: 25 },
  { name: '八字命理', value: 20 },
  { name: '其他', value: 15 },
]

function StatCard({ title, value, subtitle, icon: Icon, trend, gradient }: {
  title: string
  value: string | number
  subtitle: string
  icon: React.ElementType
  trend?: number
  gradient: string
}) {
  return (
    <Card className="relative overflow-hidden">
      <div className={`absolute inset-0 opacity-5 bg-gradient-to-br ${gradient}`} />
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <div className={`p-2 rounded-lg bg-gradient-to-br ${gradient}`}>
          <Icon className="h-4 w-4 text-white" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        <div className="flex items-center gap-2 mt-1">
          <p className="text-xs text-muted-foreground">{subtitle}</p>
          {trend !== undefined && (
            <span className={`text-xs ${trend >= 0 ? 'text-green-500' : 'text-red-500'}`}>
              {trend >= 0 ? '+' : ''}{trend}%
            </span>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

function ChartSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-4 w-32" />
      <Skeleton className="h-[200px] w-full rounded-lg" />
    </div>
  )
}

export default function AdminStatsPage() {
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [knowledgeStatus, setKnowledgeStatus] = useState<KnowledgeStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [trendData] = useState(generateTrendData)

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      try {
        const [statsData, knowledgeData] = await Promise.all([
          adminApi.getStats(),
          knowledgeApi.getStatus(),
        ])
        setStats(statsData)
        setKnowledgeStatus(knowledgeData)
      } catch (err) {
        console.error('获取数据失败:', err)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">数据统计</h1>
        <p className="text-muted-foreground mt-2">平台运营数据概览</p>
      </div>

      {/* 核心指标卡片 */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {loading ? (
          Array(4).fill(0).map((_, i) => (
            <Card key={i}>
              <CardHeader className="pb-2">
                <Skeleton className="h-4 w-24" />
              </CardHeader>
              <CardContent>
                <Skeleton className="h-8 w-16 mb-2" />
                <Skeleton className="h-3 w-32" />
              </CardContent>
            </Card>
          ))
        ) : (
          <>
            <StatCard
              title="总用户数"
              value={stats?.total_users || 0}
              subtitle={`今日新增 ${stats?.users_today || 0} 人`}
              icon={Users}
              trend={12}
              gradient="from-blue-500 to-cyan-500"
            />
            <StatCard
              title="活跃用户"
              value={stats?.active_users || 0}
              subtitle={`占比 ${stats?.total_users ? Math.round((stats.active_users / stats.total_users) * 100) : 0}%`}
              icon={TrendingUp}
              trend={5}
              gradient="from-green-500 to-emerald-500"
            />
            <StatCard
              title="总排盘数"
              value={stats?.total_charts || 0}
              subtitle={`今日 ${stats?.charts_today || 0} 次`}
              icon={History}
              trend={8}
              gradient="from-purple-500 to-pink-500"
            />
            <StatCard
              title="总收藏数"
              value={stats?.total_favorites || 0}
              subtitle={`人均 ${stats?.total_users ? Math.round(stats.total_favorites / stats.total_users) : 0} 个`}
              icon={Star}
              gradient="from-amber-500 to-orange-500"
            />
          </>
        )}
      </div>

      {/* 趋势图表 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              问答趋势
            </CardTitle>
            <CardDescription>近7天问答次数统计</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <ChartSkeleton />
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <AreaChart data={trendData}>
                  <defs>
                    <linearGradient id="colorQuestions" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#22c55e" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis dataKey="day" className="text-xs" />
                  <YAxis className="text-xs" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px'
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="questions"
                    stroke="#22c55e"
                    fillOpacity={1}
                    fill="url(#colorQuestions)"
                    name="问答次数"
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-primary" />
              排盘统计
            </CardTitle>
            <CardDescription>近7天八字排盘次数</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <ChartSkeleton />
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={trendData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis dataKey="day" className="text-xs" />
                  <YAxis className="text-xs" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px'
                    }}
                  />
                  <Bar dataKey="charts" fill="#8b5cf6" radius={[4, 4, 0, 0]} name="排盘次数" />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* 饼图区域 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-primary" />
              用户活跃度
            </CardTitle>
            <CardDescription>用户活跃状态分布</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <ChartSkeleton />
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={userActivityData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  >
                    {userActivityData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px'
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5 text-primary" />
              知识库分类
            </CardTitle>
            <CardDescription>知识库文档分类分布</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <ChartSkeleton />
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={knowledgeCategoryData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  >
                    {knowledgeCategoryData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px'
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* 知识库状态 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="h-5 w-5" />
            知识库状态
          </CardTitle>
          <CardDescription>知识库文档和索引状态</CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="grid gap-4 md:grid-cols-3">
              <Skeleton className="h-16" />
              <Skeleton className="h-16" />
              <Skeleton className="h-16" />
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-3">
              <div className="p-4 rounded-xl bg-gradient-to-br from-blue-500/10 to-cyan-500/10 border border-blue-500/20">
                <p className="text-sm text-muted-foreground mb-1">文档数量</p>
                <p className="text-2xl font-bold text-blue-600 dark:text-blue-400">{knowledgeStatus?.documents || 0}</p>
              </div>
              <div className="p-4 rounded-xl bg-gradient-to-br from-green-500/10 to-emerald-500/10 border border-green-500/20">
                <p className="text-sm text-muted-foreground mb-1">文本块数</p>
                <p className="text-2xl font-bold text-green-600 dark:text-green-400">{knowledgeStatus?.chunks || 0}</p>
              </div>
              <div className="p-4 rounded-xl bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-purple-500/20">
                <p className="text-sm text-muted-foreground mb-1">最后更新</p>
                <p className="text-sm font-medium">
                  {knowledgeStatus?.last_update
                    ? new Date(knowledgeStatus.last_update).toLocaleString()
                    : '未知'}
                </p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* 系统信息 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Calendar className="h-5 w-5" />
            系统信息
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3 text-sm">
            <div className="flex justify-between p-3 rounded-lg bg-muted/30">
              <span className="text-muted-foreground">平台版本</span>
              <span className="font-medium">v1.0.0</span>
            </div>
            <div className="flex justify-between p-3 rounded-lg bg-muted/30">
              <span className="text-muted-foreground">技术栈</span>
              <span className="font-medium">FastAPI + Next.js</span>
            </div>
            <div className="flex justify-between p-3 rounded-lg bg-muted/30">
              <span className="text-muted-foreground">数据库</span>
              <span className="font-medium">SQLite + ChromaDB</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
