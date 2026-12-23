# 已知坑（2026-12 景深 A/B 验证踩过）

| 现象 | 原因 | 处理 |
|---|---|---|
| `am start` 拉起编辑器后立刻关闭，日志 `untrusted real caller=com.android.shell` | master-x `e8272a540`（VULN-2026-0203）起校验调用方 | 加 `--es is_adb adb` |
| 第二个场景起编辑器拉不起来 | 上一个场景残留在编辑器任务栈里的相册页挡住入口 | `-f 0x10008000`（NEW_TASK + CLEAR_TASK）；不要用 `--activity-clear-task`。拉起系统个性化同理，否则会回到上次停留的壁纸页 |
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
| 一轮跑到一半卡住几小时，之后整轮日志都没了 | 电脑屏幕熄灭后进入现代待机（系统事件 Kernel-Power 506/507），脚本被冻结；设备 logcat 继续写，`-r 16384 -n 30` 轮转把这轮早期日志挤掉 | 用整链工作目录里的 `run_round.ps1`：开头 `SetThreadExecutionState(0x80000003)` 保持电脑和屏幕唤醒；每个场景单独起进程、超时（默认 420s）就杀进程树继续；卡住的轮次作废重跑 |
| 锁屏长按后截图看不到「自定义锁屏」按钮，误以为锁屏拦截了 adb 输入 | 按钮约 0.6s 出现、约 3s 后消失，截早或截晚都看不到；开着「指针位置」时顶部栏显示的是最后一次触摸，看不出注入是否生效 | 锁屏上的 adb input 是生效的（不需要「USB 调试（安全设置）」）。长按后 0.3s 直接按坐标点按钮；要确认就录屏（`screenrecord`）按帧看，别靠单张截图下结论 |
| 场景名写「有人物的图」，用户问哪来的人 | AS1 是「柔光」SoftLight01 的复制件，没有人物；相册选图走 AI 抠图，和预置分组走蒙版结果不同 | 素材描述写清来源和抠图方式；需要人物时用真人像照片 |
| 按无障碍属性判断景深按钮置灰，结论不对 | pandora 景深按钮亮着、选中时无障碍树里也只有 FOCUSABLE；效果按钮置灰时反而有 CLICKABLE | 有没有按钮看 `kg_function_button_hierarchy` 在不在；置灰看截图和 BTN（`updateHierarchyButton`）日志 |
| 设置壁纸页点壁纸，有时不弹「将壁纸用于」 | `CommonDialogActivity`：画报开着、壁纸类型或三方壁纸要求时直接以「锁屏和桌面」进入 | 两种都处理（GL4 已处理）；看日志 `showDialog: … result=` |
| 设备日志标记里的中文变成 `????` | Windows 上 adb 传参编码 | `dv.mark` 只写 ASCII；楼层名、壁纸名写进 steps.json |
| klee 上看不到临时加的 `Log.d` | 国际版默认按 tag 过滤 D 级日志 | `setprop log.tag.<TAG> D`（重启后失效） |
| 国际版编辑中按 Home 后回不到编辑页 | klee 编辑器退到后台就结束 | 「编辑到一半去开画报」这类场景走不到，不测（用户决定） |
| 国内画报模板进编辑页后，等「壁纸」按钮超时 | 画报模板底部整排按钮都不显示（「轮播时暂不支持编辑壁纸效果」） | `Run.custom("kg_btn_editor_cancel")` 改等取消按钮（GL1、GL2 已改） |
| 对照组结论对不上，按钮日志文字也不同 | 画报关那组是在另一个包上跑的（脚本试跑时装的是正式包） | 对照组和实验组必须同一个包；跑前 `md5sum` 核对，试跑结果不作对照 |
| 链 A 默认动画下抓不到（手机上返回后截图 ~120ms 就 complete、daemon 被 cancel，destroy 晚 ~0.4s） | 默认动画面板拉长了 destroy 延迟 | `repro.py run A --anim-off`（临时关窗口/过渡动画，脚本 finally 恢复；需先征得用户同意） |
| dumpheap 出来 `mDestroyed=False`，没有泄漏 | `am dumpheap` 冻住主线程，onDestroy 还没跑到就抓了快照 | 返回后等 destroy 完成再 dump：链 C 用 `--wait 0.50`（默认），链 A 关动画后 `--wait 0.15` 足够 |
| dumpheap 抓不到 com.miui.aod 的 EditorActivity | EditorActivity 在 `com.miui.aod:keyguardeditor` 进程，不是主进程 | 进程名写 `com.miui.aod:keyguardeditor`；`repro.py` 已内置 |
| `am dumpheap` 报权限错误 | user 包需要 root | `adb root`（`ro.debuggable=1`）或用设备 su；`repro.py` 会先尝试 adb root |
| 设备 `/data/local/tmp` 堆满 50MB 级 hprof | 每次 dumpheap 40~60MB | `repro.py` pull 后自动 `rm` 远端临时文件；手抓时自己清理 |
