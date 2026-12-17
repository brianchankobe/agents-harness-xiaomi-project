# 地图：锁屏编辑器 UI 路径

定位只用 `android layout --device <serial> --flat --no-idle`（`dv.layout()`），输入只用 `adb shell input`。每步先确认目标控件在，再点。

```text
桌面
 └─ am start -f 0x10008000 -n com.miui.aod/com.miui.keyguard.editor.EditorActivity
      --es launched_from_package systemui --es is_adb adb
    → 十字楼（kg_tv_title「我的搭配」，上下滑换楼层，左右滑换模板）

锁屏（用户真实路径；DV_ENTRY=lock 或 Run.enter_cross_from_lock()）
 └─ 熄屏 → 亮屏 → 空白处长按 1.5s（input swipe x y x y 1500，pandora 610,1500）
    → 底部出现「自定义锁屏」按钮（约 0.6s 出现、约 3s 后消失）→ 立刻按坐标点（pandora 612,2484）
    → 十字楼（同上）
```

```text
十字楼
       └─ kg_tv_custom「自定义」 → 编辑页（等日志 loadTemplateData: source=）
           ├─ kg_function_button_wallpaper「壁纸」→ ThemeManager 选择器
           │    国内版 AodThemeAndWallpaperPickerSettingActivity：
           │      tv_group_title「从相册选择」→ 相册 PickGalleryActivity
           │         → segment_1「影集」→「其他相册」→「DepthVerify」→ 按 content-desc 点素材
           │         → 视频会先进 VideoEditActivity，点 operation_btn「继续」
           │      预置分组：tv_group_title（渐层、柔光、经典风光…）下 wallpaper_lazy_flag_root「第N个」
           │    国际版 WallpaperSettingsPickerActivity：
           │      mCardTitle「本地相册」→ 相册；预置是 thumbnail（desc=SoftLight01…）
           ├─ kg_function_button_hierarchy「景深」：开关；视频上点击开始生成视频景深
           │    → 进度框「AI 正在计算视频景深」，取消按钮不在无障碍树里，坐标按截图标定
           ├─ kg_function_button_filter「效果」→ head_title「效果」面板
           │    desc：原图效果、模糊效果、透镜效果…；首次选不支持景深的效果会弹「功能提示」，button1「知道了」
           ├─ kg_time_area_frame「时间」→ 时钟面板（cancel_icon 退出）
           │    desc「时钟」页签：经典锁屏MAX、菱形时间…；「字体」页签：filter_title 纯色/混色/玻璃/叠加（国内版）
           ├─ LivePhoto 时右下角 desc「动态」/「静态」切换
           └─ kg_btn_editor_cancel「取消」→ 有改动时弹 alertTitle「放弃更改？」→ button1「放弃」
               kg_btn_editor_apply「应用」：只有准备步骤才点

系统个性化入口
 └─ am start -n com.android.thememanager/.settings.personalize.activity.PersonalizeActivity
    → view_pager 向右滑 → view_template_negative_keyguard_place_holder「新搭配」→ 选择器 → 相册
    → 进入 CommonEditorActivity

最近任务：input keyevent KEYCODE_APP_SWITCH → desc「清理任务」(clearAnimView)
```

关键日志锚点（用于等待）：`saveCallingSource`（编辑器拉起）、`onTemplateCustomized`（点了自定义）、`loadTemplateData: source=`、`onEdited: 30, WallpaperTypeInfo`（选了壁纸）、`hierarchy hierarchy`（抠图结果）、`startForcePlayerWithNormalVideo:EVENT_FIRST_FRAME`（视频首帧）、`produceDepthVideo: reset output folder`（开始生成）、`produceCallback: … mode=11`（进度）、`mode=12`（结束）。
