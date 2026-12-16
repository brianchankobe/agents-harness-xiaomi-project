import zipfile, sys
"""扫 APK 各 dex 里是否含特征串，用来确认装的是哪个包。
用法：python dexmark.py <apk>... ；特征串用环境变量 DV_MARKERS 指定，竖线分隔（改动前后各有一条独有的日志文字最好）。
"""
import os
markers = [m.encode() for m in os.environ.get("DV_MARKERS", "createHierarchyLayer: depth not enabled|createHierarchyLayer: init close|NotImageOrLivePhoto|SourceChecked").split("|") if m]
for apk in sys.argv[1:]:
    z = zipfile.ZipFile(apk)
    dex = [n for n in z.namelist() if n.startswith("classes") and n.endswith(".dex")]
    found = {m: [] for m in markers}
    for n in dex:
        data = z.read(n)
        for m in markers:
            if m in data:
                found[m].append(n)
    name = apk.replace("\\", "/").split("/")[-1]
    print(name, "dex=%d" % len(dex))
    for m in markers:
        print("   %-42s %s" % (m.decode(), ",".join(found[m]) or "-"))
