"use client"

import { useState, useEffect } from "react"
import {
  Users, History, Star, TrendingUp, Calendar,
  Loader2, BarChart3
} from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { adminApi, knowledgeApi } from "@/lib/api/client"
import { AdminStats, KnowledgeStatus } from "@/types"

export default function AdminStatsPage() {
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [knowledgeStatus, setKnowledgeStatus] = useState<KnowledgeStatus | null>(null)
  const [loading, setLoading] = useState(true)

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

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">数据统计</h1>
        <p className="text-muted-foreground mt-2">平台运营数据概览</p>
      </div>

      {/* 用户统计 */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">总用户数</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.total_users || 0}</div>
            <p className="text-xs text-muted-foreground">
              今日新增 {stats?.users_today || 0} 人
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">活跃用户</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.active_users || 0}</div>
            <p className="text-xs text-muted-foreground">
              占比 {stats?.total_users ? Math.round((stats.active_users / stats.total_users) * 100) : 0}%
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">总排盘数</CardTitle>
            <History className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.total_charts || 0}</div>
            <p className="text-xs text-muted-foreground">
              今日 {stats?.charts_today || 0} 次
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">总收藏数</CardTitle>
            <Star className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.total_favorites || 0}</div>
            <p className="text-xs text-muted-foreground">
              人均 {stats?.total_users ? Math.round(stats.total_favorites / stats.total_users) : 0} 个
            </p>
          </CardContent>
        </Card>
      </div>

      {/* 知识库状态 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5" />
            知识库状态
          </CardTitle>
          <CardDescription>知识库文档和索引状态</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3">
            <div className="space-y-2">
              <p className="text-sm text-muted-foreground">文档数量</p>
              <p className="text-2xl font-bold">{knowledgeStatus?.documents || 0}</p>
            </div>
            <div className="space-y-2">
              <p className="text-sm text-muted-foreground">文本块数</p>
              <p className="text-2xl font-bold">{knowledgeStatus?.chunks || 0}</p>
            </div>
            <div className="space-y-2">
              <p className="text-sm text-muted-foreground">最后更新</p>
              <p className="text-sm font-medium">
                {knowledgeStatus?.last_update
                  ? new Date(knowledgeStatus.last_update).toLocaleString()
                  : '未知'}
              </p>
            </div>
          </div>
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
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-muted-foreground">平台版本</span>
              <span className="font-medium">v1.0.0</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">技术栈</span>
              <span className="font-medium">FastAPI + Next.js</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">数据库</span>
              <span className="font-medium">SQLite + ChromaDB</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
