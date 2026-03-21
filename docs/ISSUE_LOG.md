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

## 待记录的问题

*（后续遇到的问题将在此记录）*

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

---

**最后更新**：2026-03-21
