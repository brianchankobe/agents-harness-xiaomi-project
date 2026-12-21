"""景深场景包：会话定义、命中断言与执行入口（dv.py 通过 DV_PACK 加载，默认就是本文件）。

  python dv.py run <轮次> <会话,会话|must|ext>   例：python dv.py run B-1 must
  python dv.py pull <轮次>
  python dv.py extract <轮次>
  python dv.py compare <B轮次> <C轮次>

设备相关的选择器从 <工作目录>/selectors/<设备>.json 读取（标定结果，见 references/maps/devices.md），
字段：album（素材编号 → 相册里的 content-desc）、album_entry（相册入口的 rid/text）、progress_cancel（[x, y]）。
"""
import json, os, re, time
import dv, trace, compare

DEV = os.environ.get("DV_DEVICE", "pandora")
RUNS = os.path.join(dv.VERIFY, "runs", DEV)

_SEL_FILE = os.path.join(dv.VERIFY, "selectors", DEV + ".json")
SEL = json.load(open(_SEL_FILE, encoding="utf-8")) if os.path.exists(_SEL_FILE) else {}

# 相册 DepthVerify 里各素材的 content-desc（相册按入库时间显示，必须每台设备、每次推素材后重新标定）
ALBUM = SEL.get("album", {})
# 「AI 正在计算视频景深」进度框的取消按钮（不在无障碍树里，按截图标定）
PROGRESS_CANCEL = tuple(SEL.get("progress_cancel", (610, 2460)))
RECENTS_CLEAN_DESC = SEL.get("recents_clean_desc", "清理任务")
# 国内版选择器入口是「从相册选择」(tv_group_title)；klee 国际版是「本地相册」(mCardTitle)，且只能选图片
ALBUM_ENTRY = SEL.get("album_entry", dict(rid="tv_group_title", text="从相册选择"))
# 进入十字楼的方式：cmd（默认，am start 直接拉起）/ lock（锁屏长按 → 自定义锁屏，用户真实路径）
ENTRY = os.environ.get("DV_ENTRY", "cmd")
# 锁屏长按点（空白处，避开时钟和通知）与「自定义锁屏」按钮中心；pandora 1220×2656 标定
LOCK_LONGPRESS = tuple(SEL.get("lock_longpress", (610, 1500)))
LOCK_CUSTOM_BTN = tuple(SEL.get("lock_custom_btn", (612, 2484)))

class Run:
    def __init__(self, rnd):
        self.rnd = rnd
        self.dir = os.path.join(RUNS, rnd)
        self.shots = os.path.join(self.dir, "shots")
        os.makedirs(self.shots, exist_ok=True)
        self.ls = None
        self.sess = None
        self.n = 0
        self.steps = []

    def step(self, name, shot=True):
        self.n += 1
        dv.mark("STEP %s %02d-%s" % (self.sess, self.n, name))
        rec = {"session": self.sess, "n": self.n, "step": name, "t": time.strftime("%H:%M:%S")}
        if shot:
            p = os.path.join(self.shots, "%s_%02d_%s.png" % (self.sess, self.n, name))
            try:
                dv.shot(p)
                rec["shot"] = os.path.relpath(p, self.dir)
            except Exception as e:
                rec["shot_err"] = str(e)
        self.steps.append(rec)
        dv.log("  [%s] %02d %s" % (self.sess, self.n, name))

    # ---------- 基本动作 ----------
    def quiet(self, idle=1.5, maxwait=10):
        self.ls.refresh_pid()
        self.ls.quiet(idle, maxwait)

    def enter_cross(self):
        if ENTRY == "lock":
            return self.enter_cross_from_lock()
        for attempt in range(3):
            p = self.ls.pos()
            dv.start_editor()
            try:
                self.ls.wait(r"Keyguard-Editor-EditorActivity.*saveCallingSource", p, 8)
                break
            except TimeoutError:
                dv.log("  编辑器没拉起，重试", attempt)
                time.sleep(2)
        else:
            raise TimeoutError("编辑器拉不起来")
        dv.wait_node(rid="kg_tv_custom", timeout=20)
        time.sleep(2.0)
        pid = self.ls.refresh_pid()
        dv.mark("PID %s %s" % (self.sess, pid))

    def enter_cross_from_lock(self):
        """用户真实路径：锁屏长按 → 底部「自定义锁屏」→ 十字楼。
        按钮长按约 0.6s 后出现、约 3s 后消失，要立刻按坐标点（等无障碍树太慢）；锁屏上 adb input 是生效的。"""
        for attempt in range(3):
            dv.sh("input keyevent KEYCODE_POWER")  # 熄屏上锁（prep 已解锁回桌面）
            time.sleep(1.0)
            dv.sh("input keyevent KEYCODE_WAKEUP")
            time.sleep(1.5)
            p = self.ls.pos()
            dv.sh("input swipe %d %d %d %d 1500" % (LOCK_LONGPRESS + LOCK_LONGPRESS))
            time.sleep(0.3)
            dv.tap(*LOCK_CUSTOM_BTN)
            dv.mark("TIMEDTAP %s lock-custom attempt=%d" % (self.sess, attempt))
            try:
                self.ls.wait(r"Keyguard-Editor-EditorActivity.*saveCallingSource", p, 8)
                break
            except TimeoutError:
                dv.log("  锁屏长按没进十字楼，重试", attempt)
        else:
            raise TimeoutError("锁屏长按进不了十字楼")
        dv.wait_node(rid="kg_tv_custom", timeout=20)
        time.sleep(2.0)
        pid = self.ls.refresh_pid()
        dv.mark("PID %s %s" % (self.sess, pid))

    def custom(self, ready="kg_function_button_wallpaper"):
        # ready：进编辑页后等哪个控件；国内画报模板底部没有按钮（「轮播时暂不支持编辑壁纸效果」），改等 kg_btn_editor_cancel
        for _ in range(3):
            p = self.ls.pos()
            dv.tap_node(dv.wait_node(rid="kg_tv_custom"))
            try:
                self.ls.wait(r"onTemplateCustomized", p, 4)
                break
            except TimeoutError:
                time.sleep(1.5)
        else:
            raise TimeoutError("点「自定义」没反应")
        self.ls.wait(r"loadTemplateData: source=", p, 15)
        dv.wait_node(rid=ready, timeout=15)
        self.quiet(2.0, 12)

    def enter_edit(self):
        self.enter_cross()
        self.step("cross")
        self.custom()
        self.step("edit")

    def open_album(self):
        dv.tap_node(dv.wait_node(rid="kg_function_button_wallpaper"))
        dv.wait_node(timeout=15, **ALBUM_ENTRY)
        time.sleep(1.0)
        dv.tap_node(dv.wait_node(**ALBUM_ENTRY))
        dv.tap_node(dv.wait_node(desc="影集", timeout=15)); time.sleep(1.2)
        dv.tap_node(dv.wait_node(desc="其他相册")); time.sleep(1.2)
        dv.tap_node(dv.wait_node(desc="DepthVerify")); time.sleep(1.5)

    def pick_album(self, asset, wait_sel=True):
        self.open_album()
        p = self.ls.pos()
        dv.tap_node(dv.wait_node(desc=ALBUM[asset], timeout=10))
        if asset in ("AS3", "AS4"):
            # 视频可能先进 ThemeManager 裁剪页，点「继续」
            end = time.time() + 8
            while time.time() < end:
                f = dv.focus()
                if "VideoEditActivity" in f:
                    dv.tap_node(dv.wait_node(rid="operation_btn"))
                    break
                if "EditorActivity" in f:
                    break
                time.sleep(0.8)
        if wait_sel:
            self.ls.wait(r"Keyguard-Editor-BaseTemplateView.*onEdited: 30, WallpaperTypeInfo", p, 25)
        return p

    def pick_preset(self, group, idx):
        dv.tap_node(dv.wait_node(rid="kg_function_button_wallpaper"))
        dv.wait_node(rid="tv_group_title", timeout=15)
        time.sleep(1.0)
        p = self.ls.pos()
        dv.picker_pick(group, idx)
        self.ls.wait(r"Keyguard-Editor-BaseTemplateView.*onEdited: 30, WallpaperTypeInfo", p, 20)
        return p

    def tap_hierarchy(self):
        p = self.ls.pos()
        dv.tap_node(dv.wait_node(rid="kg_function_button_hierarchy"))
        return p

    def clock_panel(self, tab):
        dv.tap_node(dv.wait_node(rid="kg_time_area_frame"))
        dv.wait_node(rid="cancel_icon", timeout=10)
        time.sleep(0.8)
        dv.tap_node(dv.wait_node(desc=tab)); time.sleep(1.2)

    def close_panel(self):
        ns = dv.layout()
        for rid in ("cancel_icon", "head_icon"):
            n = dv.find(ns, rid=rid)
            if n:
                dv.tap_node(n[0])
                break
        time.sleep(1.5)
        dv.wait_node(rid="kg_btn_editor_cancel", timeout=10)

    def exit_edit(self, step=True):
        # step=False：一个会话里多次进出编辑页时用；「-exit」步骤之后 P1 只比较写入
        if step:
            self.step("exit")
        dv.tap_node(dv.wait_node(rid="kg_btn_editor_cancel"))
        time.sleep(1.2)
        b = dv.find(dv.layout(), rid="button1", text="放弃")
        if b:
            dv.tap_node(b[0])
        time.sleep(1.5)
        self.quiet(1.5, 6)


# ---------- 会话 ----------
def s_A(r):
    r.enter_edit()
    for i, a in enumerate(["AS1", "AS1"]):
        p = r.pick_album(a)
        r.ls.wait(r"hierarchy hierarchy", p, 20)
        r.quiet()
        r.step("sel-%s-%d" % (a, i + 1))
    p = r.pick_album("AS2")
    r.ls.wait(r"hierarchy hierarchy", p, 20)
    r.quiet()
    r.step("sel-AS2")
    r.pick_preset("柔光", 1)
    r.quiet()
    r.step("sel-AS6")
    r.exit_edit()


def wait_ff(r, since, n, timeout=40):
    r.ls.wait(r"BaseTemplateView::startForcePlayerWithNormalVideo:EVENT_FIRST_FRAME", since, timeout, count=n)


def s_B(r):
    r.enter_edit()
    p = r.pick_album("AS3")
    wait_ff(r, p, 4)
    r.step("sel-AS3-ff4")
    p = r.tap_hierarchy()
    r.ls.wait(r"DepthVideoDiag onDepthVideoProduced", p, 30)
    r.quiet()
    r.step("produced")
    r.exit_edit()


def s_C(r):
    # 进度框只在第一条进度回调（mode=11）时弹出；AI 进程热的时候可能不发进度、3s 内直接生成完。
    # 会话前杀掉 AI 视频分割进程（COLD_AI），看到第一条进度回调后 0.3s 点取消
    r.enter_edit()
    p = r.pick_album("AS3")
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    p = r.tap_hierarchy()
    r.ls.wait(r"produceDepthVideo: reset output folder", p, 10)
    r.ls.wait(r"produceCallback: .*mode=11,", p, 15)
    time.sleep(0.3)
    dv.tap(*PROGRESS_CANCEL)
    dv.mark("TIMEDTAP %s cancel" % r.sess)
    r.step("progress-cancel-tapped")
    try:
        r.ls.wait(r"DepthVideoDiag produceCallback: .*mode=12", p, 15)
    except TimeoutError:
        dv.log("  15s 内没有 mode=12 回调")
    r.quiet()
    r.step("canceled")
    r.exit_edit()


def s_C2(r):
    # 生成进行中（进度 ≥ 20%）再点取消，观察 B、C 是否一样（C-1 会话 C 的情形）
    r.enter_edit()
    p = r.pick_album("AS3")
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    p = r.tap_hierarchy()
    r.ls.wait(r"produceCallback: .*mode=11, code=(2\d|[3-9]\d)", p, 15)
    dv.tap(*PROGRESS_CANCEL)
    dv.mark("TIMEDTAP %s cancel-mid" % r.sess)
    r.step("progress-cancel-tapped")
    try:
        r.ls.wait(r"DepthVideoDiag produceCallback: .*mode=12", p, 15)
    except TimeoutError:
        dv.log("  15s 内没有 mode=12 回调")
    r.quiet(2.0, 10)
    r.step("after-cancel")
    r.exit_edit()


def s_D(r):
    r.enter_edit()
    p = r.pick_album("AS3")
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    for attempt in range(3):
        p = r.tap_hierarchy()
        r.ls.wait(r"produceDepthVideo: reset output folder", p, 10)
        time.sleep(0.8)
        dv.sh("input keyevent KEYCODE_APP_SWITCH")
        dv.mark("TIMEDTAP %s app_switch attempt=%d" % (r.sess, attempt))
        n = dv.wait_node(desc=RECENTS_CLEAN_DESC, timeout=5)
        dv.tap_node(n)
        dv.mark("TIMEDTAP %s clean attempt=%d" % (r.sess, attempt))
        try:
            r.ls.wait(r"ImageSegmentHandler.*onServiceDisconnected", p, 8)
            break
        except TimeoutError:
            dv.log("  没等到 DISC，重试", attempt)
            if not r.ls.has(r"produceCallback: .*mode=12", p):
                r.ls.wait(r"produceCallback: .*mode=12|onDepthVideoProduced", p, 15)
            # 回到编辑页重来
            dv.sh("input keyevent 4")
            time.sleep(2)
    # 清理后 AI 服务可能还会补一个取消回调（mode=12 pts=1000，/debug 观察到「中断时连续两次 VIDEO_CLOSE」），
    # 是否出现取决于 AI 进程有没有被清理掉；多等 10s，两轮都给它出现的机会
    try:
        r.ls.wait(r"produceCallback: .*mode=12", p, 10)
    except TimeoutError:
        dv.log("  清理后 10s 内没有 mode=12 回调")
    r.quiet(2.0, 10)
    r.step("cleaned")


def s_E(r):
    r.enter_edit()
    p = r.pick_album("AS5a")
    r.ls.wait(r"produceCallback: .*mode=12", p, 20)
    r.quiet()
    r.step("sel-AS5a")
    dv.tap_node(dv.wait_node(desc="动态"))
    r.quiet()
    r.step("to-static")
    dv.tap_node(dv.wait_node(desc="静态"))
    r.quiet()
    r.step("to-dynamic")
    r.exit_edit()


def s_F(r):
    # ThemeManager 选择器拒收横版普通视频（「暂不支持使用横版视频」），按方案改用横拍 LivePhoto（/debug R16 的做法）
    r.enter_edit()
    p = r.pick_album("AS5b")
    wait_ff(r, p, 4)
    r.step("sel-AS5b-ff4")
    r.exit_edit()


def s_G(r):
    r.enter_edit()
    p = r.pick_album("AS5b")
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    r.step("sel-AS5b")
    dv.tap_node(dv.wait_node(desc="动态"))
    r.quiet()
    r.step("to-static")
    r.exit_edit()


def s_H(r):
    r.enter_edit()
    r.pick_preset("渐层", 1)
    time.sleep(3)
    r.quiet()
    r.step("sel-CMF-BK")
    r.exit_edit()


def s_I(r):
    r.enter_cross()
    r.step("cross")
    for _ in range(8):
        t = dv.find(dv.layout(), rid="kg_tv_title")
        if t and t[0].get("text") == "人文影像":
            break
        dv.sh("input swipe 610 2000 610 700 300")
        time.sleep(2.5)
    else:
        raise TimeoutError("没找到「人文影像」楼层")
    r.step("floor")
    r.custom()
    r.step("edit-recommend")
    r.exit_edit()


def s_J(r):
    dv.sh("am start -n com.android.thememanager/.settings.personalize.activity.PersonalizeActivity")
    dv.wait_node(rid="view_pager", timeout=15)
    time.sleep(1.5)
    dv.sh("input swipe 200 1056 1100 1056 300")
    time.sleep(1.5)
    dv.tap_node(dv.wait_node(rid="view_template_negative_keyguard_place_holder"))
    dv.wait_node(rid="tv_group_title", text="从相册选择", timeout=15)
    time.sleep(1.0)
    r.step("picker")
    dv.tap_node(dv.wait_node(rid="tv_group_title", text="从相册选择"))
    dv.tap_node(dv.wait_node(desc="影集", timeout=15)); time.sleep(1.2)
    dv.tap_node(dv.wait_node(desc="其他相册")); time.sleep(1.2)
    dv.tap_node(dv.wait_node(desc="DepthVerify")); time.sleep(1.5)
    p = r.ls.pos()
    dv.tap_node(dv.wait_node(desc=ALBUM["AS3"], timeout=10))
    end = time.time() + 8
    while time.time() < end:
        f = dv.focus()
        if "VideoEditActivity" in f:
            dv.tap_node(dv.wait_node(rid="operation_btn"))
            break
        if "EditorActivity" in f:
            break
        time.sleep(0.8)
    r.ls.wait(r"loadTemplateData: source=", p, 20)
    pid = r.ls.refresh_pid()
    dv.mark("PID %s %s" % (r.sess, pid))
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    r.step("edit-neg")
    r.exit_edit()


def s_K(r):
    r.enter_edit()
    if DEV != "klee":  # klee 没有时钟效果（玻璃）选项，效果按钮本来就可用
        r.clock_panel("字体")
        dv.tap_node(dv.wait_node(rid="filter_title", text="纯色"))
        r.quiet()
        r.step("clock-solid")
        r.close_panel()
    dv.tap_node(dv.wait_node(rid="kg_function_button_filter"))
    dv.wait_node(rid="head_title", timeout=10)
    time.sleep(0.8)
    dv.tap_node(dv.wait_node(desc="模糊效果"))
    time.sleep(1.2)
    tip = dv.find(dv.layout(), rid="button1", text="知道了")
    if tip:
        dv.mark("STEP %s effects-tip-shown" % r.sess)
        dv.tap_node(tip[0])
    r.quiet()
    r.step("filter-blur")
    dv.tap_node(dv.wait_node(desc="原图效果"))
    r.quiet()
    r.step("filter-origin")
    r.close_panel()
    r.exit_edit()


def s_L(r):
    r.enter_edit()
    r.tap_hierarchy(); r.quiet()
    r.step("toggle-off")
    r.tap_hierarchy(); r.quiet()
    r.step("toggle-on")
    r.clock_panel("时钟")
    dv.tap_node(dv.wait_node(desc="菱形时间")); r.quiet()
    r.step("clock-rhombus")
    dv.tap_node(dv.wait_node(desc="经典锁屏MAX")); r.quiet()
    r.step("clock-back")
    r.close_panel()
    r.exit_edit()


def s_M(r):
    r.enter_edit()
    r.clock_panel("时钟")
    dv.tap_node(dv.wait_node(desc="菱形时间")); r.quiet()
    r.close_panel()
    r.step("clock-rhombus")
    r.pick_preset("柔光", 1); r.quiet()
    r.step("sel-AS6")
    p = r.pick_album("AS1")
    r.ls.wait(r"hierarchy hierarchy", p, 20); r.quiet()
    r.step("sel-AS1")
    p = r.pick_album("AS5a")
    r.ls.wait(r"produceCallback: .*mode=12|update Hierarchy", p, 20); r.quiet(2.0, 10)
    r.step("sel-AS5a")
    dv.tap_node(dv.wait_node(desc="动态")); r.quiet()
    r.step("to-static")
    r.exit_edit()


def s_N(r):
    r.enter_edit()
    r.pick_preset("柔光", 2)
    time.sleep(2)
    r.quiet()
    r.step("sel-AS8")
    r.exit_edit()


def s_Q(r):
    r.enter_edit()
    dv.sh("cmd uimode night yes"); time.sleep(3); r.quiet(2.0, 10)
    r.step("night-yes")
    dv.sh("cmd uimode night no"); time.sleep(3); r.quiet(2.0, 10)
    r.step("night-no")
    dv.sh("settings put system font_scale 1.15"); time.sleep(4); r.quiet(2.0, 12)
    r.step("font-1.15")
    dv.sh("settings put system font_scale 1.0"); time.sleep(4); r.quiet(2.0, 12)
    r.step("font-1.0")
    dv.wait_node(rid="kg_btn_editor_cancel", timeout=15)
    r.exit_edit()


COLD_AI = {"C", "C2"} | {x for x in os.environ.get("DV_COLD_AI", "").split(",") if x}  # 可用环境变量追加，例如 D
def s_T(r):
    # Byron：预置「弥光」视频壁纸（系统路径、videoType=0），走原 :874 预置拦截分支
    r.enter_edit()
    r.pick_preset("弥光", 1)
    time.sleep(3)
    r.quiet()
    r.step("sel-miguang-BK")
    r.exit_edit()


def s_O0(r):
    # 会话 O：当前模板是静态图、景深关（准备步骤已应用）。wallpaper_matting_support_2=0 时进入当前模板
    dv.sh("settings put secure wallpaper_matting_support_2 0")
    try:
        r.enter_edit()
        time.sleep(3)
        r.quiet(2.0, 12)
        r.step("matting0-entered")
        r.exit_edit()
    finally:
        dv.sh("settings put secure wallpaper_matting_support_2 1")


def s_O1(r):
    # 同上，wallpaper_matting_support_2=1 时进入（进入时抠图）
    dv.sh("settings put secure wallpaper_matting_support_2 1")
    r.enter_cross()
    r.step("cross")
    p = r.ls.pos()
    r.custom()
    try:
        r.ls.wait(r"hierarchy hierarchy", p, 20)
    except TimeoutError:
        dv.log("  20s 内没有进入时抠图结果")
    r.quiet(2.0, 12)
    r.step("matting1-entered")
    r.exit_edit()


def s_S1(r):
    # klee：进入当前模板（锁屏是外部设置的静态图、模板没有抠图结果 → 进入时抠图）
    r.enter_cross()
    r.step("cross")
    p = r.ls.pos()
    r.custom()
    try:
        r.ls.wait(r"doCallBack", p, 20)
    except TimeoutError:
        dv.log("  20s 内没有进入时抠图回调")
    r.quiet(2.0, 12)
    r.step("edit-init-segment")
    r.exit_edit()


def klee_pick_softlight(r, name):
    dv.tap_node(dv.wait_node(rid="kg_function_button_wallpaper"))
    dv.wait_node(rid="mCardTitle", text="本地相册", timeout=15)
    time.sleep(1.0)
    p = r.ls.pos()
    dv.tap_node(dv.wait_node(desc=name))
    r.ls.wait(r"Keyguard-Editor-BaseTemplateView.*onEdited: 30, WallpaperTypeInfo", p, 20)
    return p


def s_S2(r):
    r.enter_edit()
    klee_pick_softlight(r, "SoftLight01")
    r.quiet()
    r.step("sel-SoftLight01")
    for i in range(2):
        p = r.pick_album("AS1")
        try:
            r.ls.wait(r"hierarchy hierarchy", p, 20)
        except TimeoutError:
            dv.log("  没等到 hierarchy 回调")
        r.quiet()
        r.step("sel-AS1-%d" % (i + 1))
    p = r.pick_album("AS2")
    try:
        r.ls.wait(r"hierarchy hierarchy", p, 20)
    except TimeoutError:
        dv.log("  没等到 hierarchy 回调")
    r.quiet()
    r.step("sel-AS2")
    r.exit_edit()


def s_S3(r):
    r.enter_edit()
    r.pick_album("AS5a")
    time.sleep(2)
    r.quiet(2.0, 12)
    r.step("sel-AS5a")
    dv.tap_node(dv.wait_node(desc="动态"))
    r.quiet()
    r.step("to-static")
    dv.tap_node(dv.wait_node(desc="静态"))
    r.quiet()
    r.step("to-dynamic")
    r.exit_edit()


# ---------- 点景深按钮的开关方向（整链 A/B，对照包为 origin/master-x；评审 MJ-1、MN-2） ----------
# 切片 A 起，点景深的开或关按 hierarchyStatus 计算，原来按按钮选中态翻转。
# 两者只在 onlySet=true 写入（不刷新按钮）之后可能不一致，下面的会话都在这类写入之后立刻点景深。
def tap_depth(r, name):
    """点景深；弹出提示框时记录文字并点确认，两个包处理一致。"""
    p = r.tap_hierarchy()
    time.sleep(1.2)
    ns = dv.layout()
    b = dv.find(ns, rid="button1")
    if b:
        t = dv.find(ns, rid="alertTitle") or dv.find(ns, rid="message")
        dv.mark("STEP %s dialog %s / %s" % (r.sess, t[0].get("text") if t else "", b[0].get("text")))
        dv.tap_node(b[0])
        time.sleep(1.0)
    r.quiet(2.0, 12)
    r.step(name)
    return p


def s_V1(r):
    # 准备（prep_chain.py v1-prep）：当前模板加「模糊效果」、景深关并应用，主体缓存改名 → 进入时重新抠图，
    # 抠图结果按带效果进入写 USER_CLOSE onlySet=true（CASE-246），按钮不刷新，然后点景深两次
    r.enter_cross()
    r.step("cross")
    p = r.ls.pos()
    r.custom()
    try:
        r.ls.wait(r"hierarchy hierarchy", p, 25)
    except TimeoutError:
        dv.log("  25s 内没有进入时抠图结果")
    r.quiet(2.0, 12)
    r.step("edit-shader-segmented")
    tap_depth(r, "tap-1")
    tap_depth(r, "tap-2")
    r.exit_edit()


def s_V2(r):
    # 人物动态照片切静态（写 USER_OPEN，前面有 VIDEO_* 残留）后立刻点景深两次
    r.enter_edit()
    p = r.pick_album("AS5a")
    r.ls.wait(r"produceCallback: .*mode=12", p, 20)
    r.quiet()
    r.step("sel-AS5a")
    dv.tap_node(dv.wait_node(desc="动态"))
    r.quiet()
    r.step("to-static")
    tap_depth(r, "tap-1")
    tap_depth(r, "tap-2")
    r.exit_edit()


def s_V3(r):
    # 十字楼推荐模板进入（没有抠图结果，写 DISABLE onlySet=true）后点景深
    r.enter_cross()
    r.step("cross")
    for _ in range(8):
        t = dv.find(dv.layout(), rid="kg_tv_title")
        if t and t[0].get("text") == "人文影像":
            break
        dv.sh("input swipe 610 2000 610 700 300")
        time.sleep(2.5)
    else:
        raise TimeoutError("没找到「人文影像」楼层")
    r.custom()
    r.step("edit-recommend")
    tap_depth(r, "tap-1")
    r.exit_edit()


def s_V4(r):
    # 视频生成景深成功后：切菱形时钟再切回（MN-2：视频下切时钟），再点景深两次（视频已有景深资源时切换）
    r.enter_edit()
    p = r.pick_album("AS3")
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    p = r.tap_hierarchy()
    r.ls.wait(r"DepthVideoDiag onDepthVideoProduced", p, 40)
    r.quiet()
    r.step("produced")
    r.clock_panel("时钟")
    dv.tap_node(dv.wait_node(desc="菱形时间")); r.quiet()
    r.step("clock-rhombus")
    dv.tap_node(dv.wait_node(desc="经典锁屏MAX")); r.quiet()
    r.step("clock-back")
    r.close_panel()
    tap_depth(r, "tap-1")
    tap_depth(r, "tap-2")
    r.exit_edit()


def s_V5(r):
    # 无主体横拍动态照片切静态（DISABLE）后点景深
    r.enter_edit()
    p = r.pick_album("AS5b")
    wait_ff(r, p, 2)
    r.quiet(1.0, 4)
    dv.tap_node(dv.wait_node(desc="动态"))
    r.quiet()
    r.step("to-static")
    tap_depth(r, "tap-1")
    r.exit_edit()


def s_V6(r):
    # 无蒙版预置图（抠图不可用）后点景深
    r.enter_edit()
    r.pick_preset("柔光", 2)
    time.sleep(2)
    r.quiet()
    r.step("sel-AS8")
    tap_depth(r, "tap-1")
    r.exit_edit()


def s_V7(r):
    # 进入当前模板后不等稳定立刻点景深（进入恢复写的是 onlySet=true），再点一次
    r.enter_cross()
    r.step("cross")
    p = r.ls.pos()
    dv.tap_node(dv.wait_node(rid="kg_tv_custom"))
    r.ls.wait(r"loadTemplateData: source=", p, 15)
    dv.wait_node(rid="kg_function_button_hierarchy", timeout=15)
    tap_depth(r, "tap-1-early")
    tap_depth(r, "tap-2")
    r.exit_edit()


def s_V8(r):
    # 用户真实路径：锁屏长按 → 自定义锁屏 → 十字楼 → 当前模板（模板带效果、保留已保存的抠图）→ 点景深两次。
    # 进入恢复写 onlySet=true（Load.Static），点击方向的检查和场景22 相同，但不需要改模板缓存
    r.enter_cross_from_lock()
    r.step("cross")
    r.custom()
    r.step("edit")
    tap_depth(r, "tap-1")
    tap_depth(r, "tap-2")
    r.exit_edit()


# ---------- 画报开着时各入口的景深按钮（S3 可用性收口） ----------
# 只看不点：每个入口进编辑页后把底部按钮写成 STEP 标记（进 A/B 比较）并截图。
# 画报由人按 depth-scenes.md 先打开，脚本不改设备设置。
GL_HISTORY = int(os.environ.get("DV_GL_HISTORY", "2"))  # 每个入口最多看几个历史模板
GL_FLOORS = [x for x in os.environ.get("DV_GL_FLOORS", "").split(",") if x]  # 空 = 所有楼层
GL_WP = SEL.get("gl_wp", [["历史壁纸", 1], ["柔光", 1], ["经典风光", 1], ["萌宠", 1]])
PERSONALIZE_CMD = SEL.get("personalize_cmd", "am start -f 0x10008000 -n "
                          "com.android.thememanager/.settings.personalize.activity.PersonalizeActivity")


def _size():
    w, h = re.findall(r"(\d+)x(\d+)", dv.sh("wm size"))[-1]
    return int(w), int(h)


def bar(r, name, title=None):
    """记录编辑页底部按钮：STEP <会话> btn-<name> depth=<none|无障碍属性/状态> <按钮列表>。
    景深按钮在无障碍树里亮着时也只有 FOCUSABLE，置灰与否看截图和 BTN 日志。标记只能用 ASCII。"""
    dv.wait_node(rid="kg_btn_editor_cancel", timeout=20)
    r.quiet(2.0, 12)
    btn = {n["resource-id"].rsplit("kg_function_button_", 1)[1]: n for n in dv.layout()
           if "kg_function_button_" in n.get("resource-id", "")}
    h = btn.get("hierarchy")
    depth = "%s/%s" % (",".join(h.get("interactions", [])), ",".join(h.get("state", []))) if h else "none"
    dv.mark("STEP %s btn-%s depth=%s %s" % (r.sess, name, depth, ",".join(sorted(btn))))
    r.step(name)
    if title:
        r.steps[-1]["title"] = title
    dv.log("  %s %s depth=%s" % (name, title or "", depth))


def _next_card():
    """十字楼当前楼层向左滑到下一张；右边没有卡片时返回 False。"""
    ns = dv.layout()
    cy = dv.find(ns, rid="kg_tv_custom")[0].center[1]  # 「自定义」在当前卡片下沿
    w, _ = _size()
    row = []
    for c in dv.find(ns, rid="kg_template_click_area"):
        x1, y1, x2, y2 = dv.bounds(c)
        if y2 - y1 > 500 and y1 < cy < y2 + 200:  # 当前楼层这一行；下一层只在底部露出一截
            row.append(c)
    mid = [c for c in row if abs(c.center[0] - w // 2) < w // 10]
    if not mid or not [c for c in row if c.center[0] > mid[0].center[0] + w // 4]:
        return False
    y = mid[0].center[1]
    dv.sh("input swipe %d %d %d %d 300" % (w * 74 // 100, y, w * 25 // 100, y))
    time.sleep(2.0)
    return True


def s_GL1(r):
    # 场景30：锁屏长按 → 自定义锁屏 → 十字楼「我的搭配」当前模板，再向左滑看历史模板（取消后十字楼停在原位置）
    r.enter_cross_from_lock()
    r.step("cross")
    for i in range(GL_HISTORY + 1):
        if i and not _next_card():
            dv.log("  没有更多历史模板")
            break
        r.custom("kg_btn_editor_cancel")
        bar(r, "mine%d" % i)  # mine0 = 当前模板
        r.exit_edit(step=False)


def s_GL2(r):
    # 场景31：同样进十字楼，逐层上滑，每层进中间那张预置模板（楼层名写进 steps.json）
    r.enter_cross_from_lock()
    r.step("cross")
    w, h = _size()
    seen = []
    for _ in range(12):
        dv.sh("input swipe %d %d %d %d 300" % (w // 2, h * 3 // 4, w // 2, h * 26 // 100))
        time.sleep(2.5)
        t = dv.find(dv.layout(), rid="kg_tv_title")
        title = t[0].get("text") if t else ""
        if not title or title in seen:
            break
        seen.append(title)
        if GL_FLOORS and title not in GL_FLOORS:
            continue
        r.custom("kg_btn_editor_cancel")
        bar(r, "floor%d" % len(seen), title)
        r.exit_edit(step=False)


def s_GL3(r):
    # 场景32：设置·系统个性化，点当前模板卡片；再向左滑看历史模板（历史页有「删除」，不要点）
    dv.sh(PERSONALIZE_CMD)
    cy = dv.wait_node(rid="view_pager", timeout=15).center[1]
    time.sleep(1.5)
    w, _ = _size()
    for i in range(GL_HISTORY + 1):
        if i:
            dv.sh("input swipe %d %d %d %d 300" % (w * 78 // 100, cy, w * 20 // 100, cy))
            time.sleep(1.5)
            if not dv.find(dv.layout(), rid="template_delete_button"):
                dv.log("  没有更多历史模板")
                break
        p = r.ls.pos()
        dv.tap_node(dv.wait_node(rid="template_keyguard_container"))
        r.ls.wait(r"loadTemplateData: source=", p, 20)
        r.ls.refresh_pid()
        bar(r, "personalize%d" % i)  # personalize0 = 当前模板
        r.exit_edit(step=False)
        dv.wait_node(rid="view_pager", timeout=10)


def s_GL4(r):
    # 场景33：设置·系统个性化·壁纸页，各分组第 N 张 → 「将壁纸用于」选「锁屏」→ 编辑页。
    # 画报开着等情况不弹框，直接以「锁屏和桌面」进入（日志 showDialog: … result=DIRECT_ALL）
    dv.sh(PERSONALIZE_CMD)
    dv.tap_node(dv.wait_node(rid="wallpaper_item", timeout=15))
    dv.wait_node(rid="tv_group_title", timeout=15)
    time.sleep(1.0)
    for i, (group, idx) in enumerate(GL_WP):
        p = r.ls.pos()
        dv.picker_pick(group, idx)
        end = time.time() + 25  # 动态壁纸先做视频检查，弹框要十几秒
        while time.time() < end:
            ns = dv.layout()
            if dv.find(ns, rid="kg_btn_editor_cancel"):
                break
            s = dv.find(ns, rid="text1", text="锁屏")
            if s:
                dv.tap_node(s[0])
                break
            time.sleep(0.8)
        r.ls.wait(r"loadTemplateData: source=", p, 20)
        r.ls.refresh_pid()
        bar(r, "wallpaper%d" % i, "%s 第%d个" % (group, idx))
        r.exit_edit(step=False)
        dv.wait_node(rid="tv_group_title", timeout=10)


SESSIONS = {k[2:]: v for k, v in globals().items() if k.startswith("s_")}
MUST = list("ABCDEFGHIJKL")
EXT = list("MNQ")
TOGGLE = ["V2", "V3", "V4", "V5", "V6", "V7", "V8"]  # V1 要改当前模板缓存，单独跑

# 命中断言：B、C 两轮都要满足（正则子序列，见 verify-plan 第 4 节；按 12-14 标定结果修正）
ASSERTS = {
    "A": [["^LOAD cross_match", r"^CHL 20000", r"^W 1 onlySet=true"],
          [r"^SEL type=image .*mattingMode=1", r"^CB doGlass=true", r"^HIER true", r"^W 1 ", r"^O40 subject=obj", r"^W 1 ", r"^O40 subject=obj"],
          [r"^SEL type=image .*mattingMode=1", r"^CB doGlass=true", r"^HIER true", r"^W 1 ", r"^O40", r"^W 1 ", r"^O40",
           r"^SEL type=image", r"^HIER false", r"^W 0 "],
          [r"^SEL type=image .*mattingMode=2", r"^W 1 ", r"^O40"]],
    "B": [[r"^SEL type=video videoType=0", r"^W 0 ", r"^W 6 "], [r"^FF ", r"^FF ", r"^FF "], [r"^PRODUCED", r"^W 5 "]],
    "C": [[r"^PSTART", r"^PROD mode=12 code=0 pts=1000", r"^W 6 "]],
    "C2": [[r"^PSTART"]],
    "D": [[r"^PSTART", r"^DISC", r"^INTR", r"^W 6 "]],
    "E": [[r"^SEL type=video videoType=2", r"^W 6 ", r"^PROD mode=12 code=0 pts=6", r"^W 6 ", r"^W 0 "],
          [r"^W 1 ", r"^REC clearAllRecord"], [r"^REC clearAllRecord"]],
    "F": [[r"^SEL type=video", r"^FF ", r"^CHK is horizontal video", r"^W 0 "]],
    "G": [[r"^SEL type=video videoType=2"], [r"^W 0 "]],
    "H": [[r"^SEL type=video"]],
    "I": [[r"^LOAD cross_recommend", r"^CHL 0", r"^W 0 onlySet=true"]],
    "J": [[r"^LOAD ", r"^W 0 ", r"^W 6 "]],
    "K": [[r"^FILTER id=30000", r"^W 2 "], [r"^FILTER id=0", r"^W 1 "]],
    "L": [[r"^W 2 ", r"^W 1 ", r"^W 3 "], [r"^CLOCK all_in_one.*rhombus", r"^W 2 "]],
    "M": [[r"^CLOCK .*rhombus", r"^W 2 "], [r"^SEL type=image .*mattingMode=2", r"^W 2 "], [r"^HIER true", r"^W 2 "]],
    "N": [[r"^SEL type=image .*mattingMode="]],
    "T": [[r"^SEL type=video videoType=0 .*res=wallpaper_BK.mp4", r"^W 0 ", r"^PRESET true", r"^W 0 "]],
    "O0": [[r"^CB .*fromInit=true", r"^HIER false due to settings value", r"^W 0 "]],
    "O1": [[r"^CB .*fromInit=true", r"^HIER true", r"^W 1 onlySet=false"]],
    "S1": [[r"^LOAD cross_match", r"^CB .*fromInit=true"]],
    "S2": [[r"^SEL type=image .*mattingMode=2", r"^W 1 "], [r"^SEL type=image .*mattingMode=1", r"^CB doGlass=true", r"^HIER true", r"^W 1 "]],
    "S3": [[r"^SEL type=video videoType=2"], [r"^W 1 ", r"^REC clearAllRecord"]],
    "Q": [],
    "V1": [[r"^CB .*fromInit=true", r"^HIER ", r"^W 2 onlySet=true"]],
    "V2": [[r"^SEL type=video videoType=2"], [r"^W 1 ", r"^REC clearAllRecord"]],
    "V3": [[r"^LOAD cross_recommend", r"^W 0 onlySet=true"]],
    "V4": [[r"^PRODUCED", r"^W 5 "], [r"^CLOCK .*rhombus"]],
    "V5": [[r"^SEL type=video videoType=2"], [r"^W 0 "]],
    "V6": [[r"^SEL type=image .*mattingMode="]],
    "V7": [[r"^LOAD cross_match"]],
    "V8": [[r"^LOAD cross_match", r"^W \d onlySet=true"]],
    # 画报入口：只断言走到了编辑页并记下按钮；有没有景深按钮看 STEP btn-… 行，A/B 时进 P1
    "GL1": [[r"^LOAD ", r"^STEP btn-mine0 "]],
    "GL2": [[r"^LOAD ", r"^STEP btn-floor1 "]],
    "GL3": [[r"^LOAD ", r"^STEP btn-personalize0 "]],
    "GL4": [[r"^LOAD ", r"^STEP btn-wallpaper0 "]],
}
# C 轮专有断言：写入前的 dispatch（只在 C 检查）
C_ASSERTS = {
    "A": [r"^D Static\(isDepth=true\)", r"^D Result\(", r"^D GlassResult\(", r"^D MaskResult\("],
    "B": [r"^D NotImageOrLivePhoto", r"^D Video\(", r"^D Produced"],  # SourceChecked(passed=true) 不写状态时评审后不再打日志
    "C": [r"^D Interrupted"],
    "D": [r"^D Interrupted"],
    "E": [r"^D Video\(", r"^D Interrupted", r"^D AiUnsupported", r"^D VideoToImage\(hasSubject=true"],
    "F": [r"^D SourceChecked\(passed=false"],
    "G": [r"^D VideoToImage\(hasSubject=false"],
    "I": [r"^D NoSegment"],
    "J": [r"^D WallpaperUnsupported", r"^D Video\("],
    "K": [r"^D FilterUnsupportedSelected", r"^D FilterOriginSelected"],
    "L": [r"^D UserToggle", r"^D AvoidResult", r"^D TemplateSwitch"],
    "M": [r"^D MaskResult\(.*depthEnabled=false", r"^D Result\(.*depthEnabled=false", r"^D VideoToImage\(.*depthEnabled=false"],
    "T": [r"^D NotImageOrLivePhoto", r"^D Video\(.*depthAllowed=false"],
    "O0": [r"^D Result\(.*blockedBySettings=true"],
    "O1": [r"^D Result\(.*blockedBySettings=false"],
    "S2": [r"^D MaskResult\(", r"^D Result\(", r"^D GlassResult\("],
    "S3": [r"^D Video\(.*depthAllowed=false", r"^D VideoToImage\("],
    "V1": [r"^D Result\(.*initWithShader=true", r"^D UserToggle"],
    "V2": [r"^D VideoToImage\(hasSubject=true"],  # 切静态后避让结果为遮挡过多，按钮置灰，点击不走 UserToggle
    "V4": [r"^D Produced", r"^D UserToggle"],
    "V7": [r"^D UserToggle"],
    "V8": [r"^D Static\(", r"^D UserToggle"],
}


def run_session(r, name):
    r.sess = name
    r.n = 0
    dv.log("== 会话 %s" % name)
    dv.prep()
    if name in COLD_AI:
        # 让 AI 视频分割每次都走冷启动的完整路径（会发进度回调、弹进度框），两轮条件一致
        dv.su("pkill -f com.xiaomi.aiservice:videoSegment")
        time.sleep(1)
    dv.mark("BEGIN %s" % name)
    t0 = time.time()
    try:
        SESSIONS[name](r)
        ok = True
        err = None
    except Exception as e:
        ok, err = False, "%s: %s" % (type(e).__name__, e)
        dv.log("  失败：", err)
        try:
            r.step("error")
        except Exception:
            pass
    dv.mark("END %s" % name)
    time.sleep(0.5)
    dv.sh("input keyevent 3")
    return {"session": name, "ok": ok, "err": err, "sec": round(time.time() - t0, 1)}


def cmd_run(argv):
    rnd, which = argv[0], argv[1]
    names = MUST if which == "must" else EXT if which == "ext" else TOGGLE if which == "toggle" else which.split(",")
    r = Run(rnd)
    if not os.path.exists(os.path.join(r.dir, "capturing")):
        dv.cap_start(rnd)
        open(os.path.join(r.dir, "capturing"), "w").close()
    dv.snap(os.path.join(r.dir, "snap-%s.json" % time.strftime("%H%M%S")))
    r.ls = dv.LogStream()
    time.sleep(1)
    res = []
    try:
        for n in names:
            res.append(run_session(r, n))
            with open(os.path.join(r.dir, "steps.json"), "a", encoding="utf-8") as f:
                for s in r.steps:
                    f.write(json.dumps(s, ensure_ascii=False) + "\n")
            r.steps = []
    finally:
        r.ls.close()
    with open(os.path.join(r.dir, "sessions.json"), "a", encoding="utf-8") as f:
        for x in res:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for x in res:
        print(x)


def cmd_pull(argv):
    rnd = argv[0]
    d = os.path.join(RUNS, rnd)
    dv.cap_stop()
    dv.cap_pull(rnd, os.path.join(d, "log"))
    if os.path.exists(os.path.join(d, "capturing")):
        os.remove(os.path.join(d, "capturing"))


def cmd_extract(argv):
    d = os.path.join(RUNS, argv[0], "log")
    S = trace.extract(d)
    for k, v in S.items():
        print("%-4s pids=%s tokens=%d crash=%d" % (k, sorted(v["pids"]), len(v["tokens"]), len(v["crash"])))
        for t in v["tokens"]:
            print("     %s %s" % (t[0], t[1][:150]))


def cmd_compare(argv):
    b, c = argv[0], argv[1]
    out = os.path.join(dv.VERIFY, "ab", DEV, "%s_vs_%s" % (b, c))
    rows = compare.compare(os.path.join(RUNS, b, "log"), os.path.join(RUNS, c, "log"), ASSERTS, out, C_ASSERTS)
    compare.print_rows(rows)
    print("输出：", out)
