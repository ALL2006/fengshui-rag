"use client"

import { useState, useEffect, useCallback } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import {
  Database,
  FileText,
  Upload,
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  Trash2,
  Download
} from "lucide-react"
import { knowledgeApi } from "@/lib/api/client"
import { KnowledgeStatus } from "@/types"

interface TaskInfo {
  task_id: string
  task_type: string
  status: "pending" | "running" | "completed" | "failed"
  progress: number
  message: string
  created_at?: string
}

// 统计卡片组件
function StatCard({
  title,
  value,
  description,
  icon: Icon,
}: {
  title: string
  value: number | string
  description: string
  icon: React.ComponentType<{ className?: string }>
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {title}
        </CardTitle>
        <Icon className="h-5 w-5 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        <p className="text-xs text-muted-foreground mt-1">{description}</p>
      </CardContent>
    </Card>
  )
}

// 上传区域组件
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
    <Card>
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
          className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
            isDragging
              ? "border-primary bg-primary/5"
              : "border-muted-foreground/25 hover:border-muted-foreground/50"
          }`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          {isUploading ? (
            <div className="space-y-3">
              <Loader2 className="h-10 w-10 mx-auto animate-spin text-primary" />
              <p className="text-sm text-muted-foreground">
                {uploadProgress?.message || "上传处理中..."}
              </p>
              {uploadProgress && (
                <div className="w-full bg-muted rounded-full h-2">
                  <div
                    className="bg-primary h-2 rounded-full transition-all"
                    style={{ width: `${uploadProgress.progress}%` }}
                  />
                </div>
              )}
            </div>
          ) : (
            <>
              <Upload className="h-10 w-10 mx-auto text-muted-foreground mb-4" />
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

// 任务列表组件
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
      <div className="flex items-center justify-center py-8">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    )
  }

  if (tasks.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        暂无任务记录
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {tasks.map((task) => (
        <div
          key={task.task_id}
          className="flex items-center justify-between p-4 rounded-lg border bg-card"
        >
          <div className="flex items-center gap-3">
            {getStatusIcon(task.status)}
            <div>
              <p className="font-medium">
                {task.task_type === "upload" ? "文档上传" : "知识库重建"}
              </p>
              <p className="text-sm text-muted-foreground">{task.message}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {task.status === "running" && (
              <div className="w-24 bg-muted rounded-full h-2">
                <div
                  className="bg-primary h-2 rounded-full"
                  style={{ width: `${task.progress}%` }}
                />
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

  // 获取知识库状态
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

  // 获取任务列表
  const fetchTasks = useCallback(async () => {
    try {
      const data = await knowledgeApi.listTasks()
      // 类型转换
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
    // 定时刷新任务列表
    const interval = setInterval(fetchTasks, 5000)
    return () => clearInterval(interval)
  }, [fetchStatus, fetchTasks])

  // 上传文件
  const handleUpload = async (file: File) => {
    setIsUploading(true)
    setUploadProgress({ progress: 0, message: "准备上传..." })

    try {
      const result = await knowledgeApi.upload(file)
      setUploadProgress({ progress: 50, message: "上传成功，处理中..." })

      // 轮询任务状态
      const pollResult = await knowledgeApi.pollTask(
        result.task_id,
        (progress, message) => {
          setUploadProgress({ progress, message })
        }
      )

      if (pollResult.success) {
        setUploadProgress({ progress: 100, message: "处理完成！" })
        // 刷新状态
        await fetchStatus()
        await fetchTasks()
      } else {
        setUploadProgress({ progress: 100, message: `处理失败: ${pollResult.error}` })
      }
    } catch (error) {
      setUploadProgress({
        progress: 100,
        message: `上传失败: ${error instanceof Error ? error.message : "未知错误"}`,
      })
    } finally {
      setTimeout(() => {
        setIsUploading(false)
        setUploadProgress(null)
      }, 2000)
    }
  }

  // 重建知识库
  const handleRebuild = async () => {
    if (!confirm("确定要重建知识库吗？这将重新处理所有文档。")) {
      return
    }

    setIsRebuilding(true)
    setRebuildProgress({ progress: 0, message: "开始重建..." })

    try {
      const result = await knowledgeApi.rebuild()

      // 轮询任务状态
      const pollResult = await knowledgeApi.pollTask(
        result.task_id,
        (progress, message) => {
          setRebuildProgress({ progress, message })
        }
      )

      if (pollResult.success) {
        setRebuildProgress({ progress: 100, message: "重建完成！" })
        await fetchStatus()
        await fetchTasks()
      } else {
        setRebuildProgress({ progress: 100, message: `重建失败: ${pollResult.error}` })
      }
    } catch (error) {
      setRebuildProgress({
        progress: 100,
        message: `重建失败: ${error instanceof Error ? error.message : "未知错误"}`,
      })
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
        <StatCard
          title="文档总数"
          value={status?.documents ?? 0}
          description="已上传的文档数量"
          icon={FileText}
        />
        <StatCard
          title="分块总数"
          value={status?.chunks ?? 0}
          description="文档切分后的块数"
          icon={Database}
        />
        <StatCard
          title="BM25索引"
          value={status?.bm25_chunks ?? 0}
          description="BM25检索索引数"
          icon={Database}
        />
        <StatCard
          title="最后更新"
          value={status?.last_update ? new Date(status.last_update).toLocaleDateString() : "-"}
          description="知识库最后更新时间"
          icon={Clock}
        />
      </div>

      {/* 操作区 */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* 上传区域 */}
        <UploadArea
          onUpload={handleUpload}
          isUploading={isUploading}
          uploadProgress={uploadProgress}
        />

        {/* 重建区域 */}
        <Card>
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
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  <Loader2 className="h-5 w-5 animate-spin text-primary" />
                  <span className="text-sm">{rebuildProgress?.message}</span>
                </div>
                {rebuildProgress && (
                  <div className="w-full bg-muted rounded-full h-2">
                    <div
                      className="bg-primary h-2 rounded-full transition-all"
                      style={{ width: `${rebuildProgress.progress}%` }}
                    />
                  </div>
                )}
              </div>
            ) : (
              <Button onClick={handleRebuild} className="w-full">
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
