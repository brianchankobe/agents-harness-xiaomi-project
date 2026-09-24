---
name: limit-cpu-cores
description: 小米设备流畅度测试前降算力：将所有 CPU 核最高频降到 70%（降 30%）。用于流畅度/性能测试预置条件、需要限制 CPU 频率、降低算力、执行 limit_cores.sh 时。
---

# limit-cpu-cores

把 `scripts/limit_cores.sh` 推到设备并以 root 执行，所有核最高频降 30%。

## 步骤

1. 取设备序列号（多设备时必须 `-s`）：`adb devices`
2. 推送并授权：
```bash
adb -s <serial> push scripts/limit_cores.sh /data/local/tmp
adb -s <serial> shell chmod +x /data/local/tmp/limit_cores.sh
```
3. 执行：
```bash
adb -s <serial> shell 'su -c "sh /data/local/tmp/limit_cores.sh"'
```

## 验证

输出每核 `new max freq` ≈ 原最高频 × 70% 即成功。失败时检查 root（`adb shell su -c id`）。

## 注意

- **重启失效**，重启后需重新执行。
- 脚本路径固定 `/data/local/tmp/limit_cores.sh`，重复执行可跳过第 2 步。
