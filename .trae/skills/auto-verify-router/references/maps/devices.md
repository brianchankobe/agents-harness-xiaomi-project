# 地图：设备

标定于 2026-12-14~15。设备会刷机、换包，用前按 verify-preflight 重新取证。

| 设备 | 序列号 | 版本 | 尺寸 | screencap display id | 特性 | 能跑的场景 |
|---|---|---|---|---|---|---|
| pandora | 3f33bdd5 | OS4.0.261028.1.XBLCNXM.PRE-TEST，国内版 | 1220×2656 | 4630946949513469331 | 有 su、enable_video_depth；`wallpaper_matting_support_2=1`；锁屏静态景深 + AllInOne 经典锁屏MAX、玻璃时钟；预置分组：渐层（videoType=1）、柔光、经典风光、萌宠 | A~Q、O0、O1、GL1~GL4 |
| Byron | d138bc7e | OS4.0.260730.1.XAFCNXM.DEV-TEST，国内版 | 1200×2608 | 4630946613696834195 | 有 su；`wallpaper_matting_support_2=0`；预置「弥光」视频（videoType=0、系统路径，唯一能走预置拦截分支的机型） | T（及国内版通用场景） |
| klee | XCXKUOSWBYBIUWZP | klee_eea P10_touch_26.11.9.2，国际版 | 1268×2756 | 4627039422300187648 | 有 su；没有视频景深能力；选择器 `WallpaperSettingsPickerActivity`，相册入口「本地相册」(mCardTitle)，只能选图片；时钟面板没有效果（玻璃）选项；锁屏长按 634,1500、「自定义锁屏」634,2580；自定义 tag 的 `Log.d` 要先 `setprop log.tag.<TAG> D`；没有 PersonalizeActivity，系统个性化走设置；画报设置 `am start -a com.miui.android.fashiongallery.setting.SETTING`，轮播开关 1099,789 | S1~S3、K；GL1~GL4 于 12-21 手动走过（脚本只在 pandora 上跑过） |
| bixi | b42049d2 | MIX Flip 2，内外双屏 | — | — | 曾短暂连接，未标定 | 可选：翻折副作用 |

新设备：把 display id 加进 `dv.py` 的 `SHOT_DISPLAY`（`dumpsys SurfaceFlinger --display-id`），并写 `selectors/<设备>.json`。

## 设备上的通用前提

- TalkBack 必须关（`dumpsys accessibility` 里 `touchExplorationEnabled=false`）。开着时点击被转成无障碍点击，点时间区域会进预览而不是时钟面板。用户说过：没测 TalkBack 就别开。
- 系统无障碍悬浮按钮（右侧 [1063,464]~[1220,621]）会挡住点击，`dv.tap_node` 已避开。
- `svc power stayon true`，结束恢复 false。
- 原包先 `pm path` 拉回备份，结束装回（pandora 按用户要求保留改动后包）。
- 不要动设备上已有的 `frida-server`、`limit_cores.sh` 等别人的文件。
