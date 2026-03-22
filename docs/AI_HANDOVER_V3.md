# AI 对接文档 V3 - 认证系统数据库改造

> 文档版本：V3.1
> 更新时间：2026-03-21
> 改造内容：**用户认证系统从内存存储迁移到 SQLite 数据库**

---

## 零、服务器连接与操作指南

### 0.1 服务器基本信息

| 项目 | 值 |
|------|-----|
| 域名 | https://www.masyun.site |
| 公网 IP | 42.193.116.137 |
| 操作系统 | Linux Ubuntu |
| 内存 | 2GB |
| CPU | 2核 |
| 用户名 | ubuntu |
| 密码 | 22524368041HHbbjj!! |

### 0.2 SSH 连接方式

#### 方式一：直接 SSH 连接

```bash
ssh ubuntu@42.193.116.137
# 密码：22524368041HHbbjj!!
```

#### 方式二：使用 Python 脚本执行远程命令

项目提供了 SSH 脚本，可以在本地直接执行远程命令：

```bash
# 脚本路径
E:/工作区/masyun-homepage/scripts/ssh_exec.py

# 使用方法
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "你的命令"

# 示例
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "ls -la /var/www/rag/"
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "tail -50 /var/www/rag/logs/backend.log"
```

#### 方式三：使用 paramiko 上传文件

```python
import paramiko

HOST = "42.193.116.137"
USER = "ubuntu"
PASSWORD = "22524368041HHbbjj!!"
REMOTE_PATH = "/var/www/rag/backend"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASSWORD)
sftp = ssh.open_sftp()

# 上传文件
sftp.put("本地文件路径", f"{REMOTE_PATH}/远程文件路径")

sftp.close()
ssh.close()
```

### 0.3 服务器目录结构

| 项目 | 路径 |
|------|------|
| 项目根目录 | `/var/www/rag/` |
| 后端代码 | `/var/www/rag/backend/` |
| 前端代码 | `/var/www/rag/frontend-new/` |
| 知识库 | `/var/www/rag/knowledge_base/` |
| 向量数据库 | `/var/www/rag/chroma_db/` |
| 用户数据库 | `/var/www/rag/users.db` |
| 日志目录 | `/var/www/rag/logs/` |
| Python 虚拟环境 | `/var/www/rag/backend/venv/` |

### 0.4 常用服务管理命令

```bash
# 查看后端服务状态
ps aux | grep 8001

# 重启后端服务
pkill -f 'uvicorn.*8001'
cd /var/www/rag/backend
nohup venv/bin/python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001 > /var/www/rag/logs/backend.log 2>&1 &

# 查看后端日志
tail -100 /var/www/rag/logs/backend.log

# 实时查看日志
tail -f /var/www/rag/logs/backend.log

# 检查端口占用
lsof -i :8001

# 强制释放端口
fuser -k 8001/tcp

# 检查服务健康
curl -s http://127.0.0.1:8001/health

# 重载 Nginx
sudo nginx -s reload
```

### 0.5 常用操作速查

```bash
# 安装 Python 依赖
cd /var/www/rag/backend
source venv/bin/activate
pip install -r requirements.txt

# 查看数据库内容
sqlite3 /var/www/rag/users.db 'SELECT * FROM users;'

# 查看磁盘空间
df -h

# 查看内存使用
free -h

# 查看文件大小
du -sh /var/www/rag/*
```

---

## 一、改造背景

### 1.1 原有问题

原认证系统使用内存字典存储用户数据：

```python
# auth_middleware.py
_fake_users_db: dict = {}  # 服务重启后数据丢失
```

**问题**：
- 服务重启后所有用户数据丢失
- 新注册的用户无法持久保存
- 无法支持大规模用户管理

### 1.2 改造目标

- 用户数据持久化存储
- 服务重启不丢失用户
- 保持 API 接口不变，前端无需修改
- 支持平滑迁移到 PostgreSQL/MySQL

---

## 二、技术方案

### 2.1 技术选型

| 组件 | 技术 | 说明 |
|------|------|------|
| ORM | SQLAlchemy 2.0 | 异步支持，成熟稳定 |
| 数据库 | SQLite + aiosqlite | 轻量级，无需额外服务 |
| 迁移工具 | Alembic | 数据库版本管理 |

### 2.2 架构设计

```
API 层 (auth.py)
    ↓ 依赖注入
中间件层 (auth_middleware.py)
    ↓ 调用
仓库层 (user_repository.py)
    ↓ 操作
数据库层 (database.py + db_user.py)
    ↓ 存储
SQLite (users.db)
```

---

## 三、文件改动清单

### 3.1 新建文件

| 文件 | 说明 |
|------|------|
| `app/core/database.py` | 数据库连接配置 |
| `app/models/db_user.py` | SQLAlchemy 用户模型 |
| `app/repositories/__init__.py` | 仓库模块初始化 |
| `app/repositories/user_repository.py` | 用户数据访问层 |

### 3.2 修改文件

| 文件 | 改动说明 |
|------|----------|
| `requirements.txt` | 添加 sqlalchemy, aiosqlite, alembic |
| `app/middleware/auth_middleware.py` | 使用数据库替代内存存储 |
| `app/api/endpoints/auth.py` | 注入数据库依赖 |
| `app/main.py` | 添加数据库初始化和默认用户创建 |
| `app/core/config.py` | 添加数据库配置项 |
| `app/models/user.py` | 从 db_user 导入 UserRole 枚举 |

---

## 四、核心代码

### 4.1 数据库配置 (database.py)

```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}/users.db"

engine = create_async_engine(DATABASE_URL, echo=settings.DEBUG)
async_session = async_sessionmaker(engine, class_=AsyncSession)

async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

### 4.2 用户模型 (db_user.py)

```python
class UserDB(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(100))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime)
```

### 4.3 用户仓库 (user_repository.py)

```python
class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_username(self, username: str) -> Optional[UserInDB]:
        result = await self.db.execute(
            select(UserDB).where(UserDB.username == username)
        )
        user = result.scalar_one_or_none()
        return self._to_pydantic(user) if user else None

    async def create(self, user: UserInDB) -> UserInDB:
        db_user = UserDB(...)
        self.db.add(db_user)
        await self.db.commit()
        return user
```

### 4.4 认证中间件改动

```python
# 旧代码
async def get_current_user(credentials):
    user = get_user_by_id(user_id)  # 从内存获取

# 新代码
async def get_current_user(
    credentials,
    db: AsyncSession = Depends(get_db)  # 注入数据库
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)  # 从数据库获取
```

---

## 五、部署步骤

### 5.1 安装依赖

```bash
cd /var/www/rag/backend
source venv/bin/activate
pip install sqlalchemy==2.0.25 aiosqlite==0.19.0 alembic==1.13.1
```

### 5.2 上传代码

上传以下文件到服务器：
- `app/core/database.py`
- `app/models/db_user.py`
- `app/repositories/__init__.py`
- `app/repositories/user_repository.py`
- `app/middleware/auth_middleware.py`
- `app/api/endpoints/auth.py`
- `app/main.py`
- `app/core/config.py`
- `app/models/user.py`
- `requirements.txt`

### 5.3 重启服务

```bash
# 杀掉旧进程
pkill -f 'uvicorn.*8001'

# 启动新服务
cd /var/www/rag/backend
nohup venv/bin/python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001 > /var/www/rag/logs/backend.log 2>&1 &
```

### 5.4 验证部署

```bash
# 检查日志
tail -20 /var/www/rag/logs/backend.log

# 应看到：
# 数据库初始化完成: /var/www/rag/users.db
# 默认用户初始化完成

# 测试登录
curl -X POST http://127.0.0.1:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

---

## 六、数据库信息

### 6.1 数据库文件

| 项目 | 值 |
|------|-----|
| 路径 | `/var/www/rag/users.db` |
| 大小 | ~16KB |
| 类型 | SQLite 3 |

### 6.2 表结构

```sql
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100),
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL,  -- ADMIN, USER, GUEST
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL,
    last_login DATETIME
);

CREATE INDEX ix_users_username ON users(username);
```

### 6.3 默认用户

| 用户名 | 密码 | 角色 | 说明 |
|--------|------|------|------|
| admin | admin123 | ADMIN | 管理员账户 |
| user | user123 | USER | 普通用户账户 |

---

## 七、测试验证

### 7.1 测试结果 (2026-03-21)

| 测试项 | 结果 |
|-------|------|
| 管理员登录 | ✅ 成功 |
| 普通用户登录 | ✅ 成功 |
| 新用户注册 | ✅ 成功 |
| 新用户登录 | ✅ 成功 |
| 数据库持久化 | ✅ 确认 |
| 服务重启后用户保留 | ✅ 确认 |

### 7.2 数据库验证

```bash
sqlite3 /var/www/rag/users.db 'SELECT id, username, role FROM users;'

# 输出：
# dc85f54b-02e3-4eea-a4e2-189646a9cd1f|admin|ADMIN
# 779dafc8-62bb-44e8-a367-e51e40d17a61|user|USER
# 1f1905a2-44b0-4a84-9fa9-260ae168ee33|testuser|USER
```

---

## 八、API 接口（无变化）

认证系统改造保持了 API 接口的完全兼容，前端无需任何修改：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/auth/login` | POST | 登录 |
| `/api/auth/register` | POST | 注册 |
| `/api/auth/refresh` | POST | 刷新 Token |
| `/api/auth/logout` | POST | 登出 |

---

## 九、未来扩展

### 9.1 迁移到 PostgreSQL

只需修改 `DATABASE_URL` 配置：

```python
# config.py
DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost/rag_db"
```

### 9.2 添加功能

- 密码重置
- 邮箱验证
- 用户管理 API（管理员）
- 登录日志

---

## 十、注意事项

1. **API Key 安全**：生产环境请更换所有 API Key
2. **数据库备份**：定期备份 `users.db` 文件
3. **密码策略**：可添加密码复杂度验证
4. **Token 刷新**：当前 JWT 无状态，可添加黑名单机制

---

## 十一、相关文档

| 文档 | 路径 |
|------|------|
| 交接文档 V2 | `docs/AI_HANDOVER_V2.md` |
| 问题日志 | `docs/ISSUE_LOG.md` |
| 优化报告 | `docs/P1_P2_OPTIMIZATION_REPORT.md` |

---

**改造完成时间**：2026-03-21 14:35

---

## 附录 A：完整工作流程

### A.1 本地开发流程

```
1. 修改代码
   ↓
2. 本地测试
   cd E:/工作区/rag_system/rag_system_pro/backend
   python -m py_compile app/xxx.py          # 语法检查
   python -c "from app.main import app"     # 导入测试
   ↓
3. 更新依赖（如有）
   编辑 requirements.txt
   ↓
4. 上传到服务器（见 A.2）
```

### A.2 代码部署流程

#### 方式一：使用上传脚本

```bash
# 1. 创建上传脚本 (deploy_auth.py)
# 2. 执行上传
cd E:/工作区/rag_system/rag_system_pro
python deploy_auth.py
```

#### 方式二：使用 SSH 脚本逐个上传

```bash
# 创建目录
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "mkdir -p /var/www/rag/backend/app/repositories"

# 上传单个文件需要用 scp 或 paramiko 脚本
```

#### 方式三：使用 Git（推荐用于大改动）

```bash
# 本地提交
git add .
git commit -m "描述"
git push

# 服务器拉取
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "cd /var/www/rag && git pull"
```

### A.3 服务重启流程

```bash
# 完整重启流程
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "pkill -f 'uvicorn.*8001'"

# 等待进程结束
sleep 2

# 启动新服务
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "cd /var/www/rag/backend && nohup venv/bin/python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001 > /var/www/rag/logs/backend.log 2>&1 &"

# 等待启动
sleep 3

# 验证
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "curl -s http://127.0.0.1:8001/health"
```

### A.4 认证系统改造完整流程（本次操作）

```
Step 1: 分析现有代码
├── 读取 auth_middleware.py（内存存储）
├── 读取 auth.py（API 端点）
├── 读取 user.py（用户模型）
└── 读取 config.py（配置）

Step 2: 设计改造方案
├── 选择 SQLite + SQLAlchemy
├── 设计 Repository 模式
└── 规划文件结构

Step 3: 本地开发
├── 新建 database.py
├── 新建 db_user.py
├── 新建 user_repository.py
├── 重写 auth_middleware.py
├── 修改 auth.py
├── 修改 main.py
├── 修改 config.py
├── 修改 user.py
└── 更新 requirements.txt

Step 4: 本地验证
└── python -m py_compile app/**/*.py  ✅

Step 5: 服务器部署
├── 安装新依赖
│   pip install sqlalchemy aiosqlite alembic
├── 上传代码文件（10个文件）
└── 重启服务

Step 6: 服务器验证
├── 检查日志：数据库初始化完成 ✅
├── 测试管理员登录 ✅
├── 测试普通用户登录 ✅
├── 测试新用户注册 ✅
├── 测试新用户登录 ✅
└── 检查数据库文件 ✅

Step 7: 更新文档
├── 创建 AI_HANDOVER_V3.md
└── 更新 ISSUE_LOG.md
```

### A.5 问题排查流程

```
问题发生
    ↓
1. 查看日志
   tail -100 /var/www/rag/logs/backend.log
    ↓
2. 检查进程
   ps aux | grep 8001
    ↓
3. 检查端口
   lsof -i :8001
    ↓
4. 检查健康
   curl http://127.0.0.1:8001/health
    ↓
5. 检查数据库
   sqlite3 /var/www/rag/users.db '.tables'
    ↓
6. 重启服务
   pkill -f 'uvicorn.*8001' && 重启命令
```

### A.6 日常维护命令速查表

| 场景 | 命令 |
|------|------|
| 查看服务状态 | `ps aux \| grep 8001` |
| 查看日志 | `tail -50 /var/www/rag/logs/backend.log` |
| 重启服务 | `pkill -f 'uvicorn.*8001' && 启动命令` |
| 检查健康 | `curl http://127.0.0.1:8001/health` |
| 查看用户 | `sqlite3 /var/www/rag/users.db 'SELECT * FROM users;'` |
| 安装依赖 | `pip install -r requirements.txt` |
| 查看磁盘 | `df -h` |
| 查看内存 | `free -h` |

---

## 附录 B：SSH 脚本源码

### B.1 ssh_exec.py

```python
"""
SSH 远程命令执行脚本
路径: E:/工作区/masyun-homepage/scripts/ssh_exec.py
"""
import sys
import paramiko

HOST = "42.193.116.137"
USER = "ubuntu"
PASSWORD = "22524368041HHbbjj!!"

def execute_command(command: str) -> str:
    """执行远程命令并返回结果"""
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        ssh.connect(HOST, username=USER, password=PASSWORD, timeout=30)
        stdin, stdout, stderr = ssh.exec_command(command)

        output = stdout.read().decode('utf-8', errors='replace')
        error = stderr.read().decode('utf-8', errors='replace')

        if error and not output:
            return error
        return output

    except Exception as e:
        return f"Error: {str(e)}"
    finally:
        ssh.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ssh_exec.py \"command\"")
        sys.exit(1)

    result = execute_command(sys.argv[1])
    print(result)
```

### B.2 文件上传脚本模板

```python
"""
文件上传脚本模板
"""
import paramiko
import os

HOST = "42.193.116.137"
USER = "ubuntu"
PASSWORD = "22524368041HHbbjj!!"
REMOTE_BASE = "/var/www/rag/backend"
LOCAL_BASE = r"E:\工作区\rag_system\rag_system_pro\backend"

FILES_TO_UPLOAD = [
    ("app/core/database.py", "app/core/database.py"),
    # 添加更多文件...
]

def upload_files():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD)
    sftp = ssh.open_sftp()

    for local_rel, remote_rel in FILES_TO_UPLOAD:
        local_path = os.path.join(LOCAL_BASE, local_rel)
        remote_path = f"{REMOTE_BASE}/{remote_rel}"
        sftp.put(local_path, remote_path)
        print(f"[OK] {remote_rel}")

    sftp.close()
    ssh.close()

if __name__ == "__main__":
    upload_files()
```

---

## 附录 C：API Key 信息

| 服务 | Key | 用途 |
|------|-----|------|
| DeepSeek | `sk-37ae29e426bb4b50af0e55b83d0f2034` | LLM 生成 |
| 智谱 AI | `df00af891f6a44e982a2d15e09a289c0.mRYzJooUP4fagCgL` | 文本嵌入 |
| Gitee Token | `0499a541de0dd3925a6012849589df61` | Git 仓库访问 |

> ⚠️ **生产环境请更换所有 API Key！**
