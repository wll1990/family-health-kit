#!/bin/bash

# 停止所有相关进程
echo "正在停止服务..."

# 停止后端服务
if [ -f backend.pid ]; then
    BACKEND_PID=$(cat backend.pid)
    if kill -0 $BACKEND_PID 2>/dev/null; then
        kill $BACKEND_PID
        echo "后端服务已停止 (PID: $BACKEND_PID)"
    fi
    rm backend.pid
fi

# 停止占用5000端口的进程
BACKEND_PORT_PID=$(lsof -ti:5000)
if [ -n "$BACKEND_PORT_PID" ]; then
    kill $BACKEND_PORT_PID 2>/dev/null
    echo "端口5000已释放"
fi

# 停止占用3000端口的进程
FRONTEND_PORT_PID=$(lsof -ti:3000)
if [ -n "$FRONTEND_PORT_PID" ]; then
    kill $FRONTEND_PORT_PID 2>/dev/null
    echo "端口3000已释放"
fi

# 杀死任何残留的 python / node 进程
ps aux | grep -E "(python.*main.py|node.*vite)" | grep -v grep | awk '{print $2}' | xargs kill -9 2>/dev/null

echo "所有服务已停止"