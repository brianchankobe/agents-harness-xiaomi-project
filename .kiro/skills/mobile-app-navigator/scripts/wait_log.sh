#!/bin/bash
# wait_log.sh — 轮询 logcat 等待关键日志出现（代替 sleep）
# 用法: ./wait_log.sh <grep_pattern> [timeout_sec]
# 示例: ./wait_log.sh "loadTemplate.*CommonConfig" 10

PATTERN="$1"
TIMEOUT="${2:-10}"
if [ -z "$PATTERN" ]; then echo "用法: $0 <pattern> [timeout]"; exit 1; fi

START=$(date +%s)
while true; do
  if adb logcat -d 2>/dev/null | grep -q "$PATTERN"; then
    echo "ready: matched '$PATTERN'"
    exit 0
  fi
  NOW=$(date +%s)
  if [ $((NOW - START)) -ge $TIMEOUT ]; then
    echo "timeout: $TIMEOUT s, pattern '$PATTERN' not found"
    exit 1
  fi
  sleep 0.5
done
