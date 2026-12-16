# 已知坑（2026-12 景深 A/B 验证踩过）

| 现象 | 原因 | 处理 |
|---|---|---|
| `am start` 拉起编辑器后立刻关闭，日志 `untrusted real caller=com.android.shell` | master-x `e8272a540`（VULN-2026-0203）起校验调用方 | 加 `--es is_adb adb` |
| 第二个场景起编辑器拉不起来 | 上一个场景残留在编辑器任务栈里的相册页挡住入口 | `-f 0x10008000`（NEW_TASK + CLEAR_TASK）；不要用 `--activity-clear-task` |
| `su -c` 报 `Unknown id` | 设备是 AOSP su，语法 `su <uid> <命令>` | `dv.su()` 把命令写成脚本，`su 0 sh` 执行 |
| 清抠图缓存无效 | 编辑器用设备保护存储 | 路径是 `/data/user_de/0/com.miui.aod/files/segment` |
| 点击无效、点时间区域进了预览 | TalkBack 开着 | 关 TalkBack |
| `android layout` 输出乱码或解析失败 | Windows 上按系统代码页输出 | `dv.layout()` 先按 UTF-8、失败按 GBK 解码；空输出重试 |
| 整轮卡住几小时 | `android.exe` 子进程继承管道，`subprocess.run` 超时后仍阻塞 | `_run_capture`：输出写临时文件，超时 `taskkill /T /F` |
| 电脑端 logcat 流静默断开，后续全部等待超时 | adb 重连 | `LogStream` 15s 无输出自动重开 |
| 取消生成时点不到进度框 | AI 视频分割进程热的时候不发进度回调、3s 内直接完成 | 会话前杀 `com.xiaomi.aiservice:videoSegment`，等第一条 `mode=11` 再点取消 |
| 取消后有时少一次 VIDEO_CLOSE 写入 | AI 服务偶尔不回 `mode=12 pts=1000` | 外部竞态，两个包各采样 ≥10 次比比例（实测都是 8/10） |
| 一键清理后有时多一次 VIDEO_CLOSE | AI 服务偶尔补发取消回调 | 同上，改动前线上包也出现过 |
| 视频生成景深 AI 返回不支持（pts=6） | 素材无人物或带旋转元数据 | 用相机人物视频重新编码成真竖屏 |
| 选横版视频弹「暂不支持使用横版视频」 | ThemeManager 选择器限制 | 横屏场景改用横拍 LivePhoto |
| 会话 O 不走进入时抠图 | 模板里缓存了 subject、subject_mask | 临时改名，结束改回 |
| P1 因先后顺序误报 | 两个播放器首帧、后台线程回调、按钮刷新日志的先后随机 | 归一化见方法文档；BTN 行先后不同不影响写入 |
| 同名场景重复跑截图被覆盖 | 截图文件名不带序号 | 报告只给最后一次显示截图；需要每次截图时给场景名加后缀 |
| PowerShell 里 `\"` 转义失败，命令被拒 | PowerShell 不认 `\"` | 用单引号包外层，或把设备命令写进脚本推上去执行 |
| 两个包每次进编辑页都打印 `initTemplateView error` | 现有问题（loadCombineEditView 重复 addView） | 与改动无关，次数相同即可 |
| 报告读者看不懂 | 用了 B/C/会话字母、P1~P4 | 白话：改动前包/改动后包、测试场景编号 + 名字 + 操作、第几遍 |
