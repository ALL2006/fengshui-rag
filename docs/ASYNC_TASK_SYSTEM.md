# 异步任务系统设计文档

> 创建时间：2026-03-21
> 解决问题：知识库管理API超时 (504 Gateway Timeout)

---

## 1. 问题背景

### 原始问题
- `/knowledge/upload` 和 `/knowledge/rebuild` 接口返回 504 超时
- 原因：文档处理（解析→分块→向量化→存储）是同步操作
- Nginx 默认超时 60秒，处理大量文档时无法完成

### 解决思路
将同步阻塞操作改为异步任务模式：
1. 接口立即返回 task_id
2. 后台异步执行任务
3. 前端轮询查询进度

---

## 2. 架构设计

```
┌─────────────┐     ┌─────────────┐     ┌─────────────────┐
│   前端      │────▶│  FastAPI    │────▶│  BackgroundTasks │
│  (轮询)     │◀────│  (立即响应)  │◀────│  (后台执行)      │
└─────────────┘     └─────────────┘     └─────────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │ TaskManager │
                    │ (内存存储)   │
                    └─────────────┘
```

---

## 3. 核心组件

### 3.1 TaskManager (任务管理器)

```python
# backend/app/services/task_manager.py

class TaskStatus(str, Enum):
    PENDING = "pending"      # 等待执行
    RUNNING = "running"      # 正在执行
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"        # 执行失败

@dataclass
class TaskInfo:
    task_id: str
    task_type: str
    status: TaskStatus
    progress: int           # 0-100
    message: str
    result: Optional[Dict]
    error: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]

class TaskManager:
    def __init__(self):
        self._tasks: Dict[str, TaskInfo] = {}
        self._lock = asyncio.Lock()

    async def create_task(self, task_type: str) -> str:
        """创建任务，返回任务ID"""

    async def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务信息"""

    async def update_task(self, task_id: str, status, progress, message, ...):
        """更新任务状态"""

    async def run_task(self, task_id: str, coro: Callable, ...):
        """在后台运行任务"""

    def start_background_task(self, task_id: str, coro: Callable, ...):
        """启动后台任务（非阻塞）"""
        asyncio.create_task(self.run_task(task_id, coro, ...))
```

### 3.2 API 端点

```python
# backend/app/api/endpoints/knowledge.py

@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    task_manager: TaskManager = Depends(get_task_manager)
):
    # 创建任务
    task_id = await task_manager.create_task("upload")

    # 启动后台任务
    background_tasks.add_task(
        process_upload_task,
        task_id, content, filename, ...
    )

    # 立即返回
    return {"status": "accepted", "task_id": task_id}

@router.get("/task/{task_id}")
async def get_task_status(task_id: str, ...):
    task = await task_manager.get_task(task_id)
    return {"status": "success", "data": {...}}
```

### 3.3 前端 API 客户端

```typescript
// frontend-new/lib/api/client.ts

export const knowledgeApi = {
  // 上传文档（异步模式）
  upload: async (file: File): Promise<{task_id: string}> => {...},

  // 查询任务状态
  getTaskStatus: async (taskId: string): Promise<TaskStatus> => {...},

  // 轮询任务直到完成
  pollTask: async (
    taskId: string,
    onProgress?: (progress: number, message: string) => void,
    intervalMs: number = 1000,
    maxAttempts: number = 300
  ): Promise<{success: boolean; result?: any; error?: string}> => {
    for (let i = 0; i < maxAttempts; i++) {
      const task = await knowledgeApi.getTaskStatus(taskId)
      onProgress?.(task.progress, task.message)

      if (task.status === 'completed') return {success: true, result: task.result}
      if (task.status === 'failed') return {success: false, error: task.error}

      await new Promise(r => setTimeout(r, intervalMs))
    }
    return {success: false, error: '轮询超时'}
  }
}
```

---

## 4. 工作流程

### 上传文档流程
```
1. 用户选择文件 → 点击上传
2. POST /knowledge/upload → 返回 task_id
3. 前端显示"上传中..."
4. 轮询 GET /knowledge/task/{id}
   - progress: 10% "正在解析文档..."
   - progress: 50% "正在向量化..."
   - progress: 100% "文档上传成功"
5. 前端显示完成状态
```

### 重建知识库流程
```
1. 管理员点击"重建知识库"
2. POST /knowledge/rebuild → 返回 task_id
3. 前端显示进度条
4. 轮询 GET /knowledge/task/{id}
   - progress: 5% "正在清空向量库..."
   - progress: 10% "正在扫描文档..."
   - progress: 50% "正在向量化文档..."
   - progress: 100% "知识库重建成功"
5. 前端刷新知识库状态
```

---

## 5. 扩展性设计

### 5.1 持久化存储
当前使用内存存储，可扩展为 Redis：

```python
# 使用 Redis 存储
class RedisTaskManager(TaskManager):
    def __init__(self, redis_client: Redis):
        self.redis = redis_client

    async def create_task(self, task_type: str) -> str:
        task_id = str(uuid.uuid4())[:8]
        await self.redis.hset(f"task:{task_id}", mapping={
            "status": "pending",
            "progress": 0,
            "created_at": datetime.now().isoformat()
        })
        return task_id
```

### 5.2 WebSocket 实时推送
可升级为 WebSocket 实时推送进度：

```python
@router.websocket("/ws/task/{task_id}")
async def task_websocket(websocket: WebSocket, task_id: str):
    await websocket.accept()
    while True:
        task = await task_manager.get_task(task_id)
        await websocket.send_json(task.dict())
        if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
            break
        await asyncio.sleep(1)
```

---

## 6. 测试验证

### 测试命令
```bash
# 获取Token
TOKEN=$(curl -s https://www.masyun.site/rag/api/auth/login \
  -X POST -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  | jq -r '.token.access_token')

# 测试上传
curl -s https://www.masyun.site/rag/api/knowledge/upload \
  -X POST -H "Authorization: Bearer $TOKEN" \
  -F "file=@test.txt"
# 返回: {"status":"accepted","task_id":"xxx"}

# 查询任务状态
curl -s "https://www.masyun.site/rag/api/knowledge/task/xxx" \
  -H "Authorization: Bearer $TOKEN"
# 返回: {"status":"success","data":{"status":"completed","progress":100,...}}
```

---

## 7. 注意事项

1. **任务清理**：定期清理已完成的旧任务（默认保留24小时）
2. **并发限制**：可添加并发任务数限制，避免服务器过载
3. **错误处理**：任务失败时应记录详细错误信息
4. **超时设置**：设置任务最大执行时间，避免无限等待

---

**最后更新**：2026-03-21
