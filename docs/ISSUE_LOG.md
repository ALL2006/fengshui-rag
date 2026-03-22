# 问题解决日志

> 记录项目开发过程中遇到的问题和解决方案
> 创建时间：2026-03-21

---

## 2026-03-21 前端构建部署

### 问题 1: TypeScript HeadersInit 类型错误

**错误信息**：
```
./lib/api/client.ts:45:5
Type error: Element implicitly has an 'any' type because expression of type '"Authorization"'
can't be used to index type 'HeadersInit'.
Property 'Authorization' does not exist on type 'HeadersInit'.
```

**原因**：
TypeScript 的 `HeadersInit` 类型是一个联合类型，不支持直接的索引签名赋值。

**解决方案**：
将 `HeadersInit` 改为 `Record<string, string>` 类型。

```typescript
// 修改前
const headers: HeadersInit = {
  'Content-Type': 'application/json',
  ...options.headers,
}

// 修改后
const headers: Record<string, string> = {
  'Content-Type': 'application/json',
  ...(options.headers as Record<string, string>),
}
```

**影响文件**：`lib/api/client.ts` (第 39 行和第 124 行)

---

### 问题 2: Next.js 15 + Google Fonts 兼容性问题

**错误信息**：
```
[TypeError: generate is not a function]
```

**原因**：
Next.js 15 中 `next/font/google` 的 API 发生了变化，导致与 React 19 的某些组合出现兼容性问题。

**解决方案**：
移除 Google Fonts 导入，使用系统字体栈。

```typescript
// 修改前
import { Inter } from "next/font/google"
const inter = Inter({ subsets: ["latin"] })
<body className={inter.className}>

// 修改后
// 移除字体导入
<body className="font-sans antialiased">
```

**影响文件**：`app/layout.tsx`

---

### 问题 3: Windows 本地 npm 安装 tailwindcss 失败

**现象**：
- `npm install` 显示 "added 204 packages"
- 但 `npm ls tailwindcss` 显示 `(empty)`
- `node_modules/tailwindcss` 目录不存在

**尝试的解决方案**：
1. `npm cache clean --force` - 无效
2. 删除 node_modules 和 package-lock.json 重新安装 - 无效
3. `npm install --force` - 无效
4. `npm install --legacy-peer-deps` - 无效

**最终解决方案**：
直接在服务器（Linux Ubuntu）上进行 `npm install`，依赖安装正常，535 packages。

**结论**：
可能是 Windows 环境下 npm 的某个 bug，或者是镜像源的问题。在 Linux 服务器上安装正常。

---

### 问题 4: 服务器 git pull 需要 Gitee 认证

**错误信息**：
```
fatal: could not read Username for 'https://gitee.com': No such device or address
```

**原因**：
Gitee 仓库是私有的，需要认证。

**解决方案**：
使用 OAuth2 Token 进行认证。

```bash
git remote set-url origin https://oauth2:<token>@gitee.com/haobinjun/fengshui-rag.git
```

**替代方案**：
直接使用 Python 脚本 + paramiko 上传文件到服务器，绕过 git 认证问题。

---

### 问题 5: 服务器上 git pull 有冲突

**错误信息**：
```
error: The following untracked working tree files would be overwritten by merge:
  .gitignore
  README.md
  backend/...
  ...
```

**原因**：
服务器上的目录已经有一些文件，与 git 仓库中的文件冲突。

**解决方案**：
跳过 git pull，直接使用 Python 脚本上传 `frontend-new` 目录到服务器。

---

## 2026-03-21 功能测试发现的问题

### 问题 6: 知识库管理API超时 (504 Gateway Timeout)

**现象**：
- `/knowledge/upload` 返回 504
- `/knowledge/rebuild` 返回 504

**测试结果**：
```
| API | 状态 | HTTP |
|-----|------|------|
| /knowledge/status | ✅ 可用 | 200 |
| /knowledge/upload | ❌ 超时 | 504 |
| /knowledge/rebuild | ❌ 超时 | 504 |
```

**原因**：
1. 文档处理（解析→分块→向量化→存储）是同步操作
2. 处理45个文档/280个chunks耗时超过Nginx默认60秒超时
3. Nginx配置在 `/etc/nginx/sites-enabled/masyun.conf`

**解决方案**：
将同步操作改为异步任务模式：
1. 创建后台任务管理器
2. 上传/重建接口立即返回 task_id
3. 新增 `/knowledge/task/{task_id}` 查询任务状态
4. 前端轮询任务状态

**技术实现细节**：

```python
# 1. 创建任务管理器 (task_manager.py)
class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class TaskManager:
    async def create_task(self, task_type: str) -> str:
        task_id = str(uuid.uuid4())[:8]
        # ... 创建任务记录

    async def run_task(self, task_id: str, coro: Callable, *args, **kwargs):
        # ... 后台执行任务

# 2. 修改API端点 (knowledge.py)
@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    ...
):
    task_id = await task_manager.create_task("upload")
    background_tasks.add_task(process_upload_task, ...)
    return {"status": "accepted", "task_id": task_id}

@router.get("/task/{task_id}")
async def get_task_status(task_id: str, ...):
    task = await task_manager.get_task(task_id)
    return {"status": "success", "data": {...}}
```

**测试结果**：
```
=== 修复前 ===
POST /knowledge/upload → 504 Gateway Timeout
POST /knowledge/rebuild → 504 Gateway Timeout

=== 修复后 ===
POST /knowledge/upload → 200 {"status":"accepted","task_id":"98c76fec"}
GET /knowledge/task/98c76fec → {"status":"completed","progress":100}

POST /knowledge/rebuild → 200 {"status":"accepted","task_id":"7fe20fab"}
GET /knowledge/task/7fe20fab → {"status":"completed","progress":100}
```

**影响文件**：
- `backend/app/api/endpoints/knowledge.py` - 修改为异步模式
- `backend/app/services/task_manager.py` - 新增任务管理器
- `backend/app/services/document_processor.py` - 新增 process_upload_from_bytes 方法
- `frontend-new/lib/api/client.ts` - 新增 getTaskStatus/pollTask 方法

**服务器重启命令**：
```bash
sudo systemctl restart rag-api
```

**设计模式**：
- 使用 FastAPI BackgroundTasks 实现非阻塞后台任务
- 任务状态使用内存存储（可扩展为Redis）
- 前端可通过轮询 `/task/{id}` 获取进度

---

### 问题 7: React Hydration 错误 (#418)

**错误信息**：
```
Uncaught Error: Minified React error #418
Hydration failed because the server rendered HTML didn't match the client.
```

**现象**：
- 用户输入问题后无法收到回复
- 控制台报 Hydration 错误

**原因**：
1. `auth-store.ts` 在初始化时访问 `localStorage`，导致服务端/客户端状态不一致
2. `page.tsx` 中流式响应回调存在闭包问题，`currentAnswer` 未正确更新

**解决方案**：

```typescript
// 1. 修复 auth-store.ts - 初始状态不访问 localStorage
export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  // 修复前: isAuthenticated: !!getAccessToken()  // 服务端会报错
  // 修复后: 初始化为 false，在 useEffect 中检查
  isAuthenticated: false,
  isLoading: true,
  ...
}))

// 2. 修复 page.tsx - 使用 useRef 解决闭包问题
const currentAnswerRef = useRef<string>("")

useEffect(() => {
  currentAnswerRef.current = currentAnswer
}, [currentAnswer])

// 在回调中使用 ref 获取最新值
await chatApi.askStream(
  { question, history },
  (chunk) => {
    if (chunk.type === "content" && chunk.content) {
      const newAnswer = currentAnswerRef.current + chunk.content
      currentAnswerRef.current = newAnswer
      setCurrentAnswer(newAnswer)
    }
  },
  ...
)
```

**影响文件**：
- `frontend-new/stores/auth-store.ts`
- `frontend-new/app/page.tsx`

**技术要点**：
- Next.js SSR/SSG 时不能访问 `window`、`localStorage` 等浏览器 API
- React 闭包问题：回调函数中捕获的状态不会自动更新
- 解决方案：使用 `useRef` + `useEffect` 同步状态

---

## 待记录的问题

*（后续遇到的问题将在此记录）*

---

## 2026-03-21 认证系统数据库改造

### 任务：用户数据持久化

**背景**：
原认证系统使用内存字典存储用户数据，服务重启后用户数据丢失。

**改造方案**：
使用 SQLAlchemy + SQLite 替代内存存储。

**技术选型**：
- ORM: SQLAlchemy 2.0 (异步支持)
- 数据库: SQLite + aiosqlite (轻量级)
- 迁移: Alembic

**改动文件**：

| 操作 | 文件 | 说明 |
|-----|------|------|
| 新建 | `app/core/database.py` | 数据库连接配置 |
| 新建 | `app/models/db_user.py` | SQLAlchemy 用户模型 |
| 新建 | `app/repositories/user_repository.py` | 用户数据访问层 |
| 重写 | `app/middleware/auth_middleware.py` | 使用数据库替代内存 |
| 修改 | `app/api/endpoints/auth.py` | 注入数据库依赖 |
| 修改 | `app/main.py` | 添加数据库初始化 |
| 修改 | `app/core/config.py` | 添加数据库配置 |
| 修改 | `app/models/user.py` | 导入 UserRole 枚举 |
| 修改 | `requirements.txt` | 添加数据库依赖 |

**部署命令**：
```bash
# 1. 安装依赖
pip install sqlalchemy==2.0.25 aiosqlite==0.19.0 alembic==1.13.1

# 2. 上传代码后重启服务
pkill -f 'uvicorn.*8001'
cd /var/www/rag/backend
nohup venv/bin/python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001 > /var/www/rag/logs/backend.log 2>&1 &
```

**验证结果**：
```
| 测试项 | 结果 |
|-------|------|
| 管理员登录 (admin/admin123) | OK |
| 普通用户登录 (user/user123) | OK |
| 新用户注册 (testuser) | OK |
| 新用户登录 | OK |
| 数据库文件创建 | OK |
```

**数据库位置**：
```
/var/www/rag/users.db (16KB)
```

**启动日志**：
```
2026-03-21 14:28:06 | INFO | 启动 Feng Shui AI RAG System v2.0.0
2026-03-21 14:28:06 | INFO | 数据库初始化完成: /var/www/rag/users.db
2026-03-21 14:28:06 | INFO | 默认用户初始化完成
```

**关键改进**：
1. 用户数据持久化，服务重启不丢失
2. API 接口完全兼容，前端无需修改
3. 支持平滑迁移到 PostgreSQL/MySQL
4. 使用 Repository 模式，代码结构更清晰

**详细文档**：`docs/AI_HANDOVER_V3.md`

---

## 问题排查 Checklist

当遇到构建或部署问题时，按以下顺序检查：

1. **本地构建**
   - [ ] `node -v` 检查 Node.js 版本
   - [ ] `npm ls tailwindcss` 检查关键依赖
   - [ ] 删除 `.next` 目录重试
   - [ ] 删除 `node_modules` 和 `package-lock.json` 重试

2. **服务器连接**
   - [ ] SSH 脚本路径是否正确
   - [ ] 服务器是否可达
   - [ ] 密码是否正确

3. **服务器构建**
   - [ ] 磁盘空间是否充足 (`df -h`)
   - [ ] 内存是否充足 (`free -h`)
   - [ ] 端口是否被占用

4. **Nginx 配置**
   - [ ] 配置文件语法是否正确 (`nginx -t`)
   - [ ] 路径是否正确
   - [ ] 是否重载配置 (`systemctl reload nginx`)

5. **前端 Hydration 问题**
   - [ ] 检查是否有服务端访问 `localStorage`/`window`
   - [ ] 检查 `suppressHydrationWarning` 是否添加
   - [ ] 检查 `useEffect` 中是否正确处理浏览器 API
   - [ ] 检查回调函数中的闭包问题

6. **流式响应问题**
   - [ ] 检查 Nginx 是否禁用缓冲 (`X-Accel-Buffering: no`)
   - [ ] 检查前端是否使用 `useRef` 解决闭包问题
   - [ ] 检查 SSE 数据格式是否正确

---

**最后更新**：2026-03-21
