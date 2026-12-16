"""装包后的预检（verify-preflight 6 项中可自动取证的部分）：python preflight.py <轮次> <本地apk>"""
import hashlib, json, os, subprocess, sys, time
import dv

rnd, local = sys.argv[1], sys.argv[2]
out = os.path.join(dv.VERIFY, "runs", os.environ.get("DV_DEVICE", "pandora"), rnd)
os.makedirs(out, exist_ok=True)
res = {}

path = dv.sh("pm path %s" % dv.PKG).strip().splitlines()[0].replace("package:", "")
pulled = os.path.join(out, "device-base.apk")
dv.adb("pull", path, pulled, timeout=300)
def md5(p):
    with open(p, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest().upper()
res["1_包"] = {
    "device_path": path,
    "device_md5": md5(pulled), "local_md5": md5(local), "same": md5(pulled) == md5(local),
    "dumpsys": dv.sh("dumpsys package %s | grep -m3 -E 'versionName|codePath|lastUpdateTime'" % dv.PKG).strip(),
    "dexmark": subprocess.run([sys.executable, os.path.join(dv.HERE, "dexmark.py"), pulled],
                              capture_output=True, text=True).stdout,
}
try:
    os.remove(pulled)
except OSError:
    pass
res["2_设置快照"] = dv.snap(os.path.join(out, "snap-preflight.json"))
res["2_无障碍"] = dv.sh("dumpsys accessibility | grep -o 'touchExplorationEnabled=[a-z]*' | head -1").strip()
lay = dv.layout()
res["3_注入"] = {"layout_nodes": len(lay), "focus": dv.focus()}
res["5_残留进程"] = dv.sh("ps -A -o PID,ARGS | grep -E 'logcat|timed_tap|kill_ai|dv_' | grep -v grep").strip()
res["5_抠图缓存"] = dv.su("ls /data/user_de/0/com.miui.aod/files/ | grep -c segment").strip()
json.dump(res, open(os.path.join(out, "preflight.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
