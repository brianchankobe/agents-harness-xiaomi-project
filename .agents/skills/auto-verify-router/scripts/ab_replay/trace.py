"""设备日志 → 按会话切段的 token 序列（verify-plan.md 2.3）。"""
import glob, os, re

LINE = re.compile(r"^(\d\d-\d\d \d\d:\d\d:\d\d\.\d+)\s+(\d+)\s+(\d+)\s+([VDIWEF])\s+(.*?)\s*: (.*)$")
MARK = re.compile(r"^(BEGIN|END|STEP|PID) (\S+)(?: (.*))?$")
HEX = re.compile(r"@[0-9a-f]{5,}|\{[0-9a-f]{6,}\b|\b[0-9a-f]{16,}\b")


def norm(s):
    return HEX.sub("@#", s)


def tok(tag, msg):
    """返回 (类型, 内容) 或 None。"""
    m = re.search(r"update Hierarchy=(\d+) onlySet=(\w+) isSync=(\w+)", msg)
    if m and tag == "EditFragmentViewModel":
        return "W", "%s onlySet=%s isSync=%s" % m.groups()
    if tag.endswith("DepthController") and msg.startswith("dispatch "):
        return "D", norm(msg[len("dispatch "):])
    if msg.startswith("onEdited: 40, ") and tag.endswith("BaseTemplateView"):
        body = msg[len("onEdited: 40, "):]
        return "O40", ("subject=null" if body.startswith("null") else "subject=obj") + " " + body.split()[-1]
    if msg.startswith("onEdited: 30, WallpaperTypeInfo(") and tag.endswith("-BaseTemplateView"):
        f = dict(re.findall(r"\b(type|videoType|mattingMode|supportSubject|resourcePath)=([^,]*)", msg))
        rp = os.path.basename(f.get("resourcePath", ""))
        rp = re.sub(r"^[0-9a-f]{16,}", "<md5>", rp)
        rp = re.sub(r"livephoto_video_\d+", "livephoto_video_<ts>", rp)
        return "SEL", "type=%s videoType=%s mattingMode=%s supportSubject=%s res=%s" % (
            f.get("type"), f.get("videoType"), f.get("mattingMode"), f.get("supportSubject"), rp)
    if msg.startswith("updateHierarchyButton:"):
        return "BTN", msg.split(":", 1)[1].strip()
    if "TemplateChangeRecorder" in tag:
        return "REC", norm(re.sub(r"=\{.*", "={…}", msg))
    m = re.match(r"loadTemplateData: source=(\S+)", msg)
    if m:
        return "LOAD", m.group(1)
    m = re.match(r"createHierarchyLayer: (.*)", msg)
    if m:
        v = m.group(1)
        if v == "init close" or v.startswith("depth not enabled"):
            return "CHLX", v  # 已知文案差异，不参与 P1，单独核对次数
        return "CHL", v
    if msg.startswith("doCallBack "):
        f = dict(re.findall(r"\b(doGlass|fromInit)=(\w+)", msg))
        return "CB", "doGlass=%s fromInit=%s" % (f.get("doGlass"), f.get("fromInit"))
    if msg.startswith("hierarchy hierarchy "):
        return "HIER", msg[len("hierarchy hierarchy "):]
    if msg.endswith(":EVENT_FIRST_FRAME") and "BaseTemplateView::" in msg:
        return "FF", msg.split("::")[1].split(":")[0]
    if msg.startswith("checkVideo: "):
        return "CHK", msg[len("checkVideo: "):]
    if msg.startswith("dispatchCheckResult: "):
        return "CHK", "result " + msg.split("=", 1)[1].strip()
    if msg.startswith("DepthVideoDiag produceCallback:"):
        f = dict(re.findall(r"\b(mode|code|pts)=(-?\d+)", msg))
        return "PROD", "mode=%s code=%s pts=%s" % (f.get("mode"), f.get("code"), f.get("pts"))
    if msg.startswith("DepthVideoDiag onDepthVideoProduced"):
        return "PRODUCED", ""
    if msg.startswith("DepthVideoDiag produceDepthVideo: reset output folder"):
        return "PSTART", ""
    if msg == "dismissDepthVideoProgressDialogOnInterrupt":
        return "INTR", ""
    if msg == "onServiceDisconnected" and "ImageSegmentHandler" in tag:
        return "DISC", ""
    if msg.startswith("[DepthAvoid] hierarchyEnable changed:"):
        return "AVOID", msg.split(":", 1)[1].split(",")[0].strip()
    m = re.match(r"update wallpaper filter id=(\S+) onlySet=(\w+)", msg)
    if m:
        return "FILTER", "id=%s onlySet=%s" % m.groups()
    if msg.startswith("switchClockTemplate:"):
        return "CLOCK", norm(msg.split(":", 1)[1].strip())[:160]
    if msg.startswith("TYPE_WALLPAPER_SELECTED: presetVideoDepthBlocked="):
        return "PRESET", msg.split("=", 1)[1].split(",")[0]
    return None


def read_lines(d):
    files = sorted(glob.glob(os.path.join(d, "c.log*")), key=lambda p: (-int(p.rsplit(".", 1)[1]) if p[-1].isdigit() else 0))
    # logcat -r 轮转：c.log.NN 越大越旧，c.log 最新
    files = sorted([f for f in files if f[-1].isdigit()], key=lambda p: -int(p.rsplit(".", 1)[1])) + \
        [f for f in files if not f[-1].isdigit()]
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                yield line.rstrip("\n")


def extract(d):
    """返回 {会话: {"tokens": [...], "pids": set, "crash": [...], "lines": n}}。"""
    sessions = {}
    cur = None
    editor_pids = set()
    for line in read_lines(d):
        m = LINE.match(line)
        if not m:
            continue
        ts, pid, tid, lvl, tag, msg = m.groups()
        if tag == "DepthVerify":
            mm = MARK.match(msg)
            if not mm:
                continue
            kind, name, rest = mm.groups()
            if kind == "BEGIN":
                n, i = name, 2
                while n in sessions:
                    n = "%s#%d" % (name, i)
                    i += 1
                cur = sessions.setdefault(n, {"tokens": [], "pids": set(), "crash": [], "raw": []})
            elif kind == "END":
                cur = None
            elif kind == "PID" and cur is not None:
                cur["pids"].add(rest.strip())
                editor_pids.add(rest.strip())
            elif kind == "STEP" and cur is not None:
                cur["tokens"].append(("STEP", rest or "", tid))
            continue
        if "am_proc_start" in tag and "com.miui.aod:keyguardeditor" in msg:
            p = re.findall(r"\[\d+,(\d+),", msg)
            if p:
                editor_pids.add(p[0])
                if cur is not None:
                    cur["pids"].add(p[0])
        if cur is None:
            continue
        if tag in ("am_crash", "am_anr") and "com.miui.aod" in msg:
            cur["crash"].append("%s %s" % (tag, msg[:200]))
        if lvl == "E" and tag == "AndroidRuntime" and ("FATAL" in msg or "Process: com.miui.aod" in msg):
            cur["crash"].append("%s %s" % (tag, msg[:200]))
        if pid not in editor_pids:
            continue
        t = tok(tag, msg)
        if t:
            cur["tokens"].append((t[0], t[1], tid))
            cur["raw"].append(line)
    return sessions
