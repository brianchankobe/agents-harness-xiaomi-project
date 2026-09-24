#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Drive perfetto_tool (interactive TUI) via pexpect, kept alive across turns.
   Control file /tmp/perfetto_cmd receives lines: start | stop | quit
   Status written to /tmp/perfetto_status. Full log to /tmp/perfetto_out.log

   CRITICAL: the tool stops trace capture via Ctrl+C (SIGINT), NOT Enter.
   Sending Enter during capture does nothing.
"""
import pexpect, os, time, sys

LOG = "/tmp/perfetto_out.log"
CMD = "/tmp/perfetto_cmd"
STATUS = "/tmp/perfetto_status"

# --- config: edit these for the target window/device ----------------------
VENDOR      = "xiaomi"          # 设备厂商
TIER        = "3"                # 3=xiaomi_os4_高_手机 4=中 5=低 6-8=pad (新版菜单 1=case id 2=备注)
WINDOW_ID   = "25"               # 25=十字楼 EditorActivity; 见「监控窗口映射v2」
IS_FOLLOW   = "1"                # 1=跟手 0=非跟手
# -------------------------------------------------------------------------

for f in (CMD,):
    if not os.path.exists(f):
        open(f, "a").close()

def set_status(s):
    with open(STATUS, "w") as f:
        f.write(s + "\n")
    print("[driver] status=%s" % s, flush=True)

log = open(LOG, "w", encoding="utf-8")
c = pexpect.spawn("./perfetto_tool", timeout=900, encoding="utf-8",
                   codec_errors="replace", dimensions=(40, 200))
c.logfile = log

def wait_for(pattern, t=120):
    try:
        c.expect(pattern, timeout=t)
    except pexpect.exceptions.TIMEOUT:
        set_status("ERROR:timeout waiting %s" % pattern)
        sys.exit(2)

set_status("starting")
wait_for("设备厂商")
c.sendline(VENDOR)
wait_for("请选择设备标签")
c.sendline(TIER)
wait_for("请输入监控窗口ID")
c.sendline(WINDOW_ID)
wait_for("是否跟手")
c.sendline(IS_FOLLOW)
wait_for("回车后开始抓取")
set_status("ready")
print("[driver] at capture-ready. Waiting for 'start' cmd.", flush=True)

# consume any leftover command written before ready
os.system("truncate -s 0 %s" % CMD)

def poll_cmd():
    try:
        with open(CMD) as f:
            lines = [l.strip() for l in f if l.strip()]
    except FileNotFoundError:
        return []
    os.system("truncate -s 0 %s" % CMD)
    return lines

state = "ready"
while state != "done" and state != "quit":
    cmds = poll_cmd()
    for cmd in cmds:
        print("[driver] cmd=%s state=%s" % (cmd, state), flush=True)
        if cmd == "quit":
            c.sendline("")
            time.sleep(0.5)
            c.close(force=True)
            set_status("quit")
            sys.exit(0)
        if cmd == "start" and state == "ready":
            c.sendline("")          # press enter to begin capture
            state = "capturing"
            set_status("capturing")
        elif cmd == "stop" and state == "capturing":
            c.sendcontrol("c")      # Ctrl+C to stop capture (tool requires SIGINT)
            state = "stopping"
            set_status("stopping")
    if state == "stopping":
        time.sleep(1)
        if not c.isalive():
            set_status("done")
            state = "done"
            break
        try:
            idx = c.expect(["抓取", "bugreport", "上传", "FDS", "是否",
                             "y/n", "Y/n", pexpect.TIMEOUT], timeout=2)
            if idx == 7:
                continue
        except pexpect.TIMEOUT:
            pass
    time.sleep(0.5)

# drain remaining output until process ends (max 600s)
set_status("parsing")
t0 = time.time()
while c.isalive() and time.time() - t0 < 600:
    try:
        c.expect(pexpect.TIMEOUT, timeout=5)
    except pexpect.TIMEOUT:
        pass
set_status("done")
print("[driver] process ended. log=%s" % LOG, flush=True)
