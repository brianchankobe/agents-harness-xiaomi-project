"""把验证结果生成自包含 HTML 测试报告（截图内嵌，日志折叠）。

用法：python build_report.py <report-data.json> [输出.html]
数据格式见 SKILL.md「数据文件」。截图路径相对数据文件所在目录。
"""
import base64, html, io, json, os, re, sys

CSS = """body{font-family:-apple-system,"Microsoft YaHei",sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#222;line-height:1.6}
h1{font-size:24px}h2{font-size:20px;margin-top:32px;border-bottom:1px solid #ddd}h3{font-size:18px;margin-top:24px}
.box{background:#f3f7ff;border-left:4px solid #3b7cff;padding:12px 16px;margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #ccc;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f5f5f5}tr.diff td{background:#fff4e5}.op{color:#444}.note{color:#333;margin:6px 0}
.entry{border:1px solid #e3e3e3;border-radius:8px;padding:8px 12px;margin:12px 0}.pair{display:flex;gap:16px;flex-wrap:wrap}
figure{margin:0}figure img{width:300px;border:1px solid #ddd;border-radius:6px}figcaption{font-size:13px;color:#555;max-width:300px}
.miss{color:#b00;font-size:13px}details{margin-top:6px;font-size:13px}pre{background:#f7f7f7;padding:8px;overflow:auto;white-space:pre-wrap}
.foot{color:#888;font-size:12px;margin-top:32px}"""


def fmt(s):
    """转义后支持 **加粗** 和 `代码`。"""
    s = html.escape(str(s))
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", s)


def img_tag(base, path, caption):
    if not path:
        return "<p class='miss'>（没有截图）</p>"
    p = os.path.join(base, path)
    if not os.path.exists(p):
        return "<p class='miss'>（截图缺失：%s）</p>" % html.escape(path)
    try:
        from PIL import Image
        im = Image.open(p).convert("RGB")
        im.thumbnail((460, 1400))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        mime, data = "image/jpeg", buf.getvalue()
    except ImportError:  # 没装 Pillow 就原图内嵌
        mime, data = "image/png", open(p, "rb").read()
    return '<figure><img src="data:%s;base64,%s" alt="%s"><figcaption>%s</figcaption></figure>' % (
        mime, base64.b64encode(data).decode(), html.escape(caption), fmt(caption))


def logbox(label, lines):
    if not lines:
        return ""
    return "<details><summary>%s日志（%d 行）</summary><pre>%s</pre></details>" % (
        html.escape(label), len(lines), "\n".join(html.escape(x) for x in lines))


def pick(lst, i):
    return lst[i] if lst and i < len(lst) else None


def build(data, base):
    cols = data.get("columns") or ["结果"]
    compare = len(cols) >= 2 and data.get("compare", True)
    scenes = data.get("scenes", {})
    rows, order, groups, diffs = [], [], {}, []
    for r in data["rows"]:
        res = r.get("results") or []
        same = len(set(res)) <= 1
        if compare and not same:
            diffs.append("%s %s" % (r["scene"], r["entry"]))
        cells = "".join("<td>%s</td>" % fmt(x or "—") for x in (res + [""] * len(cols))[:len(cols)])
        verdict = ("<td>一样</td>" if same else "<td><b>不一样</b></td>") if compare else ""
        rows.append("<tr class='%s'><td>%s</td><td>%s</td>%s%s</tr>" % (
            "" if same or not compare else "diff", fmt(r["scene"]), fmt(r["entry"]), cells, verdict))
        figs = "".join(img_tag(base, pick(r.get("shots"), i), "%s：%s" % (c, pick(res, i) or "—"))
                       for i, c in enumerate(cols))
        logs = "".join(logbox(c + " " if len(cols) > 1 else "", pick(r.get("logs"), i)) for i, c in enumerate(cols))
        note = "<p class='note'>%s</p>" % fmt(r["note"]) if r.get("note") else ""
        if r["scene"] not in groups:
            order.append(r["scene"])
            groups[r["scene"]] = []
        groups[r["scene"]].append("<div class='entry'><h4>%s</h4>%s<div class='pair'>%s</div>%s</div>" % (
            fmt(r["entry"]), note, figs, logs))
    n = len(data["rows"])
    summary = ("共 %d 处，%d 处一样；不一样的是：%s。" % (n, n - len(diffs), "、".join(diffs)) if diffs
               else "共 %d 处，全部一样。" % n) if compare else "共 %d 处。" % n
    sections = "".join("<section><h3>%s</h3>%s%s</section>" % (
        fmt(s), "<p class='op'>操作：%s</p>" % fmt(scenes[s]) if s in scenes else "", "".join(groups[s])) for s in order)
    li = lambda xs: "<ul>%s</ul>" % "".join("<li>%s</li>" % fmt(x) for x in xs) if xs else ""
    head = "<tr><th>测试场景</th><th>检查点</th>%s%s</tr>" % (
        "".join("<th>%s</th>" % fmt(c) for c in cols), "<th>对比</th>" if compare else "")
    notes = "<p>%s</p>" % "<br>".join(fmt(x) for x in data["notes"]) if data.get("notes") else ""
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body>
<h1>%s</h1><div class="box"><b>结论</b>%s</div>
<h2>测试条件</h2>%s
<h2>结果总表</h2><p>%s</p><table>%s%s</table>%s
<h2>逐个检查点</h2>%s
<p class="foot">%s</p></body></html>""" % (
        html.escape(data["title"]), CSS, fmt(data["title"]), li(data.get("conclusions")), li(data.get("conditions")),
        summary, head, "".join(rows), notes, sections, fmt(data.get("sources", ""))), summary


def main(argv):
    if not argv:
        sys.exit(__doc__)
    src = os.path.abspath(argv[0])
    out = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.splitext(src)[0] + ".html"
    with open(src, encoding="utf-8-sig") as fh:  # 兼容 Windows 写出的带 BOM 文件
        data = json.load(fh)
    doc, summary = build(data, os.path.dirname(src))
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(out)
    print(summary)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
