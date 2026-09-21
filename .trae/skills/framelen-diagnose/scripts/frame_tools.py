#!/usr/bin/env python3
"""录屏拆帧诊断工具集 (OpenCV 实现，无需 ffmpeg)。

子命令:
  info    <video>                                 打印视频元信息 (fps/帧数/尺寸/时长)
  extract <video> <outdir> [--interval S] [--win a-b ...]
                                                  等间隔拆帧(全程)或对指定时间窗精细拆帧
  sheet   <framedir> <out.jpg> [--cols N] [--tw PX]
                                                  把帧目录做成带时间戳标签的缩略图拼图
  crop    <video> <out.jpg> --t S --box x0,y0,x1,y1 [--zoom N]
                                                  抓取某时刻某区域并放大(近邻,保色)
  probe   <video> --t S --box x0,y0,x1,y1         区域前景/背景取色量化(判断颜色是否适配)

约定: 时间单位秒; box 为原始分辨率像素坐标(左上x0,y0 右下x1,y1)。
帧文件名统一 tNNN.Ns.jpg, 便于按时间排序与在报告中引用。
"""
import argparse, os, sys, glob
import cv2
import numpy as np


def _open(video):
    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        sys.exit(f"无法打开视频: {video}")
    return cap


def _meta(cap):
    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    dur = n / fps if fps else 0
    return fps, n, w, h, dur


def _grab(cap, t):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    return f if ok else None


def cmd_info(a):
    cap = _open(a.video)
    fps, n, w, h, dur = _meta(cap)
    print(f"fps={fps:.3f} frames={n} size={w}x{h} duration={dur:.2f}s")
    cap.release()


def cmd_extract(a):
    cap = _open(a.video)
    fps, n, w, h, dur = _meta(cap)
    os.makedirs(a.outdir, exist_ok=True)
    saved = 0
    windows = []
    if a.win:
        for wtxt in a.win:
            s, e = wtxt.split("-")
            windows.append((float(s), float(e)))
    else:
        windows.append((0.0, dur))
    for (s, e) in windows:
        t = s
        while t <= e + 1e-6:
            f = _grab(cap, t)
            if f is not None:
                fn = os.path.join(a.outdir, f"t{t:06.1f}s.jpg")
                cv2.imwrite(fn, f, [cv2.IMWRITE_JPEG_QUALITY, a.quality])
                saved += 1
            t = round(t + a.interval, 3)
    cap.release()
    print(f"saved {saved} frames -> {a.outdir}")


def cmd_sheet(a):
    files = sorted(glob.glob(os.path.join(a.framedir, "*.jpg")))
    if not files:
        sys.exit(f"无帧文件: {a.framedir}")
    ims = []
    for f in files:
        im = cv2.imread(f)
        r = a.tw / im.shape[1]
        im = cv2.resize(im, (a.tw, int(im.shape[0] * r)))
        label = os.path.basename(f).replace(".jpg", "")
        cv2.rectangle(im, (0, 0), (150, 26), (0, 0, 0), -1)
        cv2.putText(im, label, (4, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        ims.append(im)
    cols = a.cols
    rows = (len(ims) + cols - 1) // cols
    cw, ch = a.tw, ims[0].shape[0]
    sheet = np.full((rows * ch, cols * cw, 3), 30, np.uint8)
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        sheet[r * ch:r * ch + im.shape[0], c * cw:c * cw + cw] = im
    cv2.imwrite(a.out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"sheet {sheet.shape[1]}x{sheet.shape[0]} ({len(ims)} frames) -> {a.out}")


def _parse_box(txt):
    x0, y0, x1, y1 = [int(v) for v in txt.split(",")]
    return x0, y0, x1, y1


def cmd_crop(a):
    cap = _open(a.video)
    f = _grab(cap, a.t)
    cap.release()
    if f is None:
        sys.exit("抓帧失败")
    x0, y0, x1, y1 = _parse_box(a.box)
    c = f[y0:y1, x0:x1]
    c = cv2.resize(c, None, fx=a.zoom, fy=a.zoom, interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(a.out, c, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"crop t={a.t}s box={a.box} zoom={a.zoom}x -> {a.out}")


def cmd_probe(a):
    cap = _open(a.video)
    f = _grab(cap, a.t)
    cap.release()
    if f is None:
        sys.exit("抓帧失败")
    x0, y0, x1, y1 = _parse_box(a.box)
    roi = f[y0:y1, x0:x1]
    g = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    thr = np.percentile(g, 97)
    fg = roi[g >= thr]
    thr2 = np.percentile(g, 30)
    bg = roi[g <= thr2]
    fr, fgc, fb = fg[:, 2].mean(), fg[:, 1].mean(), fg[:, 0].mean()
    br, bgc, bb = bg[:, 2].mean(), bg[:, 1].mean(), bg[:, 0].mean()
    lum = 0.299 * fr + 0.587 * fgc + 0.114 * fb
    print(f"t={a.t}s box={a.box}")
    print(f"  前景(图标/文字) RGB=({fr:.0f},{fgc:.0f},{fb:.0f}) 灰度={lum:.0f}")
    print(f"  背景           RGB=({br:.0f},{bgc:.0f},{bb:.0f})")


def main():
    p = argparse.ArgumentParser(description="录屏拆帧诊断工具集")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info"); s.add_argument("video"); s.set_defaults(fn=cmd_info)

    s = sub.add_parser("extract")
    s.add_argument("video"); s.add_argument("outdir")
    s.add_argument("--interval", type=float, default=0.5)
    s.add_argument("--win", nargs="*", help="时间窗列表, 形如 8.0-9.5 13.0-17.5")
    s.add_argument("--quality", type=int, default=88)
    s.set_defaults(fn=cmd_extract)

    s = sub.add_parser("sheet")
    s.add_argument("framedir"); s.add_argument("out")
    s.add_argument("--cols", type=int, default=5); s.add_argument("--tw", type=int, default=360)
    s.set_defaults(fn=cmd_sheet)

    s = sub.add_parser("crop")
    s.add_argument("video"); s.add_argument("out")
    s.add_argument("--t", type=float, required=True); s.add_argument("--box", required=True)
    s.add_argument("--zoom", type=float, default=3.0)
    s.set_defaults(fn=cmd_crop)

    s = sub.add_parser("probe")
    s.add_argument("video")
    s.add_argument("--t", type=float, required=True); s.add_argument("--box", required=True)
    s.set_defaults(fn=cmd_probe)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
