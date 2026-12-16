"""B、C 两轮逐会话比较（verify-plan.md 第 1、2 节）。"""
import difflib, json, os, re, sys
import trace

EXCLUDE_P1 = {"D", "CHLX"}


def p1_seq(tokens, main_tid=None):
    """P1 比较序列：退出步骤之前全量比较（不含 D、CHLX）；退出之后视频还在循环，
    只保留不属于「首帧 → 校验 → 写入」循环的 W。
    归一化（只去掉时序噪声，不动写入）：
      - PROD mode=11 是进度百分比回调，条数取决于 AI 速度，不参与比较；
      - 连续的 FF、CHK 是锁屏、桌面两个播放器首帧和异步校验的交错，组内按多重集比较；
      - 主线程（tid = pid）的 token 保持顺序；其他线程（AI 回调、校验线程）的 token 只能和
        主线程按到达先后交错，改为在相邻两个 STEP 之间按多重集比较。写入都在主线程，顺序不受影响。"""
    out, after_exit, prev = [], False, None
    group, side = [], []

    def flush():
        if group:
            out.append("FF/CHK " + " | ".join(sorted(group)))
            group.clear()

    def flush_side():
        if side:
            out.append("[其他线程] " + " | ".join(sorted(side)))
            side.clear()

    for k, v, tid in tokens:
        if k == "PROD" and v.startswith("mode=11 "):
            continue
        if k == "STEP":
            flush(); flush_side()
            out.append("%s %s" % (k, v))
            if v.endswith("-exit"):
                after_exit = True
            continue
        if k in EXCLUDE_P1:
            continue
        if after_exit:
            if k == "W" and prev not in ("CHK", "FF"):
                out.append("%s %s" % (k, v))
        elif k in ("FF", "CHK"):
            group.append("%s %s" % (k, v))
        elif main_tid is not None and tid != main_tid:
            side.append("%s %s" % (k, v))
        else:
            flush()
            out.append("%s %s" % (k, v))
        prev = k
    flush(); flush_side()
    return out


def p3(tokens):
    """每条 W 往前找同线程最近一条 token（跳过 REC、STEP、BTN、FILTER）：必须是 D 才算经过 controller。
    BTN/FILTER/REC 是写入观察者或并行逻辑的日志，可能夹在 dispatch 和写入之间。"""
    via, direct, bad = 0, 0, []
    last = {}
    for k, v, tid in tokens:
        if k in ("REC", "STEP", "BTN", "FILTER"):
            continue
        if k == "W":
            prev = last.get(tid)
            if prev and prev[0] == "D":
                via += 1
            else:
                direct += 1
                bad.append("W %s (前一条: %s %s)" % (v, prev[0] if prev else "", prev[1][:80] if prev else "无"))
        last[tid] = (k, v)
    return via, direct, bad


def new_dispatches(b_tokens, c_tokens):
    """C 比 B 多出的 dispatch 事件名（多重集差）。"""
    import collections
    name = lambda v: re.split(r"[(,]", v, 1)[0]
    cb = collections.Counter(name(v) for k, v, _ in b_tokens if k == "D")
    cc = collections.Counter(name(v) for k, v, _ in c_tokens if k == "D")
    return dict(cc - cb), dict(cb - cc)


def chlx_check(b_tokens, c_tokens):
    nb = sum(1 for k, v, _ in b_tokens if k == "CHLX" and v == "init close")
    nc = 0
    for i, (k, v, tid) in enumerate(c_tokens):
        if k == "D" and v.startswith("DepthNotEnabled"):
            nxt = [t for t in c_tokens[i + 1:] if t[2] == tid and t[0] in ("W", "D")][:1]
            if nxt and nxt[0][0] == "W" and nxt[0][1].startswith("2 ") and "isSync=false" in nxt[0][1]:
                nc += 1
    return nb, nc


def check_asserts(tokens, asserts):
    s = ["%s %s" % (k, v) for k, v, _ in tokens]
    out = []
    for a in asserts:
        # a: 正则序列，按顺序在 token 串中出现（子序列）
        pats = a if isinstance(a, list) else [a]
        i, ok = 0, True
        for p in pats:
            rx = re.compile(p)
            while i < len(s) and not rx.search(s[i]):
                i += 1
            if i >= len(s):
                ok = False
                break
            i += 1
        out.append((" → ".join(pats), ok))
    return out


def compare(b_dir, c_dir, scen_asserts, out_dir, c_asserts=None):
    c_asserts = c_asserts or {}
    B = trace.extract(b_dir)
    C = trace.extract(c_dir)
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for name in sorted(set(B) | set(C)):
        b, c = B.get(name), C.get(name)
        row = {"session": name}
        if not b or not c:
            row["status"] = "缺 %s" % ("B" if not b else "C")
            rows.append(row)
            continue
        mb = sorted(b["pids"])[0] if b["pids"] else None
        mc = sorted(c["pids"])[0] if c["pids"] else None
        sb, sc = p1_seq(b["tokens"], mb), p1_seq(c["tokens"], mc)
        row["p1"] = sb == sc
        row["nW"] = (sum(1 for x in sb if x.startswith("W ")), sum(1 for x in sc if x.startswith("W ")))
        row["ff"] = (sum(1 for k, _, _ in b["tokens"] if k == "FF"), sum(1 for k, _, _ in c["tokens"] if k == "FF"))
        ab = check_asserts(b["tokens"], scen_asserts.get(re.split(r"[.#]", name)[0], []))
        ac = check_asserts(c["tokens"], scen_asserts.get(re.split(r"[.#]", name)[0], []))
        row["p2"] = all(ok for _, ok in ab) and all(ok for _, ok in ac)
        row["p2_detail"] = [(a, okb, okc) for (a, okb), (_, okc) in zip(ab, ac)]
        cc = check_asserts(c["tokens"], [[p] for p in c_asserts.get(re.split(r"[.#]", name)[0], [])])
        row["p2c"] = all(ok for _, ok in cc)
        row["p2c_detail"] = cc
        row["p2"] = row["p2"] and row["p2c"]
        vb, db, _ = p3(b["tokens"])
        vc, dc, badc = p3(c["tokens"])
        row["p3"] = dc == 0
        row["p3_counts"] = {"B_via": vb, "B_direct": db, "C_via": vc, "C_direct": dc, "C_bad": badc}
        row["new_d"], row["lost_d"] = new_dispatches(b["tokens"], c["tokens"])
        nb, nc = chlx_check(b["tokens"], c["tokens"])
        row["chlx"] = (nb, nc)
        row["p4"] = not b["crash"] and not c["crash"]
        row["crash"] = b["crash"] + c["crash"]
        row["status"] = "PASS" if row["p1"] and row["p2"] and row["p3"] and row["p4"] and nb == nc else "FAIL"
        with open(os.path.join(out_dir, name + ".txt"), "w", encoding="utf-8") as f:
            f.write("# %s  P1=%s P2=%s P3=%s P4=%s CHLX(B init close=%d, C DepthNotEnabled→W2=%d)\n"
                    % (name, row["p1"], row["p2"], row["p3"], row["p4"], nb, nc))
            for a, okb, okc in row["p2_detail"]:
                f.write("assert B=%s C=%s : %s\n" % (okb, okc, a))
            for a, okc in row["p2c_detail"]:
                f.write("C-dispatch C=%s : %s\n" % (okc, a))
            f.write("P3 %s\n" % json.dumps(row["p3_counts"], ensure_ascii=False))
            f.write("C 新增 dispatch %s；C 少了 %s\n" % (json.dumps(row["new_d"], ensure_ascii=False),
                                                     json.dumps(row["lost_d"], ensure_ascii=False)))
            if not row["p1"]:
                f.write("\n## diff B→C (不含 D、CHLX)\n")
                f.writelines(l + "\n" for l in difflib.unified_diff(sb, sc, "B", "C", lineterm="", n=3))
            f.write("\n## B 全序列\n")
            f.writelines("%s %s [%s]\n" % t for t in b["tokens"])
            f.write("\n## C 全序列\n")
            f.writelines("%s %s [%s]\n" % t for t in c["tokens"])
        rows.append(row)
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1, default=list)
    return rows


def print_rows(rows):
    for r in rows:
        if "p1" not in r:
            print("%-14s %s" % (r["session"], r["status"]))
            continue
        c = r["p3_counts"]
        print("%-14s %-4s P1=%-5s P2=%-5s P3=%-5s P4=%-5s W=%s FF=%s B直写=%d C直写=%d C经controller=%d CHLX=%s" % (
            r["session"], r["status"], r["p1"], r["p2"], r["p3"], r["p4"], r["nW"], r["ff"],
            c["B_direct"], c["C_direct"], c["C_via"], r["chlx"]))
        for a, okb, okc in r["p2_detail"]:
            if not (okb and okc):
                print("    未命中 B=%s C=%s: %s" % (okb, okc, a))
        for a, okc in r.get("p2c_detail", []):
            if not okc:
                print("    C 缺 dispatch: %s" % a)
        for x in c["C_bad"]:
            print("    C 未经 controller:", x)
        if r.get("new_d") or r.get("lost_d"):
            print("    C 新增 dispatch:", r.get("new_d"), " C 少了:", r.get("lost_d"))
        for x in r["crash"]:
            print("    CRASH:", x)
