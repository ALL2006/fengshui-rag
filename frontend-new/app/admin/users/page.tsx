"use client"

import { useState, useEffect } from "react"
import {
  Users, Search, Loader2, UserX, UserCheck, Shield,
  Calendar, History, Star, MoreHorizontal, Mail, Ban
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { adminApi } from "@/lib/api/client"
import { AdminUser, AdminStats } from "@/types"
import { toast } from "sonner"

function StatCardSkeleton() {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <Skeleton className="h-4 w-20" />
        <Skeleton className="h-4 w-4 rounded-full" />
      </CardHeader>
      <CardContent>
        <Skeleton className="h-8 w-16 mb-1" />
        <Skeleton className="h-3 w-24" />
      </CardContent>
    </Card>
  )
}

function UserItemSkeleton() {
  return (
    <div className="flex items-center justify-between py-3">
      <div className="flex items-center gap-4">
        <Skeleton className="w-10 h-10 rounded-full" />
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <Skeleton className="h-4 w-24" />
            <Skeleton className="h-4 w-12" />
          </div>
          <Skeleton className="h-3 w-48" />
        </div>
      </div>
      <Skeleton className="h-8 w-16" />
    </div>
  )
}

function StatCard({ title, value, subtitle, icon: Icon, gradient }: {
  title: string
  value: number
  subtitle?: string
  icon: React.ElementType
  gradient: string
}) {
  return (
    <Card className="relative overflow-hidden">
      <div className={`absolute inset-0 opacity-5 bg-gradient-to-br ${gradient}`} />
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
        <div className={`p-2 rounded-lg bg-gradient-to-br ${gradient}`}>
          <Icon className="h-4 w-4 text-white" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {subtitle && <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>}
      </CardContent>
    </Card>
  )
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<AdminUser[]>([])
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [actionLoading, setActionLoading] = useState<string | null>(null)

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      try {
        const [usersData, statsData] = await Promise.all([
          adminApi.getUsers({ page, page_size: 20, search }),
          adminApi.getStats(),
        ])
        setUsers(usersData.items || [])
        setStats(statsData)
      } catch (err) {
        console.error('获取数据失败:', err)
        toast.error('获取数据失败')
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [page, search])

  const handleDeactivate = async (userId: string, username: string) => {
    setActionLoading(userId)
    try {
      await adminApi.deactivateUser(userId)
      setUsers(users.map(u => u.id === userId ? { ...u, is_active: false } : u))
      toast.success(`已禁用用户 ${username}`)
    } catch (err) {
      console.error('禁用用户失败:', err)
      toast.error('禁用用户失败')
    } finally {
      setActionLoading(null)
    }
  }

  const handleActivate = async (userId: string, username: string) => {
    setActionLoading(userId)
    try {
      await adminApi.activateUser(userId)
      setUsers(users.map(u => u.id === userId ? { ...u, is_active: true } : u))
      toast.success(`已激活用户 ${username}`)
    } catch (err) {
      console.error('激活用户失败:', err)
      toast.error('激活用户失败')
    } finally {
      setActionLoading(null)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">用户管理</h1>
        <p className="text-muted-foreground mt-2">管理平台用户</p>
      </div>

      {/* 统计卡片 */}
      <div className="grid gap-4 md:grid-cols-4">
        {loading ? (
          <>
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
          </>
        ) : stats ? (
          <>
            <StatCard
              title="总用户数"
              value={stats.total_users}
              subtitle={`今日新增 ${stats.users_today} 人`}
              icon={Users}
              gradient="from-blue-500 to-cyan-500"
            />
            <StatCard
              title="活跃用户"
              value={stats.active_users}
              subtitle={`占比 ${stats.total_users ? Math.round((stats.active_users / stats.total_users) * 100) : 0}%`}
              icon={UserCheck}
              gradient="from-green-500 to-emerald-500"
            />
            <StatCard
              title="总排盘数"
              value={stats.total_charts}
              subtitle={`今日 ${stats.charts_today} 次`}
              icon={History}
              gradient="from-purple-500 to-pink-500"
            />
            <StatCard
              title="总收藏数"
              value={stats.total_favorites}
              subtitle={`人均 ${stats.total_users ? Math.round(stats.total_favorites / stats.total_users) : 0} 个`}
              icon={Star}
              gradient="from-amber-500 to-orange-500"
            />
          </>
        ) : null}
      </div>

      {/* 搜索 */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="搜索用户名或邮箱..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 bg-muted/30 border-0 focus-visible:ring-2"
          />
        </div>
      </div>

      {/* 用户列表 */}
      <Card>
        <CardHeader>
          <CardTitle>用户列表</CardTitle>
          <CardDescription>共 {users.length} 个用户</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {loading ? (
              <>
                <UserItemSkeleton />
                <Separator />
                <UserItemSkeleton />
                <Separator />
                <UserItemSkeleton />
              </>
            ) : users.length === 0 ? (
              <div className="text-center py-12">
                <Users className="h-12 w-12 mx-auto text-muted-foreground/50 mb-4" />
                <p className="text-muted-foreground">
                  {search ? '未找到匹配的用户' : '暂无用户数据'}
                </p>
              </div>
            ) : (
              users.map((user) => (
                <div key={user.id} className="group">
                  <div className="flex items-center justify-between py-3 hover:bg-muted/30 rounded-lg px-2 -mx-2 transition-colors">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary to-primary/60 flex items-center justify-center shadow-md">
                        <span className="font-bold text-primary-foreground">
                          {user.username[0].toUpperCase()}
                        </span>
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{user.username}</span>
                          {user.role === 'ADMIN' && (
                            <Badge className="bg-gradient-to-r from-amber-500 to-orange-500 border-0">
                              <Shield className="h-3 w-3 mr-1" />
                              管理员
                            </Badge>
                          )}
                          <Badge variant={user.is_active ? 'default' : 'destructive'} className="text-xs">
                            {user.is_active ? '活跃' : '已禁用'}
                          </Badge>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-muted-foreground mt-1">
                          {user.email && (
                            <span className="flex items-center gap-1">
                              <Mail className="h-3 w-3" />
                              {user.email}
                            </span>
                          )}
                          <span className="flex items-center gap-1">
                            <History className="h-3 w-3" />
                            {user.chart_count} 次排盘
                          </span>
                          <span className="flex items-center gap-1">
                            <Star className="h-3 w-3" />
                            {user.favorite_count} 个收藏
                          </span>
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {user.role !== 'admin' && (
                        actionLoading === user.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="icon" className="h-8 w-8">
                                <MoreHorizontal className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              {user.is_active ? (
                                <DropdownMenuItem
                                  onClick={() => handleDeactivate(user.id, user.username)}
                                  className="text-destructive"
                                >
                                  <Ban className="h-4 w-4 mr-2" />
                                  禁用用户
                                </DropdownMenuItem>
                              ) : (
                                <DropdownMenuItem
                                  onClick={() => handleActivate(user.id, user.username)}
                                >
                                  <UserCheck className="h-4 w-4 mr-2" />
                                  激活用户
                                </DropdownMenuItem>
                              )}
                            </DropdownMenuContent>
                          </DropdownMenu>
                        )
                      )}
                    </div>
                  </div>
                  <Separator />
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
