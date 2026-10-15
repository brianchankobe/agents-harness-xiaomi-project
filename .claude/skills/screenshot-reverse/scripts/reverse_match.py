#!/usr/bin/env python3
"""截图区域像素反推：错误区域（blob）里的内容，是参考图的哪一部分、经过什么变换得到的。

用法:
  reverse_match.py --shot 截图.png --blob-mask 区域掩码.png [--ref 参考图.png] --out 输出目录

  --shot       含错误区域的截图
  --blob-mask  与截图同尺寸的灰度图，白色(>127)=错误区域
  --ref        参考图。默认用截图本身「去掉错误区域」的部分（问题内容常来自同一画面的别处）
  --out        输出目录，写 compare.jpg（左:实际 / 中:按拟合变换合成 / 右:吻合区域）和 result.json
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

DIFF_TOL = 60       # 逐像素吻合判定阈值（各通道绝对差）
RATIO = 0.85        # Lowe ratio test（截图被 JPEG 压缩、区域小，0.75 太严）
UPSCALE = 2         # 检测前放大倍数；1 倍在本单实测只有 2~6 个内点，2 倍 + 低对比度阈值才稳定
CONTRAST = 0.02     # SIFT contrastThreshold，默认 0.04 会丢掉低纹理区域的点
RANSAC_THR = 5.0    # RANSAC 重投影误差（像素）


def keypoints(img, mask=None):
    """放大后检测，返回的坐标已除回原图尺度。"""
    sift = cv2.SIFT_create(contrastThreshold=CONTRAST)
    big = cv2.resize(img, None, fx=UPSCALE, fy=UPSCALE, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(big, cv2.COLOR_BGR2GRAY)
    big_mask = None if mask is None else cv2.resize(mask, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_NEAREST)
    kps, desc = sift.detectAndCompute(gray, big_mask)
    for k in kps:
        k.pt = (k.pt[0] / UPSCALE, k.pt[1] / UPSCALE)
    return kps, desc


def match(kp_blob, d_blob, kp_ref, d_ref):
    """blob -> ref 方向匹配：每个 blob 特征点在参考图里找最近邻（ratio test），
    且要求同一个参考点不被多个 blob 点占用，避免多对一匹配拟合出退化模型。"""
    best = {}
    for pair in cv2.BFMatcher().knnMatch(d_blob, d_ref, k=2):
        if len(pair) < 2 or pair[0].distance >= RATIO * pair[1].distance:
            continue
        m = pair[0]
        if m.trainIdx not in best or m.distance < best[m.trainIdx].distance:
            best[m.trainIdx] = m
    good = list(best.values())
    blob_pts = np.float32([kp_blob[g.queryIdx].pt for g in good])
    ref_pts = np.float32([kp_ref[g.trainIdx].pt for g in good])
    return ref_pts, blob_pts


def describe(M):
    """把 2x3 仿射矩阵拆成可读量: 行列式符号(镜像/转置)、缩放、旋转角。"""
    A = M[:, :2]
    det = float(np.linalg.det(A))
    sx = float(np.hypot(A[0, 0], A[1, 0]))
    sy = float(np.hypot(A[0, 1], A[1, 1]))
    angle = float(np.degrees(np.arctan2(A[1, 0], A[0, 0])))
    return {
        "matrix": [[round(float(v), 4) for v in row] for row in M],
        "det_sign": "mirror/transpose" if det < 0 else "rotation-only",
        "scale_x": round(sx, 3),
        "scale_y": round(sy, 3),
        "angle_deg": round(angle, 1),
    }


def coverage(ref_img, shot, blob, M):
    """用变换后的参考图重建 blob 区域，统计有效像素中与实际吻合的比例（自洽检验，不是独立证据）。"""
    h, w = shot.shape[:2]
    synth = cv2.warpAffine(ref_img, M, (w, h), flags=cv2.INTER_LINEAR)
    valid = cv2.warpAffine(np.full(ref_img.shape[:2], 255, np.uint8), M, (w, h)) > 127
    diff = np.abs(synth.astype(int) - shot.astype(int)).max(axis=2)
    region = blob > 127
    inside = region & valid
    ok = inside & (diff < DIFF_TOL)
    cov = float(inside.sum() / max(region.sum(), 1))
    match_rate = float(ok.sum() / max(inside.sum(), 1))
    return synth, ok, cov, match_rate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", required=True)
    ap.add_argument("--blob-mask", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    shot = cv2.imread(a.shot)
    blob = cv2.imread(a.blob_mask, cv2.IMREAD_GRAYSCALE)
    if shot is None or blob is None:
        sys.exit("读取截图或掩码失败")
    if blob.shape != shot.shape[:2]:
        sys.exit(f"掩码尺寸 {blob.shape[::-1]} 与截图 {shot.shape[1::-1]} 不一致")

    inv = cv2.bitwise_not(cv2.dilate(blob, np.ones((15, 15), np.uint8)))
    if a.ref:
        ref_img = cv2.imread(a.ref)
        ref_mask = None
    else:
        ref_img, ref_mask = shot, inv
    kp_blob, d_blob = keypoints(shot, (blob > 127).astype(np.uint8) * 255)
    kp_ref, d_ref = keypoints(ref_img, ref_mask)
    if d_blob is None or d_ref is None or len(kp_blob) < 8 or len(kp_ref) < 8:
        sys.exit(f"特征点太少（blob={0 if d_blob is None else len(kp_blob)}，ref={0 if d_ref is None else len(kp_ref)}），区域缺纹理，不适合此方法")
    src, dst = match(kp_blob, d_blob, kp_ref, d_ref)   # src=参考图坐标, dst=blob 坐标
    print(f"特征点 blob={len(kp_blob)} ref={len(kp_ref)}，通过 ratio test 的匹配 {len(src)}")
    if len(src) < 6:
        sys.exit("匹配太少，无法拟合；结论=没找到同源内容（可能不是这张参考图）")

    models = {
        "similarity(旋转+缩放+平移，无镜像)": cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=RANSAC_THR),
        "affine(允许镜像/转置/剪切)": cv2.estimateAffine2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=RANSAC_THR),
    }
    os.makedirs(a.out, exist_ok=True)
    results, best = {}, None
    for name, (M, inl) in models.items():
        if M is None:
            results[name] = {"inliers": 0}
            continue
        n = int(inl.sum())
        synth, ok, cov, rate = coverage(ref_img, shot, blob, M)
        results[name] = {"inliers": n, "coverage": round(cov, 3), "match_rate": round(rate, 3), **describe(M)}
        if best is None or (n, rate) > (best[0], best[1]):
            best = (n, rate, name, synth, ok)
        print(f"[{name}] 内点 {n}，覆盖率 {cov:.0%}，吻合率 {rate:.0%}，{results[name]['det_sign']}，缩放 {results[name]['scale_x']}/{results[name]['scale_y']}，角度 {results[name]['angle_deg']}°")

    if best:
        _, _, name, synth, ok = best
        panel = [shot, synth, np.dstack([ok.astype(np.uint8) * 255] * 3)]
        cv2.imwrite(os.path.join(a.out, "compare.jpg"), np.hstack(panel))
        print(f"最优模型: {name}，对比图 {a.out}/compare.jpg")
    with open(os.path.join(a.out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
