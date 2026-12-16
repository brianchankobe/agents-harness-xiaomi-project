"""切片 C 同机 A/B 差分验证工具（见 ../verify-plan.md）。

用法：
  python dv.py lay [正则]              列出当前界面节点（id | text | desc | center）
  python dv.py tap X Y | taprid ID | taptext 文本
  python dv.py shot 名字
  python dv.py prep                    会话隔离：杀编辑器、清抠图缓存、亮屏解锁回桌面
  python dv.py snap 输出文件           设置快照
  python dv.py cap-start 轮次 | cap-stop
  python dv.py run 轮次 会话[,会话]    跑会话（scenarios.py）
  python dv.py extract 轮次            日志 → token
  python dv.py compare 设备            逐会话比较 B、C
环境变量 DV_SERIAL 指定设备，默认 3f33bdd5。
"""
import json, os, re, subprocess, sys, threading, time, collections

SERIAL = os.environ.get("DV_SERIAL", "3f33bdd5")
HERE = os.path.dirname(os.path.abspath(__file__))
# 工作目录：runs/、ab/、shots/、selectors/ 都放在这里。默认当前目录，可用 DV_WORKDIR 指定（通常是 <问题工作目录>/verify）
VERIFY = os.path.abspath(os.environ.get("DV_WORKDIR", os.getcwd()))
PKG = "com.miui.aod"
EDITOR_PROC = "com.miui.aod:keyguardeditor"
SHOT_DISPLAY = {"3f33bdd5": "4630946949513469331", "d138bc7e": "4630946613696834195",
                "XCXKUOSWBYBIUWZP": "4627039422300187648"}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def adb(*args, timeout=60, check=False):
    out = _run_capture(["adb", "-s", SERIAL, *args], timeout).decode("utf-8", "replace")
    return out


def sh(cmd, timeout=60):
    return adb("shell", cmd, timeout=timeout)


def su(cmd, timeout=60):
    # pandora 的 su 是 AOSP 版本：su <uid> <命令>；整条命令写成脚本再执行，避免多层引号
    import tempfile
    f = os.path.join(tempfile.gettempdir(), "dv_su.sh")
    with open(f, "w", newline="\n") as fh:
        fh.write(cmd + "\n")
    adb("push", f, "/data/local/tmp/dv_su.sh")
    return adb("shell", "su", "0", "sh", "/data/local/tmp/dv_su.sh", timeout=timeout)


def start_editor():
    # master-x e8272a540 起，shell 拉起编辑器要带 is_adb=adb，否则 untrusted real caller 直接 finish
    # --activity-clear-task：上一个会话残留在编辑器任务栈里的相册选择页等会挡住入口
    return sh("am start -f 0x10008000 -n %s/com.miui.keyguard.editor.EditorActivity "
              "--es launched_from_package systemui --es is_adb adb" % PKG)


# ---------- 界面 ----------
class Node(dict):
    @property
    def center(self):
        x, y = re.findall(r"\d+", self["center"])
        return int(x), int(y)


def _run_capture(cmd, timeout):
    """Windows 上 android.exe 会起子进程并继承管道，subprocess.run 超时后仍会卡在读管道；
    改为输出到临时文件，超时用 taskkill /T 杀整棵进程树。"""
    import tempfile
    fd, path = tempfile.mkstemp(suffix=".out")
    try:
        with os.fdopen(fd, "wb") as fh:
            p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.DEVNULL)
            try:
                p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
                raise TimeoutError("命令超时：%s" % " ".join(cmd))
        with open(path, "rb") as fh:
            return fh.read()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def layout(retry=3):
    out = b""
    for _ in range(retry):
        try:
            out = _run_capture(["android", "layout", "--device", SERIAL, "--flat", "--no-idle"], 30)
        except TimeoutError as e:
            log("  layout 超时，重试", e)
            out = b""
        if out.strip():
            break
        time.sleep(1)

    class R:
        stdout = out
    r = R()
    try:
        txt = r.stdout.decode("utf-8")
    except UnicodeDecodeError:
        txt = r.stdout.decode("gbk", "replace")  # Windows 上 android CLI 按系统代码页输出
    data = json.loads(txt or "[]")
    nodes = []
    for win in data:
        for n in win.get("content", []):
            n = Node(n)
            n["_win"] = win.get("window-title", "")
            nodes.append(n)
    return nodes


def fmt(n):
    rid = n.get("resource-id", "").split(":id/")[-1]
    return "%s | %s | %s | %s | %s" % (rid, n.get("text", ""), n.get("content-desc", ""), n["center"],
                                      ",".join(n.get("interactions", [])))


def find(nodes, rid=None, text=None, desc=None, regex=False):
    def ok(v, want):
        if want is None:
            return True
        if v is None:
            return False
        return re.search(want, v) is not None if regex else v == want
    out = []
    for n in nodes:
        r = n.get("resource-id", "")
        if rid is not None and not (r == rid or r.endswith(":id/" + rid)):
            continue
        if ok(n.get("text"), text) and ok(n.get("content-desc"), desc):
            out.append(n)
    return out


def wait_node(timeout=15, **kw):
    end = time.time() + timeout
    while True:
        ns = find(layout(), **kw)
        if ns:
            return ns[0]
        if time.time() > end:
            raise TimeoutError("界面上没找到 %s" % kw)
        time.sleep(0.8)


def tap(x, y):
    sh("input tap %d %d" % (x, y))


def bounds(n):
    return tuple(int(v) for v in re.findall(r"-?\d+", n["bounds"]))


# 系统无障碍悬浮按钮（TalkBack 快捷入口）盖在屏幕右侧，落点在它里面时改点节点左侧
OBSTACLES = [(1063, 464, 1220, 621)]


def tap_node(n):
    x, y = n.center
    x1, y1, x2, y2 = bounds(n)
    for ox1, oy1, ox2, oy2 in OBSTACLES:
        if ox1 <= x <= ox2 and oy1 <= y <= oy2:
            if x1 < ox1 - 20:
                x = (x1 + ox1) // 2
            elif y2 > oy2 + 20:
                y = (oy2 + y2) // 2
            else:
                y = (y1 + oy1) // 2
    tap(x, y)


def shot(path):
    d = SHOT_DISPLAY.get(SERIAL)
    opt = ("-d %s " % d) if d else ""
    sh("rm -f /data/local/tmp/dv_shot.png; screencap %s-p /data/local/tmp/dv_shot.png" % opt)
    adb("pull", "/data/local/tmp/dv_shot.png", path)
    return path


# ---------- 壁纸选择器（ThemeManager AodThemeAndWallpaperPickerSettingActivity） ----------
PICKER_ACT = "AodThemeAndWallpaperPickerSettingActivity"


def focus():
    return sh("dumpsys window | grep mCurrentFocus").strip().splitlines()[-1]


def picker_items(title, max_swipes=10):
    """滚到分组 title，返回该分组下一行的缩略图节点（按 x 排序）。"""
    for _ in range(4):
        sh("input swipe 610 900 610 2300 200")
    time.sleep(1.5)
    for _ in range(max_swipes):
        ns = layout()
        t = find(ns, rid="tv_group_title", text=title)
        if t:
            ty = t[0].center[1]
            titles = sorted(n.center[1] for n in find(ns, rid="tv_group_title") if n.center[1] > ty)
            nxt = titles[0] if titles else 99999
            items = [n for n in find(ns, rid="wallpaper_lazy_flag_root") if ty < n.center[1] < nxt]
            if items and ty < 1500:
                return sorted(items, key=lambda n: n.center[0])
        sh("input swipe 610 2000 610 1300 600")
        time.sleep(1.8)
    raise TimeoutError("选择器里没找到分组 %s" % title)


def picker_pick(title, idx):
    items = picker_items(title)
    n = [i for i in items if i.get("content-desc") == "第%d个" % idx]
    if not n:
        raise TimeoutError("分组 %s 没有第%d个：%s" % (title, idx, [i.get("content-desc") for i in items]))
    tap_node(n[0])


def exit_edit():
    """编辑页「取消 → 放弃」回到十字楼；没改动时取消会直接返回。"""
    tap_node(wait_node(rid="kg_btn_editor_cancel"))
    time.sleep(1.2)
    ns = layout()
    b = find(ns, rid="button1", text="放弃")
    if b:
        tap_node(b[0])
        time.sleep(1.5)
    wait_node(rid="kg_tv_custom", timeout=10)


def mark(text):
    sh("log -t DepthVerify '%s'" % text.replace("'", ""))


# ---------- 日志流（只用于等待和静止判断，不作为证据） ----------
class LogStream:
    """电脑端 logcat 流，只用于等待和静止判断。流断了（adb 重连等）会自动重开。"""

    def __init__(self):
        self.lines = []
        self.lock = threading.Lock()
        self.last_editor = time.time()
        self.editor_pid = None
        self.closed = False
        self._start()

    def _start(self):
        self.last_line = time.time()
        self.proc = subprocess.Popen(["adb", "-s", SERIAL, "logcat", "-v", "threadtime", "-T", "1",
                                      "-b", "main,system,crash"],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        threading.Thread(target=self._pump, args=(self.proc,), daemon=True).start()
        if not getattr(self, "_wd", None):
            self._wd = threading.Thread(target=self._watchdog, daemon=True)
            self._wd.start()

    def _watchdog(self):
        # 设备 logcat 一直有输出；15s 没有新行就认为流卡住，杀掉让 _pump 重开
        while not self.closed:
            time.sleep(3)
            if time.time() - self.last_line > 15:
                log("  logcat 流 15s 无输出，重开")
                self.last_line = time.time()
                try:
                    self.proc.kill()
                except Exception:
                    pass

    def _pump(self, proc):
        for raw in proc.stdout:
            self.last_line = time.time()
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            with self.lock:
                self.lines.append(line)
            p = line.split()
            if self.editor_pid and len(p) > 3 and p[2] == self.editor_pid:
                self.last_editor = time.time()
        if not self.closed:
            log("  logcat 流断开，重开")
            time.sleep(1)
            self._start()

    def pos(self):
        with self.lock:
            return len(self.lines)

    def refresh_pid(self):
        pid = sh("pidof %s" % EDITOR_PROC).strip().split()
        self.editor_pid = pid[0] if pid else None
        return self.editor_pid

    def wait(self, pattern, since=None, timeout=20, count=1):
        rx = re.compile(pattern)
        start = self.pos() if since is None else since
        end = time.time() + timeout
        while time.time() < end:
            with self.lock:
                hits = [i for i in range(start, len(self.lines)) if rx.search(self.lines[i])]
            if len(hits) >= count:
                return hits[count - 1] + 1
            time.sleep(0.2)
        raise TimeoutError("日志没等到 /%s/ x%d" % (pattern, count))

    def has(self, pattern, since):
        rx = re.compile(pattern)
        with self.lock:
            return any(rx.search(l) for l in self.lines[since:])

    def quiet(self, idle=1.5, maxwait=10):
        if not self.editor_pid:
            self.refresh_pid()
        end = time.time() + maxwait
        while time.time() < end:
            if time.time() - self.last_editor >= idle:
                return True
            time.sleep(0.2)
        return False

    def close(self):
        self.closed = True
        self.proc.kill()


# ---------- 会话隔离 ----------
def prep():
    # 编辑器用设备保护存储，filesDir 在 user_de 下（计划里写的 /data/user/0 不对）
    su("pkill -f %s; rm -rf /data/user_de/0/%s/files/segment /data/user/0/%s/files/segment"
       % (EDITOR_PROC, PKG, PKG))
    time.sleep(1)
    sh("input keyevent 224")
    time.sleep(0.5)
    sh("wm dismiss-keyguard")
    time.sleep(1.2)
    sh("input keyevent 3")
    time.sleep(1)
    st = sh("dumpsys window | grep -m1 isKeyguardShowing")
    left = sh("pidof %s" % EDITOR_PROC).strip()
    if "isKeyguardShowing=true" in st:
        raise RuntimeError("锁屏没解开：%s" % st.strip())
    if left:
        raise RuntimeError("编辑器进程还在：%s" % left)
    return st.strip()


SNAP_KEYS = [("global", "wallpaper_matting_support_2"), ("secure", "wallpaper_matting_support_2"),
             ("system", "wallpaper_matting_support_2"), ("global", "enable_video_depth"),
             ("secure", "enable_video_depth"), ("system", "enable_video_depth"), ("system", "font_scale"),
             ("secure", "ui_night_mode")]


def snap(path=None):
    d = {}
    for ns, k in SNAP_KEYS:
        d["%s/%s" % (ns, k)] = sh("settings get %s %s" % (ns, k)).strip()
    d["prop/ro.miui.region"] = sh("getprop ro.miui.region").strip()
    d["prop/incremental"] = sh("getprop ro.build.version.incremental").strip()
    d["night"] = sh("cmd uimode night").strip()
    d["pkg"] = re.findall(r"versionName=\S+|codePath=\S+", sh("dumpsys package %s" % PKG))[:2]
    w = sh("dumpsys activity service MiuiWallPaperControllerService 2>/dev/null | grep -m4 wallpaperType=")
    d["wallpaper"] = re.sub(r"\s+", " ", w).strip()[:600]
    if path:
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return d


# ---------- 采集 ----------
def cap_start(rnd):
    cap_stop()
    sh("rm -rf /sdcard/dv/%s; mkdir -p /sdcard/dv/%s; logcat -c" % (rnd, rnd))
    sh("setsid nohup logcat -v threadtime -b main,system,crash,events -f /sdcard/dv/%s/c.log "
       "-r 16384 -n 30 >/dev/null 2>&1 < /dev/null &" % rnd)
    time.sleep(1)
    mark("CAPSTART %s" % rnd)
    time.sleep(1)
    ps = sh("ps -A -o PID,ARGS | grep 'logcat -v threadtime' | grep -v grep")
    hit = sh("grep -c 'CAPSTART %s' /sdcard/dv/%s/c.log" % (rnd, rnd)).strip()
    if "/sdcard/dv/%s" % rnd not in ps or hit in ("", "0"):
        raise RuntimeError("采集没起来：ps=%r hit=%r" % (ps, hit))
    return ps.strip()


def cap_stop():
    sh("pkill -f 'logcat -v threadtime -b main,system,crash,events'")


def cap_pull(rnd, dst):
    os.makedirs(dst, exist_ok=True)
    adb("pull", "/sdcard/dv/%s/." % rnd, dst, timeout=300)


def main(argv):
    cmd = argv[0]
    if cmd == "lay":
        f = argv[1] if len(argv) > 1 else None
        for n in layout():
            s = fmt(n)
            if not f or re.search(f, s):
                print(s)
    elif cmd == "tap":
        tap(int(argv[1]), int(argv[2]))
    elif cmd == "taprid":
        tap_node(wait_node(rid=argv[1]))
    elif cmd == "taptext":
        tap_node(wait_node(text=argv[1]))
    elif cmd == "shot":
        os.makedirs(os.path.join(VERIFY, "shots"), exist_ok=True)
        print(shot(os.path.join(VERIFY, "shots", argv[1] + ".png")))
    elif cmd == "pick":
        picker_pick(argv[1], int(argv[2]))
    elif cmd == "editor":
        print(start_editor())
    elif cmd == "prep":
        print(prep())
    elif cmd == "snap":
        print(json.dumps(snap(argv[1] if len(argv) > 1 else None), ensure_ascii=False, indent=1))
    elif cmd == "cap-start":
        print(cap_start(argv[1]))
    elif cmd == "cap-stop":
        cap_stop()
    elif cmd in ("run", "extract", "compare", "report", "pull"):
        import importlib
        scenarios = importlib.import_module(os.environ.get("DV_PACK", "scenarios"))  # 场景包，默认景深
        getattr(scenarios, "cmd_" + cmd)(argv[1:])
    else:
        print(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:] or ["help"])
