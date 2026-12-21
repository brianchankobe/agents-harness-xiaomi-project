# 地图：锁屏编辑器景深场景

场景包：`scripts/ab_replay/scenarios.py`（函数 `s_<ID>`，命中断言 `ASSERTS[ID]`，C 侧 dispatch 断言 `C_ASSERTS[ID]`）。
「原 :行号」指切片 C 改动前（`dfc148a9b`）`hierarchyStatus` 写入点的行号，28 处清单见 slice-c 工作目录 `root-cause.md`。

## 场景表

| ID | 报告名 | 操作 | 覆盖写入点 | 关键断言（token 子序列） | 设备 | 素材 |
|---|---|---|---|---|---|---|
| A | 场景01 静态图换壁纸 | 进入当前模板 → 有主体图 ×2 → 无主体图 → 预置 mask 图 | :225、:255、:238、:1425 | `CB doGlass=true → HIER true → W 1 → O40`；`HIER false → W 0`；`SEL mattingMode=2 → W 1` | 国内版 | AS1、AS2、柔光第 1 张 |
| B | 场景02 视频生成景深 | 选竖屏人物视频，等 4 次首帧，点景深等生成成功 | :1357、:871、:3654 | `SEL type=video videoType=0 → W 0 → W 6`；`PRODUCED → W 5` | 有 enable_video_depth | AS3 |
| C | 场景03 生成时点取消 | 选 AS3，点景深，进度框出现后点取消 | :3575 | `PSTART → PROD mode=12 code=0 pts=1000 → W 6` | 同上 | AS3 |
| C2 | 场景03b 生成到一半点取消 | 同 C，进度 ≥20% 再取消 | :3575 | `PSTART` | 同上 | AS3 |
| D | 场景04 生成时一键清理 | 点景深 0.8s 后进最近任务点「清理任务」，最多重试 3 次 | :3530、:3575 | `PSTART → DISC → INTR → W 6` | 同上 | AS3 |
| E | 场景05 人像动态照片 | 选人物 LivePhoto（自动尝试视频景深，AI 不支持）→ 切静态 → 切动态 | :871、:3575、:2646、:986、:921 | `SEL videoType=2 → W 6 → PROD pts=6 → W 6 → W 0`；`W 1 → REC clearAllRecord` | 国内版 | AS5a |
| F | 场景06 横拍动态照片 | 选横拍 LivePhoto，等 4 次首帧 | :1935 | `FF → CHK is horizontal video → W 0` | 国内版 | AS5b |
| G | 场景07 无主体动态照片切静态 | 选 AS5b 切静态 | :959 | 切静态 `W 0`，无 clearAllRecord | 国内版 | AS5b |
| H | 场景08 预置「渐层」视频 | 选「渐层」第 1 个 | :1357、:869（pandora 渐层是 videoType=1） | `SEL type=video` | pandora | 预置 |
| I | 场景09 十字楼推荐模板 | 十字楼滑到「人文影像」，进入「超大时间D」 | :335 | `LOAD cross_recommend → CHL 0 → W 0 onlySet=true` | pandora | — |
| J | 场景10 系统个性化入口 | 个性化页「新搭配」→ 相册选 AS3 | :316 | `LOAD → W 0 → W 6` | 国内版 | AS3 |
| K | 场景11 效果滤镜（切片 B 冒烟） | （非 klee）时钟改纯色 → 效果「模糊」→「原图」 | 切片 B | `FILTER id=30000 → W 2`；`FILTER id=0 → W 1` | 全部 | — |
| L | 场景12 景深开关和时钟切换（切片 A 冒烟） | 景深关 → 开 → 菱形时间 → 切回 | 切片 A；观察 :345 | `W 2 → W 1 → W 3`；`CLOCK …rhombus → W 2` | 国内版 | — |
| M | 场景13 菱形时钟下换壁纸 | 菱形时间 → 柔光 1 → AS1 → AS5a 切静态 | :1428、:227、:257、:988 | `CLOCK rhombus → W 2`；`SEL mattingMode=2 → W 2`；`HIER true → W 2` | 国内版 | AS1、AS5a |
| N | 场景14 预置无蒙版图 | 选「柔光」第 2 个（SoftLight02，无 mask） | :1529 | `SEL type=image mattingMode=` | 有柔光分组 | 预置 |
| Q | 场景15 深色模式和字体大小 | 编辑页内 `cmd uimode night yes/no`、`font_scale 1.15/1.0` | 副作用 | 两包序列一致 | 全部 | — |
| O0 | 场景16 抠图设置关时进入 | `wallpaper_matting_support_2=0` 进入当前模板 | :216 | `CB fromInit=true → HIER false due to settings value → W 0` | pandora | 需准备（见下） |
| O1 | 场景17 抠图设置开时进入 | 设为 1 进入（进入时抠图） | :225（fromInit） | `CB fromInit=true → HIER true → W 1 onlySet=false` | pandora | 同上 |
| T | 场景18 预置「弥光」视频 | Byron 选「弥光」第 1 个 | :874（预置拦截） | `SEL videoType=0 res=wallpaper_BK.mp4 → W 0 → PRESET true → W 0` | 仅 Byron | 预置 |
| S1 | 场景19 国际版进入时抠图 | klee 进入当前模板（外部设置的静态图） | :225（fromInit） | `LOAD cross_match → CB fromInit=true` | klee | — |
| S2 | 场景20 国际版换图 | klee SoftLight01 → AS1 ×2 → AS2 | :1425、:225、:255、:238 | `SEL mattingMode=2 → W 1`；`SEL mattingMode=1 → CB doGlass=true → HIER true → W 1` | klee | AS1、AS2 |
| S3 | 场景21 国际版动态照片 | klee AS5a → 切静态 → 切动态 | :874（无视频景深能力）、:986 | `SEL videoType=2`；`W 1 → REC clearAllRecord` | klee | AS5a |
| V1 | 场景22 带模糊效果进入后点景深 | 准备：当前模板加「模糊效果」应用、主体缓存改名；进入 → 等抠图 → 点景深 ×2 | 切片 A 点击方向（MJ-1）；:225 带 shader 分支 | `CB fromInit=true → HIER → W 2 onlySet=true` | pandora | 需准备（`scripts/ab_replay/prep_chain.py v1-prep / v1-restore`） |
| V2 | 场景23 动态照片切静态后点景深 | AS5a → 切静态 → 点景深 ×2 | MJ-1；:986 | `W 1 → REC clearAllRecord` | 国内版 | AS5a |
| V3 | 场景24 推荐模板进入后点景深 | 「人文影像」推荐模板进入 → 点景深 | MJ-1；:335 | `LOAD cross_recommend → W 0 onlySet=true` | pandora | — |
| V4 | 场景25 视频景深生成后切时钟再点景深 | AS3 生成成功 → 菱形时间 → 切回 → 点景深 ×2 | MJ-1、MN-2 | `PRODUCED → W 5`；`CLOCK rhombus` | 有 enable_video_depth | AS3 |
| V5 | 场景26 无主体动态照片切静态后点景深 | AS5b → 切静态 → 点景深 | MJ-1；:959 | `W 0` | 国内版 | AS5b |
| V6 | 场景27 无蒙版预置图后点景深 | 柔光第 2 个 → 点景深 | MJ-1；:1529 | `SEL type=image` | 有柔光分组 | 预置 |
| V7 | 场景28 进入后立刻点景深 | 当前模板进入，不等稳定点景深 ×2 | MJ-1；进入恢复 onlySet=true | `LOAD cross_match` | 全部 | — |
| V8 | 场景29 锁屏长按进入后点景深 | 锁屏长按 → 自定义锁屏 → 十字楼 → 当前模板（保留已保存的抠图）→ 点景深 ×2 | MJ-1（用户真实路径，替代 V1）；进入恢复 `Load.Static` onlySet=true | `LOAD cross_match → W n onlySet=true`；C 侧 `D Static → D UserToggle` | 国内版 | 当前模板本身（不改缓存） |
| GL1 | 场景30 画报·锁屏长按进「我的搭配」 | 锁屏长按 → 十字楼「我的搭配」当前模板，再向左滑进历史模板（`DV_GL_HISTORY`，默认 2 个） | 景深可用性（S3）：只看不点 | 每个入口一行 `STEP btn-<入口> depth=<none\|属性>` | 全部 | 画报先打开（见下） |
| GL2 | 场景31 画报·十字楼其他楼层 | 同上进入，逐层上滑，每层进中间那张（`DV_GL_FLOORS` 可只看指定楼层；楼层名在 steps.json） | 同上 | `STEP btn-floorN` | 全部 | 同上 |
| GL3 | 场景32 画报·系统个性化模板 | 系统个性化卡片：当前模板，再向左滑进历史模板 | 同上 | `STEP btn-personalizeN` | pandora 已标定；klee 入口不同（见设备地图） | 同上 |
| GL4 | 场景33 画报·系统个性化壁纸页 | 壁纸页各分组第 N 张（`selectors.gl_wp`，默认历史壁纸、柔光、经典风光、萌宠第 1 张）→ 弹框选「锁屏」→ 编辑页 | 同上 | `STEP btn-wallpaperN` | pandora 已标定；klee 壁纸页结构不同，未脚本化 | 同上 |

必跑集：A~L；扩展：M、N、O0、O1、Q；按设备：T（Byron）、S1~S3 + K（klee）；整链对照（改动前包用 origin/master-x）：`toggle`（V2~V8）；V1 要改当前模板缓存、不是正常用户路径，只在需要「进入时重新抠图」时单独跑；画报入口：GL1~GL4（只在改到景深可用性判断时跑，画报先打开）。

画报入口单包看结果：`dv.py pull` 后 `dv.py extract <轮次>`，看每个会话里的 `STEP btn-…` 行（`depth=none` 表示没有景深按钮）；置灰与否看截图。2026-12-21 klee 国际版画报开着，4 个入口 12 处都没有景深按钮（国际版按全局开关，不建景深按钮）。同日 pandora 国内版：14 处里只有 2 个当前模板变成整排按钮不显示（「轮播时暂不支持编辑壁纸效果」），其余 12 处和画报关时一样（国内只给当前模板打画报标记）。

任意场景都可以改成从锁屏长按进入：`DV_ENTRY=lock`（默认 `cmd` 用 am start 直接拉起）。两种入口不要在一组对比里混用。

手机上走不到、只靠单测：原 :345（切菱形没触发 DepthNotEnabled）、原 :1421（MASK + fromInit 组合不可达）。要开画报才能触发：原 :815、:984（可选，需用户同意开画报）。

## 需要会话前处理的场景

| 场景 | 处理 |
|---|---|
| C、C2 | `COLD_AI`：会话前 `pkill com.xiaomi.aiservice:videoSegment`。AI 进程热的时候不发进度回调、3s 内直接完成，进度框不会出现 |
| D | 点景深后固定等 0.8s 再进最近任务；不要等进度回调（等到时往往已生成完） |
| O0、O1 | 准备（一次，B/C 共用）：当前模板关景深并应用；`su` 把 `/data/user_de/0/com.miui.aod/files/templates/current/subject`、`subject_mask` 改名为 `*.dvbak`，否则进入时直接用缓存主体、不重新抠图。结束：改回文件名、开景深并应用、设置恢复为 1。先打包备份 `templates/` |
| GL1~GL4 | 开画报、关画报都先征得用户同意。国际版（klee）：`am start -a com.miui.android.fashiongallery.setting.SETTING` 点轮播开关（klee 1099,789），`settings get secure lock_screen_magazine_status` 变 1；结束点同一开关关掉。国内版（pandora）：设置 → 壁纸 → 轮播壁纸 →「设置为轮播壁纸」。它会改写 `templates/current`（壁纸换成画报图、删掉 subject、subject_mask），原来的当前模板不在历史里；「停用轮播壁纸」只会换回系统默认壁纸。所以开之前先 `su` 打包备份 `/data/user_de/0/com.miui.aod/files/templates/` 和 `settings get secure constant_template_editor_info`。恢复顺序：停用轮播 → 还原 `templates/` 并 `restorecon -R` → `settings put` 写回模板信息 → 十字楼对当前模板点「应用」 → 核对 `loopType=-1` 和锁屏截图 |

## 素材

| 编号 | 内容 | 来源 / 生成 |
|---|---|---|
| AS1 | 「柔光」SoftLight01 的复制件（抽象玻璃形状，**没有人物**；相册选图走 AI，AI 把玻璃形状当前景，pandora 上判遮挡过多、按钮置灰，属正常） | 复制 `/system/media/wallpaper/wallpaper_group/03_SoftLight/SoftLight01.png`（klee 在 `/product/media/...`） |
| AS2 | 无主体纯渐变图 | 本机 PIL 生成屏幕尺寸竖向渐变 PNG |
| AS3 | 能生成视频景深的竖屏人物视频 | 相机拍的人物视频用 OpenCV 重新编码为真竖屏（无旋转元数据）；抽象画面、LivePhoto 里的短片在 pandora 上 AI 返回不支持（pts=6） |
| AS4 | 横屏普通视频 | ThemeManager 选择器拒收（「暂不支持使用横版视频」），横屏场景改用 AS5b |
| AS5a | 人物 LivePhoto | 相机 `MVIMG_*.jpg`（含 MicroVideo XMP），选人像 |
| AS5b | 无主体横拍 LivePhoto | 相机 `MVIMG_*.jpg`，选横拍、画面无人物 |

推送到 `DCIM/DepthVerify/`，`am broadcast MEDIA_SCANNER_SCAN_FILE` 后用 `content query --where "_display_name LIKE '%DV_AS%'"` 确认入库；相册里的 content-desc 带入库时间，推送后重新标定 `selectors/<设备>.json`。
