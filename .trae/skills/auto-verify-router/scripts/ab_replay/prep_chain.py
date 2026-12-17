"""整链 A/B 场景22（V1）的准备与恢复。

python prep_chain.py v1-prep     备份 templates/ → 当前模板加「模糊效果」并应用 → 主体缓存改名
python prep_chain.py v1-restore  主体缓存改回 → 当前模板改「原图效果」、景深开并应用
需要环境变量 DV_WORKDIR、DV_SERIAL、DV_DEVICE；脚本目录用 DV_SCRIPTS 指定（默认 .agents 下的 skill）。
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("DV_SCRIPTS", HERE))
import dv, scenarios  # noqa: E402

TPL = "/data/user_de/0/com.miui.aod/files/templates"
CUR = TPL + "/current"


def run():
    r = scenarios.Run("prep")
    r.sess = "PREP"
    r.ls = dv.LogStream()
    time.sleep(1)
    return r


def enter(r):
    dv.prep()
    r.enter_edit()


def clock_font(r, name):
    # 玻璃时钟下「效果」按钮置灰，先改字体（与场景11 一致）
    r.clock_panel("字体")
    dv.tap_node(dv.wait_node(rid="filter_title", text=name))
    r.quiet()
    r.step("clock-" + name)
    r.close_panel()


def filter_to(r, desc):
    dv.tap_node(dv.wait_node(rid="kg_function_button_filter"))
    dv.wait_node(rid="head_title", timeout=10)
    time.sleep(0.8)
    dv.tap_node(dv.wait_node(desc=desc))
    time.sleep(1.2)
    tip = dv.find(dv.layout(), rid="button1", text="知道了")
    if tip:
        dv.tap_node(tip[0])
    r.quiet()
    r.step("filter-" + desc)
    r.close_panel()


def apply(r):
    r.step("before-apply")
    dv.tap_node(dv.wait_node(rid="kg_btn_editor_apply"))
    end = time.time() + 20
    while time.time() < end:
        time.sleep(1.5)
        b = dv.find(dv.layout(), rid="button1")
        if b:
            dv.log("  应用时弹框：", b[0].get("text"))
            dv.tap_node(b[0])
        if "EditorActivity" not in dv.focus():
            break
    time.sleep(3)
    r.step("applied")


def v1_prep():
    ts = time.strftime("%Y%m%d-%H%M%S")
    dv.su("tar czf /data/local/tmp/dv_templates_before_V1.tgz -C %s ." % TPL, timeout=120)
    dv.su("chmod 644 /data/local/tmp/dv_templates_before_V1.tgz")
    dv.adb("pull", "/data/local/tmp/dv_templates_before_V1.tgz",
           os.path.join(dv.VERIFY, "backup", "pandora-templates-before-V1-%s.tgz" % ts), timeout=300)
    r = run()
    try:
        enter(r)
        clock_font(r, "纯色")
        filter_to(r, "模糊效果")
        apply(r)
    finally:
        r.ls.close()
    for f in ("subject", "subject_mask"):
        dv.su("[ -f %s/%s ] && mv %s/%s %s/%s.dvbak" % (CUR, f, CUR, f, CUR, f))
    print(dv.su("ls -la %s" % CUR))


def v1_restore():
    for f in ("subject", "subject_mask"):
        dv.su("[ -f %s/%s.dvbak ] && mv %s/%s.dvbak %s/%s" % (CUR, f, CUR, f, CUR, f))
    r = run()
    try:
        enter(r)
        filter_to(r, "原图效果")
        clock_font(r, "玻璃")
        # 景深没开就点开
        n = dv.wait_node(rid="kg_function_button_hierarchy")
        if str(n.get("checked")).lower() != "true":
            dv.tap_node(n)
            time.sleep(1.5)
            r.quiet(2.0, 12)
            r.step("depth-on")
        apply(r)
    finally:
        r.ls.close()
    print(dv.su("ls -la %s" % CUR))


if __name__ == "__main__":
    {"v1-prep": v1_prep, "v1-restore": v1_restore}[sys.argv[1]]()


