#!/usr/bin/env python3
"""锁屏编辑器 EditorActivity 内存泄漏复现（MTBF 链 A / 链 C）。

用法:
  python3 repro.py run A [--serial X] [--out DIR] [--tries 3] [--timing 0.30] [--wait 0.15] [--anim-off] [--force-stop]
  python3 repro.py run C [--serial X] [--out DIR] [--tries 3] [--timing 0.21] [--wait 0.50] [--no-force-stop]
  python3 repro.py check <hprof> [A|C|all]

链 A: DeviceScreenshotHelper.takeCaptureForMultiScreenMode 的 5s daemon 经 CoroutineExceptionHandler
      -> MainFragment -> EditorActivity，Activity 销毁后 daemon 未被取消。
链 C: TemplatePreviewView.alphaHideAnimationLayer 的 Folme TransitionListener 强引用 View -> EditorActivity，
      动画结束会释放，属短时有界滞留（需在动画结束前 dump）。
"""
import argparse
import collections
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hprof_lite import Hprof  # noqa: E402

PKG = "com.miui.aod"
PROC = "com.miui.aod:keyguardeditor"
ACT = "com.miui.aod/com.miui.keyguard.editor.EditorActivity"
ACT_CLS = "com.miui.keyguard.editor.EditorActivity"
DAEMON = "com.miui.keyguard.editor.utils.DeviceScreenshotHelper$takeCaptureForMultiScreenMode$2$daemon$1"
RUNNABLE = "kotlinx.coroutines.android.HandlerContext$scheduleResumeAfterDelay$$inlined$Runnable$1"
LISTENER = "com.miui.keyguard.editor.homepage.view.TemplatePreviewView$alphaHideAnimationLayer$1"
HOLDER = "com.miui.keyguard.editor.homepage.view.adapter.MyTemplateViewHolder"
HOLDER_LISTENER = "com.miui.keyguard.editor.homepage.view.adapter.MyTemplateViewHolder$switchHomeLayer$animConfig$1"

DEFAULTS = {
    "A": {"timing": 0.30, "wait": 0.15, "force_stop": False},
    "C": {"timing": 0.21, "wait": 0.50, "force_stop": True},
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def adb(serial, args, timeout=120):
    cmd = ["adb", "-s", serial] + args
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def sh(serial, cmd, timeout=120):
    return adb(serial, ["shell", cmd], timeout=timeout)


def adb_noserial(args):
    p = subprocess.run(["adb"] + args, capture_output=True, text=True, timeout=60)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def pick_serial(arg):
    if arg:
        return arg
    env = os.environ.get("DV_SERIAL")
    if env:
        return env
    rc, out = adb_noserial(["devices"])
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0]
    raise SystemExit("未找到设备：用 --serial 或环境变量 DV_SERIAL 指定")


def ensure_root(serial):
    rc, out = sh(serial, "id")
    if "uid=0" in out:
        return
    log("adb 不是 root，尝试 adb root ...")
    adb(serial, ["root"])
    time.sleep(1.0)
    rc, out = sh(serial, "id")
    if "uid=0" not in out:
        raise SystemExit("需要 root 才能 am dumpheap（ro.debuggable=1 + adb root，或设备有 su）")


def get_setting(serial, key):
    rc, out = sh(serial, "settings get global %s" % key)
    return out.strip()


def set_setting(serial, key, val):
    if val in ("", "null"):
        sh(serial, "settings delete global %s" % key)
    else:
        sh(serial, "settings put global %s %s" % (key, val))


def tmp_anim_off(serial):
    """临时把窗口/过渡动画缩放设为 0（放大 destroy 抢在截图完成前的时间窗）。返回用于恢复的原始值。"""
    saved = {k: get_setting(serial, k) for k in ("window_animation_scale", "transition_animation_scale")}
    for k, v in saved.items():
        log("backup %s=%s" % (k, v))
    sh(serial, "settings put global window_animation_scale 0")
    sh(serial, "settings put global transition_animation_scale 0")
    return saved


def restore_anim(serial, saved):
    for k, v in saved.items():
        set_setting(serial, k, v)
    for k in saved:
        log("restore %s=%s" % (k, get_setting(serial, k)))


def gf(h, o, n, d=None):
    try:
        return h.f(o, n)
    except (KeyError, TypeError):
        return d


def _main_fragment_links(h, destroyed):
    """MainFragment（及其列表 Holder）持有被销毁 EditorActivity 的字段。"""
    links = []
    for mf in h.instances_of("com.miui.keyguard.editor.homepage.MainFragment"):
        for decl, n, ty, v in h.fields(mf):
            if n.startswith("shadow$") or ty != 2 or not v:
                continue
            if v in destroyed:
                links.append((mf, n, v, "direct"))
            elif v in h.inst:
                ctx = gf(h, v, "context")
                if ctx in destroyed:
                    links.append((mf, n, v, "holder.context"))
    return links


def _walk_mq(h):
    out = []
    for mq in h.instances_of("android.os.MessageQueue"):
        msg = gf(h, mq, "mMessages")
        n = 0
        while msg and n < 200:
            n += 1
            cb = gf(h, msg, "callback")
            if cb:
                out.append((msg, cb, gf(h, msg, "when")))
            msg = gf(h, msg, "next")
    return out


def _daemon_from_runnable(h, r):
    cc = gf(h, r, "$continuation$inlined")
    dl = gf(h, cc, "delegate") if cc else None
    k = gf(h, dl, "continuation") if dl else None
    if k and DAEMON in (h.cls(k) or ""):
        return k
    return None


def _handler_lambda(h, daemon):
    ctx = gf(h, daemon, "_context")
    while ctx:
        c = h.cls(ctx) or ""
        if c == "kotlin.coroutines.CombinedContext":
            el = gf(h, ctx, "element")
            if el and "CoroutineExceptionHandler" in (h.cls(el) or ""):
                return el, gf(h, el, "$captureFailedCallback$inlined")
            ctx = gf(h, ctx, "left")
        else:
            if "CoroutineExceptionHandler" in c:
                return ctx, gf(h, ctx, "$captureFailedCallback$inlined")
            break
    return None, None


def _reachable(h):
    """GC Root 强可达对象集合（跳过 Android 弱根；hprof 里也有未回收垃圾对象，不能只看实例是否存在）。"""
    weak = {0x89, 0x8A, 0x8B, 0x8D, 0x8E, 0x90}
    roots = []
    for t, ids in h.roots.items():
        if t in weak:
            continue
        roots += ids
    seen = set()
    q = collections.deque()
    for r in roots:
        if r not in seen:
            seen.add(r)
            q.append(r)
    while q:
        o = q.popleft()
        if o in h.inst:
            for decl, n, ty, v in h.fields(o):
                if ty == 2 and v and not (n == "referent" and decl == "java.lang.ref.Reference"):
                    if v not in seen:
                        seen.add(v)
                        q.append(v)
        elif o in h.objarr:
            for v in h.objarr[o][1]:
                if v and v not in seen:
                    seen.add(v)
                    q.append(v)
        elif o in h.class_dump:
            for n, (ty, v) in h.class_dump[o][2].items():
                if ty == 2 and v and v not in seen:
                    seen.add(v)
                    q.append(v)
    return seen


def check_hprof(path, chain="all", verbose=True):
    h = Hprof(path)
    out = {"path": path, "A": False, "C": False, "details": []}
    reach = _reachable(h)

    acts = {}
    for a in h.instances_of(ACT_CLS):
        acts[a] = (gf(h, a, "mIdent"), gf(h, a, "mDestroyed"))
    destroyed = {a for a, (_, dd) in acts.items() if dd}
    destroyed_r = {a for a in destroyed if a in reach}
    out["details"].append(
        "EditorActivity: %s (destroyed=%d, GC-root reachable destroyed=%d)"
        % (acts, len(destroyed), len(destroyed_r)))

    if chain in ("all", "A"):
        daemons = h.instances_of(DAEMON)
        mq_run = _walk_mq(h)
        pending = []
        for msg, cb, when in mq_run:
            if RUNNABLE in (h.cls(cb) or "") and cb in reach:
                k = _daemon_from_runnable(h, cb)
                if k and k in reach:
                    handler, cb_lam = _handler_lambda(h, k)
                    pending.append((msg, when, k, handler, cb_lam))
        links = [x for x in _main_fragment_links(h, destroyed_r) if x[0] in reach]
        out["details"].append(
            "[A] daemon=%d pending_daemon_msgs=%d destroyed_reachable=%d mainfragment_links=%s"
            % (len(daemons), len(pending), len(destroyed_r),
               ["@%d.%s->@%d" % (mf, n, act) for mf, n, act, _ in links]))
        if pending and links:
            for msg, when, k, handler, cb_lam in pending[:3]:
                mf = gf(h, cb_lam, "f$0") if cb_lam else None
                out["details"].append(
                    "    daemon@%d <- msg@%d(when=%s) handler=%s callback=%s mainFragment=%s"
                    % (k, msg, when, h.cls(handler) if handler else None,
                       h.cls(cb_lam) if cb_lam else None, h.cls(mf) if mf else None))
            out["A"] = True

    if chain in ("all", "C"):
        ls = h.instances_of(LISTENER)
        hits = []
        for l in ls:
            if l not in reach:
                continue
            t = gf(h, l, "this$0")
            ctx = gf(h, t, "mContext") if t else None
            if ctx and ctx in destroyed_r:
                al = gf(h, t, "animationLayer")
                ti = gf(h, al, "mTransformationInfo")
                alpha = gf(h, ti, "mAlpha") if ti else None
                hits.append((l, t, ctx, alpha))
        hls = h.instances_of(HOLDER_LISTENER)
        hhits = []
        for l in hls:
            if l not in reach:
                continue
            t = gf(h, l, "this$0")
            ctx = gf(h, t, "context") if t else None
            if ctx and ctx in destroyed_r:
                hhits.append((l, t, ctx))
        running = 0
        for vt in h.instances_of("miuix.animation.ViewTarget"):
            if vt not in reach:
                continue
            am = gf(h, vt, "animManager")
            cnt = gf(h, am, "mRunningAnimCount") if am else None
            if cnt and cnt > 0:
                running += 1
        out["details"].append(
            "[C] listeners=%d to_destroyed=%d holderListeners=%d to_destroyed=%d runningViewTargets=%d"
            % (len(ls), len(hits), len(hls), len(hhits), running))
        for l, t, ctx, alpha in hits[:5]:
            out["details"].append(
                "    listener@%d -> TemplatePreviewView@%d -> EditorActivity@%d destroyed=True alpha=%s"
                % (l, t, ctx, alpha))
        for l, t, ctx in hhits[:5]:
            out["details"].append(
                "    holderListener@%d -> MyTemplateViewHolder@%d -> EditorActivity@%d destroyed=True"
                % (l, t, ctx))
        if hits or hhits:
            out["C"] = True

    if verbose:
        print("FILE", path)
        for dd in out["details"]:
            print(" ", dd)
        if chain == "all":
            print("  verdict: A=%s C=%s" % ("HIT" if out["A"] else "-", "HIT" if out["C"] else "-"))
        else:
            print("  verdict: %s=%s" % (chain, "HIT" if out[chain] else "-"))
    return out


def run_chain(args):
    chain = args.chain
    d = DEFAULTS[chain]
    timing = args.timing if args.timing is not None else d["timing"]
    wait = args.wait if args.wait is not None else d["wait"]
    force_stop = args.force_stop if args.force_stop is not None else d["force_stop"]
    serial = args.serial
    outdir = args.out
    os.makedirs(outdir, exist_ok=True)

    if getattr(args, "dry_run", False):
        pre = "am force-stop %s; sleep 0.3; " % PKG if force_stop else ""
        print("adb -s %s shell \"%sam start -n %s --es is_adb adb --es launched_from_package thememanager; sleep %.3f; input keyevent 4; sleep %.3f; am dumpheap %s /data/local/tmp/leak_repro_%s_1.hprof\"" % (serial or "<sn>", pre, ACT, timing, wait, PROC, chain))
        if args.anim_off:
            print("# 会先备份并把 window_animation_scale / transition_animation_scale 设为 0，结束时恢复")
        return 0

    ensure_root(serial)
    saved_anim = None
    if args.anim_off:
        saved_anim = tmp_anim_off(serial)
    try:
        for i in range(1, args.tries + 1):
            remote = "/data/local/tmp/leak_repro_%s_%d.hprof" % (chain, i)
            local = os.path.join(outdir, "chain%s_%d.hprof" % (chain, i))
            sh(serial, "logcat -c")
            pre = "am force-stop %s; sleep 0.3; " % PKG if force_stop else ""
            cmd = ("%sam start -n %s --es is_adb adb --es launched_from_package thememanager >/dev/null; "
                   "sleep %.3f; input keyevent 4; sleep %.3f; am dumpheap %s %s"
                   % (pre, ACT, timing, wait, PROC, remote))
            log("try %d/%d timing=%.2f wait=%.2f force_stop=%s" % (i, args.tries, timing, wait, force_stop))
            sh(serial, cmd, timeout=120)
            rc, out = adb(serial, ["pull", remote, local], timeout=180)
            sh(serial, "rm -f %s" % remote)
            if not os.path.exists(local):
                log("pull 失败:", out.strip()[-200:])
                continue
            rc, lc = sh(serial, "logcat -d -t 8000")
            with open(os.path.join(outdir, "chain%s_%d.logcat.txt" % (chain, i)), "w") as f:
                f.write(lc)
            res = check_hprof(local, chain=chain, verbose=True)
            if res[chain]:
                log("HIT chain %s:" % chain)
                print(local)
                return 0
            log("miss")
        log("未命中（%d 次）" % args.tries)
        return 1
    finally:
        if saved_anim is not None:
            restore_anim(serial, saved_anim)


def main():
    ap = argparse.ArgumentParser(description="EditorActivity 内存泄漏复现（链 A / 链 C）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ck = sub.add_parser("check", help="解析 hprof 判定链 A / 链 C")
    ck.add_argument("hprof")
    ck.add_argument("chain", nargs="?", default="all", choices=["A", "C", "all"])

    rp = sub.add_parser("run", help="运行复现")
    rp.add_argument("chain", choices=["A", "C"])
    rp.add_argument("--serial", default=None)
    rp.add_argument("--out", default=os.environ.get("LEAK_WORKDIR", "leak-repro"))
    rp.add_argument("--tries", type=int, default=3)
    rp.add_argument("--timing", type=float, default=None, help="拉起后多久按返回（秒）；A 默认 0.30，C 默认 0.21")
    rp.add_argument("--wait", type=float, default=None, help="返回后多久 dumpheap（秒）；A 默认 0.15，C 默认 0.50")
    rp.add_argument("--anim-off", action="store_true", help="临时关闭窗口/过渡动画（链 A 推荐；脚本结束会恢复）")
    rp.add_argument("--dry-run", action="store_true", help="只打印将执行的设备命令，不动设备")
    rp.add_argument("--force-stop", dest="force_stop", action="store_true", default=None)
    rp.add_argument("--no-force-stop", dest="force_stop", action="store_false")

    a = ap.parse_args()
    if a.cmd == "check":
        res = check_hprof(a.hprof, chain=a.chain)
        if a.chain == "all":
            return 0 if (res["A"] or res["C"]) else 1
        return 0 if res[a.chain] else 1
    if a.cmd == "run":
        a.serial = a.serial if a.dry_run else pick_serial(a.serial)
        return run_chain(a)
    return 2


if __name__ == "__main__":
    sys.exit(main())
