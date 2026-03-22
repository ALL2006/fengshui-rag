"use client"

import { useState, useEffect, useCallback } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { Progress } from "@/components/ui/progress"
import {
  Database,
  FileText,
  Upload,
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  Zap,
  FileSearch
} from "lucide-react"
import { knowledgeApi } from "@/lib/api/client"
import { KnowledgeStatus } from "@/types"
import { toast } from "sonner"

interface TaskInfo {
  task_id: string
  task_type: string
  status: "pending" | "running" | "completed" | "failed"
  progress: number
  message: string
  created_at?: string
}

function StatCardSkeleton() {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <Skeleton className="h-4 w-20" />
        <Skeleton className="h-5 w-5 rounded-full" />
      </CardHeader>
      <CardContent>
        <Skeleton className="h-8 w-16 mb-1" />
        <Skeleton className="h-3 w-28" />
      </CardContent>
    </Card>
  )
}

function StatCard({
  title,
  value,
  description,
  icon: Icon,
  gradient,
}: {
  title: string
  value: number | string
  description: string
  icon: React.ComponentType<{ className?: string }>
  gradient: string
}) {
  return (
    <Card className="relative overflow-hidden group">
      <div className={`absolute inset-0 opacity-5 group-hover:opacity-10 transition-opacity bg-gradient-to-br ${gradient}`} />
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {title}
        </CardTitle>
        <div className={`p-2 rounded-lg bg-gradient-to-br ${gradient}`}>
          <Icon className="h-4 w-4 text-white" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        <p className="text-xs text-muted-foreground mt-1">{description}</p>
      </CardContent>
    </Card>
  )
}

function UploadArea({
  onUpload,
  isUploading,
  uploadProgress,
}: {
  onUpload: (file: File) => void
  isUploading: boolean
  uploadProgress: { progress: number; message: string } | null
}) {
  const [isDragging, setIsDragging] = useState(false)

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) {
      onUpload(file)
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      onUpload(file)
    }
  }

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-lg flex items-center gap-2">
          <Upload className="h-5 w-5" />
          上传文档
        </CardTitle>
        <CardDescription>
          支持 PDF、DOCX、TXT、MD 格式，单文件最大 50MB
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div
          className={`border-2 border-dashed rounded-xl p-8 text-center transition-all ${
            isDragging
              ? "border-primary bg-primary/5 scale-[1.02]"
              : "border-muted-foreground/25 hover:border-primary/50"
          }`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          {isUploading ? (
            <div className="space-y-4">
              <div className="relative w-16 h-16 mx-auto">
                <div className="absolute inset-0 rounded-full border-4 border-primary/20" />
                <div
                  className="absolute inset-0 rounded-full border-4 border-primary border-t-transparent animate-spin"
                />
                <Upload className="absolute inset-0 m-auto h-6 w-6 text-primary" />
              </div>
              <p className="text-sm text-muted-foreground">
                {uploadProgress?.message || "上传处理中..."}
              </p>
              {uploadProgress && (
                <Progress value={uploadProgress.progress} className="h-2" />
              )}
            </div>
          ) : (
            <>
              <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center">
                <Upload className="h-8 w-8 text-primary" />
              </div>
              <p className="text-sm text-muted-foreground mb-2">
                拖拽文件到此处，或点击选择文件
              </p>
              <label>
                <input
                  type="file"
                  className="hidden"
                  accept=".pdf,.docx,.doc,.txt,.md"
                  onChange={handleFileSelect}
                />
                <Button variant="outline" className="mt-2" asChild>
                  <span>选择文件</span>
                </Button>
              </label>
            </>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

function TaskList({
  tasks,
  isLoading,
}: {
  tasks: TaskInfo[]
  isLoading: boolean
}) {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle className="h-4 w-4 text-green-500" />
      case "failed":
        return <XCircle className="h-4 w-4 text-red-500" />
      case "running":
        return <Loader2 className="h-4 w-4 text-blue-500 animate-spin" />
      default:
        return <Clock className="h-4 w-4 text-yellow-500" />
    }
  }

  const getStatusBadge = (status: string) => {
    const variants: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
      completed: "default",
      running: "secondary",
      failed: "destructive",
      pending: "outline",
    }
    const labels: Record<string, string> = {
      completed: "已完成",
      running: "进行中",
      failed: "失败",
      pending: "等待中",
    }
    return <Badge variant={variants[status] || "outline"}>{labels[status] || status}</Badge>
  }

  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map(i => (
          <div key={i} className="flex items-center gap-4 p-4 rounded-lg border">
            <Skeleton className="h-4 w-4 rounded-full" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="h-3 w-48" />
            </div>
            <Skeleton className="h-6 w-16" />
          </div>
        ))}
      </div>
    )
  }

  if (tasks.length === 0) {
    return (
      <div className="text-center py-12">
        <FileSearch className="h-12 w-12 mx-auto text-muted-foreground/50 mb-4" />
        <p className="text-muted-foreground">暂无任务记录</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {tasks.map((task) => (
        <div
          key={task.task_id}
          className="flex items-center justify-between p-4 rounded-xl border bg-card hover:bg-muted/30 transition-colors"
        >
          <div className="flex items-center gap-4">
            {getStatusIcon(task.status)}
            <div>
              <p className="font-medium">
                {task.task_type === "upload" ? "文档上传" : "知识库重建"}
              </p>
              <p className="text-sm text-muted-foreground">{task.message}</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {task.status === "running" && (
              <div className="w-24">
                <Progress value={task.progress} className="h-2" />
              </div>
            )}
            {getStatusBadge(task.status)}
          </div>
        </div>
      ))}
    </div>
  )
}

export default function KnowledgePage() {
  const [status, setStatus] = useState<KnowledgeStatus | null>(null)
  const [tasks, setTasks] = useState<TaskInfo[]>([])
  const [isLoadingStatus, setIsLoadingStatus] = useState(true)
  const [isLoadingTasks, setIsLoadingTasks] = useState(true)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState<{ progress: number; message: string } | null>(null)
  const [isRebuilding, setIsRebuilding] = useState(false)
  const [rebuildProgress, setRebuildProgress] = useState<{ progress: number; message: string } | null>(null)

  const fetchStatus = useCallback(async () => {
    try {
      const data = await knowledgeApi.getStatus()
      setStatus(data)
    } catch (error) {
      console.error("获取知识库状态失败:", error)
    } finally {
      setIsLoadingStatus(false)
    }
  }, [])

  const fetchTasks = useCallback(async () => {
    try {
      const data = await knowledgeApi.listTasks()
      const tasks = (data.data || []).map(t => ({
        ...t,
        status: t.status as "pending" | "running" | "completed" | "failed"
      }))
      setTasks(tasks)
    } catch (error) {
      console.error("获取任务列表失败:", error)
    } finally {
      setIsLoadingTasks(false)
    }
  }, [])

  useEffect(() => {
    fetchStatus()
    fetchTasks()
    const interval = setInterval(fetchTasks, 5000)
    return () => clearInterval(interval)
  }, [fetchStatus, fetchTasks])

  const handleUpload = async (file: File) => {
    setIsUploading(true)
    setUploadProgress({ progress: 0, message: "准备上传..." })

    try {
      const result = await knowledgeApi.upload(file)
      setUploadProgress({ progress: 50, message: "上传成功，处理中..." })

      const pollResult = await knowledgeApi.pollTask(
        result.task_id,
        (progress, message) => {
          setUploadProgress({ progress, message })
        }
      )

      if (pollResult.success) {
        setUploadProgress({ progress: 100, message: "处理完成！" })
        toast.success("文档上传成功")
        await fetchStatus()
        await fetchTasks()
      } else {
        setUploadProgress({ progress: 100, message: `处理失败: ${pollResult.error}` })
        toast.error(`处理失败: ${pollResult.error}`)
      }
    } catch (error) {
      setUploadProgress({
        progress: 100,
        message: `上传失败: ${error instanceof Error ? error.message : "未知错误"}`,
      })
      toast.error(`上传失败: ${error instanceof Error ? error.message : "未知错误"}`)
    } finally {
      setTimeout(() => {
        setIsUploading(false)
        setUploadProgress(null)
      }, 2000)
    }
  }

  const handleRebuild = async () => {
    if (!confirm("确定要重建知识库吗？这将重新处理所有文档。")) {
      return
    }

    setIsRebuilding(true)
    setRebuildProgress({ progress: 0, message: "开始重建..." })
    toast.info("开始重建知识库")

    try {
      const result = await knowledgeApi.rebuild()

      const pollResult = await knowledgeApi.pollTask(
        result.task_id,
        (progress, message) => {
          setRebuildProgress({ progress, message })
        }
      )

      if (pollResult.success) {
        setRebuildProgress({ progress: 100, message: "重建完成！" })
        toast.success("知识库重建成功")
        await fetchStatus()
        await fetchTasks()
      } else {
        setRebuildProgress({ progress: 100, message: `重建失败: ${pollResult.error}` })
        toast.error(`重建失败: ${pollResult.error}`)
      }
    } catch (error) {
      setRebuildProgress({
        progress: 100,
        message: `重建失败: ${error instanceof Error ? error.message : "未知错误"}`,
      })
      toast.error(`重建失败: ${error instanceof Error ? error.message : "未知错误"}`)
    } finally {
      setTimeout(() => {
        setIsRebuilding(false)
        setRebuildProgress(null)
      }, 2000)
    }
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <div>
        <h1 className="text-3xl font-bold">知识库管理</h1>
        <p className="text-muted-foreground mt-1">
          管理风水知识库文档，支持上传和重建
        </p>
      </div>

      {/* 统计卡片 */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {isLoadingStatus ? (
          <>
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
          </>
        ) : (
          <>
            <StatCard
              title="文档总数"
              value={status?.documents ?? 0}
              description="已上传的文档数量"
              icon={FileText}
              gradient="from-blue-500 to-cyan-500"
            />
            <StatCard
              title="分块总数"
              value={status?.chunks ?? 0}
              description="文档切分后的块数"
              icon={Database}
              gradient="from-green-500 to-emerald-500"
            />
            <StatCard
              title="BM25索引"
              value={status?.bm25_chunks ?? 0}
              description="BM25检索索引数"
              icon={Zap}
              gradient="from-amber-500 to-orange-500"
            />
            <StatCard
              title="最后更新"
              value={status?.last_update ? new Date(status.last_update).toLocaleDateString() : "-"}
              description="知识库最后更新时间"
              icon={Clock}
              gradient="from-purple-500 to-pink-500"
            />
          </>
        )}
      </div>

      {/* 操作区 */}
      <div className="grid gap-6 md:grid-cols-2">
        <UploadArea
          onUpload={handleUpload}
          isUploading={isUploading}
          uploadProgress={uploadProgress}
        />

        <Card className="h-full">
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <RefreshCw className="h-5 w-5" />
              重建知识库
            </CardTitle>
            <CardDescription>
              重新处理所有文档，更新向量索引和BM25索引
            </CardDescription>
          </CardHeader>
          <CardContent>
            {isRebuilding ? (
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <div className="relative w-10 h-10">
                    <div className="absolute inset-0 rounded-full border-4 border-primary/20" />
                    <div className="absolute inset-0 rounded-full border-4 border-primary border-t-transparent animate-spin" />
                  </div>
                  <span className="text-sm">{rebuildProgress?.message}</span>
                </div>
                {rebuildProgress && (
                  <Progress value={rebuildProgress.progress} className="h-2" />
                )}
              </div>
            ) : (
              <Button
                onClick={handleRebuild}
                className="w-full bg-gradient-to-r from-primary to-primary/80 hover:from-primary/90 hover:to-primary/70"
              >
                <RefreshCw className="h-4 w-4 mr-2" />
                开始重建
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      <Separator />

      {/* 任务列表 */}
      <div>
        <h2 className="text-xl font-semibold mb-4">任务记录</h2>
        <TaskList tasks={tasks} isLoading={isLoadingTasks} />
      </div>
    </div>
  )
}
