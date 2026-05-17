#!/bin/bash

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "========================================"
echo "          重启所有服务"
echo "========================================"
echo ""

# 执行停止脚本
echo "停止现有服务..."
if [ -f "$SCRIPT_DIR/stop.sh" ]; then
    bash "$SCRIPT_DIR/stop.sh"
fi

echo ""
echo "========================================"
echo ""

# 等待一下确保进程已完全停止
sleep 2

# 执行启动脚本
if [ -f "$SCRIPT_DIR/start.sh" ]; then
    bash "$SCRIPT_DIR/start.sh"
fi