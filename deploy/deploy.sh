#!/bin/bash
#
# RAG 系统部署脚本
# 用法: ./deploy.sh [command]
#
# 命令:
#   install    - 首次安装
#   update     - 更新代码
#   start      - 启动服务
#   stop       - 停止服务
#   restart    - 重启服务
#   status     - 查看状态
#   logs       - 查看日志
#   build      - 构建前端
#

set -e

# ==================== 配置 ====================
DEPLOY_DIR="/var/www/rag"
BACKEND_DIR="${DEPLOY_DIR}/backend"
FRONTEND_DIR="${DEPLOY_DIR}/frontend"
STATIC_DIR="${DEPLOY_DIR}/static"
LOG_DIR="${DEPLOY_DIR}/logs"

SERVICE_NAME="rag-api"
GIT_REPO=""  # Git 仓库地址（可选）

# ==================== 颜色输出 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# ==================== 检查 root ====================
check_root() {
    if [[ $EUID -ne 0 ]]; then
        log_error "此脚本需要 root 权限"
        exit 1
    fi
}

# ==================== 安装依赖 ====================
install_dependencies() {
    log_info "安装系统依赖..."

    apt-get update
    apt-get install -y \
        python3.10 \
        python3.10-venv \
        python3-pip \
        nodejs \
        npm \
        nginx \
        redis-server \
        git \
        curl

    log_success "系统依赖安装完成"
}

# ==================== 创建目录 ====================
create_directories() {
    log_info "创建目录结构..."

    mkdir -p ${BACKEND_DIR}
    mkdir -p ${FRONTEND_DIR}
    mkdir -p ${STATIC_DIR}
    mkdir -p ${LOG_DIR}
    mkdir -p ${DEPLOY_DIR}/chroma_db
    mkdir -p ${DEPLOY_DIR}/uploads
    mkdir -p ${DEPLOY_DIR}/knowledge_base

    log_success "目录创建完成"
}

# ==================== 安装后端 ====================
install_backend() {
    log_info "安装后端依赖..."

    cd ${BACKEND_DIR}

    # 创建虚拟环境
    if [[ ! -d "venv" ]]; then
        python3.10 -m venv venv
    fi

    # 激活并安装依赖
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt

    deactivate

    log_success "后端依赖安装完成"
}

# ==================== 构建前端 ====================
build_frontend() {
    log_info "构建前端..."

    cd ${FRONTEND_DIR}

    # 安装依赖
    npm install

    # 构建
    npm run build

    # 复制静态文件
    cp -r dist/* ${STATIC_DIR}/

    log_success "前端构建完成"
}

# ==================== 配置 Systemd ====================
setup_systemd() {
    log_info "配置 Systemd 服务..."

    # 复制服务文件
    cp ${DEPLOY_DIR}/deploy/rag-api.service /etc/systemd/system/

    # 重载并启用
    systemctl daemon-reload
    systemctl enable ${SERVICE_NAME}

    log_success "Systemd 配置完成"
}

# ==================== 配置 Nginx ====================
setup_nginx() {
    log_info "配置 Nginx..."

    # 复制配置
    cp ${DEPLOY_DIR}/deploy/nginx.conf /etc/nginx/sites-available/rag

    # 创建软链接
    if [[ ! -L "/etc/nginx/sites-enabled/rag" ]]; then
        ln -s /etc/nginx/sites-available/rag /etc/nginx/sites-enabled/
    fi

    # 测试配置
    nginx -t

    # 重载 Nginx
    systemctl reload nginx

    log_success "Nginx 配置完成"
}

# ==================== 配置 Redis ====================
setup_redis() {
    log_info "配置 Redis..."

    # 确保 Redis 运行
    systemctl start redis-server
    systemctl enable redis-server

    log_success "Redis 配置完成"
}

# ==================== 创建环境文件 ====================
create_env_file() {
    log_info "创建环境配置..."

    ENV_FILE="${BACKEND_DIR}/.env"

    if [[ ! -f ${ENV_FILE} ]]; then
        cat > ${ENV_FILE} << EOF
# DeepSeek API
DEEPSEEK_API_KEY=your-api-key-here
DEEPSEEK_API_BASE=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# 嵌入模型路径
EMBEDDING_MODEL_PATH=/var/www/rag/models/bge-m3

# 项目路径
KNOWLEDGE_BASE_PATH=/var/www/rag/knowledge_base
VECTOR_DB_PATH=/var/www/rag/chroma_db
UPLOAD_DIR=/var/www/rag/uploads
LOG_DIR=/var/www/rag/logs

# JWT 密钥（请修改为随机字符串）
JWT_SECRET_KEY=$(openssl rand -hex 32)

# Redis
REDIS_ENABLED=true
REDIS_HOST=localhost
REDIS_PORT=6379

# CORS（修改为你的域名）
CORS_ORIGINS=["https://your-domain.com"]
EOF

        log_warning "请编辑 ${ENV_FILE} 配置 API 密钥等敏感信息"
    else
        log_info "环境文件已存在，跳过"
    fi
}

# ==================== 启动服务 ====================
start_service() {
    log_info "启动服务..."
    systemctl start ${SERVICE_NAME}
    log_success "服务已启动"
}

# ==================== 停止服务 ====================
stop_service() {
    log_info "停止服务..."
    systemctl stop ${SERVICE_NAME}
    log_success "服务已停止"
}

# ==================== 重启服务 ====================
restart_service() {
    log_info "重启服务..."
    systemctl restart ${SERVICE_NAME}
    log_success "服务已重启"
}

# ==================== 查看状态 ====================
check_status() {
    systemctl status ${SERVICE_NAME} --no-pager
    echo ""
    echo "=== 最近日志 ==="
    journalctl -u ${SERVICE_NAME} -n 20 --no-pager
}

# ==================== 查看日志 ====================
view_logs() {
    journalctl -u ${SERVICE_NAME} -f
}

# ==================== 首次安装 ====================
full_install() {
    check_root

    log_info "开始安装 RAG 系统..."

    install_dependencies
    create_directories
    install_backend
    build_frontend
    create_env_file
    setup_redis
    setup_systemd
    setup_nginx

    log_success "安装完成！"
    echo ""
    echo "接下来请："
    echo "1. 编辑 ${BACKEND_DIR}/.env 配置 API 密钥"
    echo "2. 将 BGE-M3 模型放到 /var/www/rag/models/bge-m3"
    echo "3. 将知识库文档放到 /var/www/rag/knowledge_base"
    echo "4. 运行 ./deploy.sh start 启动服务"
    echo "5. 访问 https://your-domain.com/rag"
}

# ==================== 更新部署 ====================
update_deployment() {
    check_root

    log_info "更新部署..."

    # 拉取最新代码（如果使用 Git）
    if [[ -n ${GIT_REPO} ]]; then
        cd ${DEPLOY_DIR}
        git pull
    fi

    # 更新后端
    install_backend

    # 重新构建前端
    build_frontend

    # 重启服务
    restart_service

    log_success "更新完成"
}

# ==================== 主入口 ====================
case "${1:-}" in
    install)
        full_install
        ;;
    update)
        update_deployment
        ;;
    start)
        check_root
        start_service
        ;;
    stop)
        check_root
        stop_service
        ;;
    restart)
        check_root
        restart_service
        ;;
    status)
        check_status
        ;;
    logs)
        view_logs
        ;;
    build)
        build_frontend
        ;;
    *)
        echo "用法: $0 {install|update|start|stop|restart|status|logs|build}"
        exit 1
        ;;
esac
