#!/bin/bash
# tap_by_label.sh — 通过 text 或 content-desc 定位元素并点击
# 用法: ./tap_by_label.sh <text_or_label>

LABEL="$1"
if [ -z "$LABEL" ]; then echo "用法: $0 <label>"; exit 1; fi

# dump 到设备文件再读（/dev/tty 在 macOS 管道中会丢数据）
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
XML=$(adb shell cat /sdcard/ui.xml 2>/dev/null)

# 先搜 content-desc，再搜 text
MATCH=$(echo "$XML" | tr '>' '\n' | grep "content-desc=\"${LABEL}\"" | grep -o 'bounds="\[[0-9]*,[0-9]*\]\[[0-9]*,[0-9]*\]"' | head -1)
if [ -z "$MATCH" ]; then
  MATCH=$(echo "$XML" | tr '>' '\n' | grep "text=\"${LABEL}\"" | grep -o 'bounds="\[[0-9]*,[0-9]*\]\[[0-9]*,[0-9]*\]"' | head -1)
fi
if [ -z "$MATCH" ]; then
  echo "not_found: $LABEL"
  exit 1
fi

BOUNDS=$(echo "$MATCH" | sed 's/bounds="//;s/"//;s/\[//g;s/\]/ /g' | tr ',' ' ')
read -r X1 Y1 X2 Y2 <<< "$BOUNDS"
CX=$(( (X1 + X2) / 2 ))
CY=$(( (Y1 + Y2) / 2 ))
echo "tap ($CX,$CY) ← $LABEL"
adb shell input tap $CX $CY
