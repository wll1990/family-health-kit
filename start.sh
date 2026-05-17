#!/bin/bash

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 创建日志目录
mkdir -p "$SCRIPT_DIR/logs"

# 清理超过7天的日志文件
echo "清理旧日志..."
find "$SCRIPT_DIR/logs" -name "*.log" -type f -mtime +7 -delete 2>/dev/null
echo "已删除7天前的日志文件"

# 停止现有服务
echo ""
echo "停止现有服务..."
if [ -f stop.sh ]; then
    bash stop.sh
fi

echo ""
echo "正在启动服务..."
echo ""

# 启动后端 (FastAPI on port 5000)
echo "启动后端服务 (FastAPI)..."
cd "$SCRIPT_DIR/fastapi_backend"

LOG_DATE=$(date +%Y%m%d)
LOG_TIME=$(date +%H%M%S)

# 直接写入带日期的日志文件
nohup python3 main.py > "$SCRIPT_DIR/logs/backend-$LOG_DATE.log" 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > "$SCRIPT_DIR/backend.pid"
echo "后端服务已启动 (PID: $BACKEND_PID, Port: 5000)"
echo "日志文件: logs/backend-$LOG_DATE.log"

# 等待后端启动
sleep 2

# 检查后端是否启动成功
if kill -0 $BACKEND_PID 2>/dev/null; then
    echo "✓ 后端服务启动成功"
else
    echo "✗ 后端服务启动失败，请查看日志"
fi

echo ""

# 启动前端 (Vue on port 3000)
echo "启动前端服务 (Vue)..."
cd "$SCRIPT_DIR/vue_frontend"

# 检查是否安装了依赖
if [ ! -d "node_modules" ]; then
    echo "安装前端依赖..."
    npm install
fi

# 前端日志
nohup npm run dev > "$SCRIPT_DIR/logs/frontend-$LOG_DATE.log" 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID > "$SCRIPT_DIR/frontend.pid"
echo "前端服务已启动 (PID: $FRONTEND_PID, Port: 3000)"

# 等待前端启动
sleep 3

# 检查前端是否启动成功
if kill -0 $FRONTEND_PID 2>/dev/null; then
    echo "✓ 前端服务启动成功"
else
    echo "✗ 前端服务启动失败"
fi

echo ""
echo "========================================"
echo "服务启动完成！"
echo "后端 API: http://localhost:5000"
echo "前端页面: http://localhost:3000"
echo "========================================"
echo ""
echo "日志文件:"
echo "  logs/backend-$LOG_DATE.log"
echo "  logs/frontend-$LOG_DATE.log"
echo ""
echo "查看实时日志:"
echo "  tail -f logs/backend-$LOG_DATE.log"
echo "  tail -f logs/frontend-$LOG_DATE.log"
echo ""
echo "停止服务:"
echo "  bash stop.sh"
echo ""
echo "日志保留策略:"
echo "  - 自动删除7天前的日志文件"
echo "  - 每天生成新的日志文件"