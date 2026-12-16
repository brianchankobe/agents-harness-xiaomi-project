"""生成自包含 HTML 验证报告（截图内嵌为缩略图）。

python report.py <输出html> <设备:B轮次:C轮次> [<设备:B轮次:C轮次> ...] [--meta meta.json]
"""
import base64, html, io, json, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY = os.path.abspath(os.environ.get("DV_WORKDIR", os.getcwd()))


def thumb(path, w=270):
    try:
        im = Image.open(path).convert("RGB")
    except Exception:
        return ""
    im.thumbnail((w, w * 3))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=72)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def load_steps(dev, rnd):
    """按会话分组；同名会话重复跑时按 n 回到 1 切成 C、C#2…。截图文件名不带序号，会被后一次覆盖，
    所以只有最后一个实例的截图是真实的，前面实例的截图标记为不可用。"""
    p = os.path.join(VERIFY, "runs", dev, rnd, "steps.json")
    out, count = {}, {}
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            s = json.loads(line)
            base = s["session"]
            if s["n"] == 1:
                count[base] = count.get(base, 0) + 1
            k = base if count.get(base, 1) == 1 else "%s#%d" % (base, count[base])
            out.setdefault(k, []).append(s)
    for base, n in count.items():
        for i in range(1, n):
            k = base if i == 1 else "%s#%d" % (base, i)
            for s in out.get(k, []):
                s.pop("shot", None)
                s["shot_note"] = "截图被同名会话覆盖"
    return out


def load_sessions(dev, rnd):
    p = os.path.join(VERIFY, "runs", dev, rnd, "sessions.json")
    out = {}
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            s = json.loads(line)
            out[s["session"]] = s
    return out


def esc(s):
    return html.escape(str(s))


def badge(ok, t=None):
    t = t or ("通过" if ok else "不通过")
    return '<span class="b %s">%s</span>' % ("ok" if ok else "ng", esc(t))


CSS = """
body{font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;margin:0;background:#f5f6f8;color:#1f2329}
header{background:#1f2329;color:#fff;padding:20px 32px}header h1{margin:0 0 6px;font-size:22px}
main{padding:20px 32px;max-width:1500px}
section{background:#fff;border-radius:10px;padding:16px 20px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.06)}
h2{font-size:18px;margin:4px 0 12px}h3{font-size:16px;margin:18px 0 8px}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border:1px solid #e4e6ea;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f2f3f5}
.b{display:inline-block;white-space:nowrap;padding:1px 8px;border-radius:10px;font-size:12px;font-weight:600}
.ok{background:#e8f7ee;color:#14853b}.ng{background:#fdecec;color:#d4380d}.na{background:#f2f3f5;color:#646a73}
.shots{display:flex;gap:10px;overflow-x:auto;padding-bottom:6px}
.shot{flex:0 0 auto;text-align:center;font-size:12px;color:#646a73}
.shot img{width:200px;border-radius:8px;border:1px solid #e4e6ea;display:block;margin-bottom:4px;cursor:zoom-in}
.pair{display:grid;grid-template-columns:60px 1fr;gap:6px;align-items:center;margin:6px 0}
.lbl{font-weight:600;color:#3370ff}
pre{background:#f7f8fa;padding:8px;border-radius:6px;font-size:12px;overflow:auto;max-height:420px;white-space:pre-wrap}
details summary{cursor:pointer;color:#3370ff;margin:6px 0}
.kv td:first-child{width:220px;color:#646a73}
#zoom{position:fixed;inset:0;background:rgba(0,0,0,.8);display:none;align-items:center;justify-content:center;z-index:9}
#zoom img{max-height:95vh;max-width:95vw}
"""

JS = """
document.addEventListener('click',e=>{const z=document.getElementById('zoom');
if(e.target.matches('.shot img')){z.querySelector('img').src=e.target.dataset.full||e.target.src;z.style.display='flex'}
else if(e.target.closest('#zoom')){z.style.display='none'}});
"""


def round_label(rnd):
    """B-1 → 改动前包·第1遍；C-3 → 改动后包·第3遍。"""
    k, _, n = rnd.partition("-")
    return "%s·第%s遍" % ("改动前包" if k == "B" else "改动后包", n)


def scene_label(meta, name):
    base, _, rep = name.partition("#")
    s = meta.get("scenes", {}).get(base, name)
    return s + ("（第 %s 次）" % rep if rep else "")


def yes(ok):
    return '<span class="b ok">是</span>' if ok else '<span class="b ng">否</span>'


def render(out, groups, meta):
    """groups: [(设备, 改动前轮次, 改动后轮次)]；meta 提供各段说明文字、场景名、分组标题和人工结论。"""
    gmeta = meta.get("groups", [])
    verdict = meta.get("verdict", {})
    notes = meta.get("notes", {})
    parts = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>%s</title><style>%s</style><body>'
             % (esc(meta.get("title", "验证报告")), CSS)]
    parts.append("<header><h1>%s</h1><div>%s</div></header><main>" % (esc(meta.get("title", "")), esc(meta.get("subtitle", ""))))

    all_rows = []
    for i, (dev, b, c) in enumerate(groups):
        sj = os.path.join(VERIFY, "ab", dev, "%s_vs_%s" % (b, c), "summary.json")
        rows = json.load(open(sj, encoding="utf-8")) if os.path.exists(sj) else []
        rows = [x for x in rows if "p1" in x]
        g = gmeta[i] if i < len(gmeta) else {}
        if g.get("only"):
            rows = [x for x in rows if x["session"] in g["only"]]
        all_rows.append((dev, b, c, rows, g))

    for key in ("intro_html", "conclusion_html", "terms_html"):
        if meta.get(key):
            parts.append(meta[key])

    def vkey(dev, b, c, name):
        return "%s:%s:%s:%s" % (dev, b, c, name)

    def result_cell(dev, b, c, x):
        v = verdict.get(vkey(dev, b, c, x["session"]))
        if v:
            return '<span class="b na">%s</span>' % esc(v)
        return '<span class="b ok">一致</span>' if x["status"] == "PASS" else '<span class="b ng">不一致</span>'

    # 每组一张场景结果表
    for dev, b, c, rows, g in all_rows:
        parts.append("<section><h2>%s</h2><p>对比：<b>%s</b>（%s）和 <b>%s</b>（%s）。%s</p>"
                     % (esc(g.get("title", dev)), esc(round_label(b)), esc(b), esc(round_label(c)), esc(c), g.get("note", "")))
        parts.append("<table><tr><th>测试场景</th><th>做了什么</th><th>结论</th>"
                     "<th>每一步的景深写入<br>两个包一样</th><th>确实走到了<br>要测的代码</th><th>改动后每次写入<br>都经过统一入口</th>"
                     "<th>没有崩溃</th><th>景深写入次数<br>改动前 / 改动后</th><th>绕过统一入口的写入<br>改动前 / 改动后</th></tr>")
        for x in rows:
            name = x["session"]
            pc = x["p3_counts"]
            parts.append("<tr><td><a href='#%s'>%s</a></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                         "<td>%d / %d</td><td>%d / %d</td></tr>" % (
                             esc(vkey(dev, b, c, name)), esc(scene_label(meta, name)),
                             esc(meta.get("scene_desc", {}).get(name.split("#")[0], "")),
                             result_cell(dev, b, c, x), yes(x["p1"]), yes(x["p2"]), yes(x["p3"]), yes(x["p4"]),
                             x["nW"][0], x["nW"][1], pc["B_direct"], pc["C_direct"]))
        parts.append("</table></section>")

    for key in ("diff_html", "unit_html", "coverage_html", "side_html", "env_html", "method_html", "todo_html"):
        if meta.get(key):
            parts.append(meta[key])

    # 每个场景的截图和明细
    parts.append("<section><h2>附：每个场景的截图和明细</h2><p>每个场景两行截图：上面是改动前包，下面是改动后包，"
                 "同一列是同一步操作后的画面。点截图可放大。「给开发看的原始记录」里是从日志抽出的逐条调用记录和差异。</p></section>")
    for dev, b, c, rows, g in all_rows:
        sb, sc = load_steps(dev, b), load_steps(dev, c)
        for x in rows:
            name = x["session"]
            k = vkey(dev, b, c, name)
            parts.append("<section id='%s'><h2>%s · %s %s</h2><p>%s。对比 %s 和 %s。</p>"
                         % (esc(k), esc(dev), esc(scene_label(meta, name)), result_cell(dev, b, c, x),
                            esc(meta.get("scene_desc", {}).get(name.split("#")[0], "")), esc(round_label(b)), esc(round_label(c))))
            if notes.get(k):
                parts.append("<p><b>说明：</b>%s</p>" % notes[k])
            parts.append("<p>每一步的景深写入两个包一样：%s　确实走到了要测的代码：%s　改动后每次写入都经过统一入口：%s　没有崩溃：%s</p>"
                         % (yes(x["p1"]), yes(x["p2"]), yes(x["p3"]), yes(x["p4"])))
            for lbl, rnd, steps in (("改动前", b, sb), ("改动后", c, sc)):
                st = steps.get(name, [])
                parts.append("<div class='pair'><div class='lbl'>%s<br><small>%s</small></div><div class='shots'>" % (lbl, esc(rnd)))
                for s in st:
                    src = thumb(os.path.join(VERIFY, "runs", dev, rnd, s["shot"])) if s.get("shot") else ""
                    img = "<img src='%s'>" % src if src else "<div style='width:200px;height:60px;color:#999'>%s</div>" % esc(s.get("shot_note", "无截图"))
                    parts.append("<div class='shot'>%s第 %d 步 %s<br>%s</div>"
                                 % (img, s["n"], esc(meta.get("step_names", {}).get(s["step"], s["step"])), esc(s["t"])))
                parts.append("</div></div>")
            txt = os.path.join(VERIFY, "ab", dev, "%s_vs_%s" % (b, c), name + ".txt")
            if os.path.exists(txt):
                parts.append("<details><summary>给开发看的原始记录</summary><pre>%s</pre></details>"
                             % esc(open(txt, encoding="utf-8").read()))
            parts.append("</section>")

    parts.append("</main><div id='zoom'><img></div><script>%s</script></body></html>" % JS)
    with open(out, "w", encoding="utf-8") as f:
        f.write("".join(parts))
    print("写出", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    args = sys.argv[1:]
    meta = {}
    if "--meta" in args:
        i = args.index("--meta")
        meta = json.load(open(args[i + 1], encoding="utf-8"))
        args = args[:i] + args[i + 2:]
    render(args[0], [tuple(g.split(":")) for g in args[1:]], meta)
