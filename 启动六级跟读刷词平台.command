#!/bin/bash
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

PORT=8765
URL="http://127.0.0.1:${PORT}"

if curl -fsS "${URL}/api/health" >/dev/null 2>&1; then
  echo "CET6-WordFlow 已在运行: ${URL}"
  open "${URL}"
  exit 0
fi

echo "正在启动 CET6-WordFlow 跟读刷词平台 (${URL})..."
.venv/bin/python server.py --port "${PORT}" > work/server.log 2>&1 &
SERVER_PID=$!

for i in $(seq 1 30); do
  if curl -fsS "${URL}/api/health" >/dev/null 2>&1; then
    open "${URL}"
    echo "服务已启动 (PID=${SERVER_PID})，浏览器已打开 ${URL}"
    echo "保持此窗口开启即可持续使用；按 Ctrl+C 可停止服务。"
    wait "${SERVER_PID}"
    exit 0
  fi
  sleep 0.25
done

echo "启动超时，请查看 work/server.log"
cat work/server.log
exit 1
