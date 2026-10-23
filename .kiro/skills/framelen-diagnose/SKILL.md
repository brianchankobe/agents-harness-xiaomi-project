---
name: framelen-diagnose
description: "结合问题描述对录屏进行拆帧诊断：拆帧→分析帧截图→识别与问题现象关联的帧→提取关键帧→输出录屏分析报告，产物落盘到问题工作目录。用于锁屏生态诊断中把录屏证据结构化。触发词：录屏拆帧、拆帧分析、录屏分析、分析录屏、视频拆帧诊断、关键帧提取、framelen-diagnose、video frame diagnose。输入：问题工作目录下的录屏文件 + 问题标题/现象描述。依赖：python3 + opencv(cv2)，无需 ffmpeg。"
---

# 录屏拆帧诊断

把一段录屏，围绕给定的问题现象，转化为「时间线 + 关键帧 + 量化证据 + 报告」的结构化产出，落盘到问题工作目录供后续 /harness-plan、/debug 复用。

## 核心原则

1. **问题描述驱动**：始终带着「要找什么现象」去看帧，不做无关罗列。先读懂问题标题/描述，明确待验证的现象（如"某图标颜色不一致"）。
2. **两级拆帧**：先全程等间隔拆帧还原操作时间线，再对与现象相关的时间窗精细拆帧，避免一上来高帧率产出海量无用帧。
3. **看图靠自己 + 工具兜底**：优先用自身视觉能力直接读关键帧（最可靠）；`recognize_image` 等外部识别可能截断或错标时间戳，仅作辅助，结论以直接读图为准。
4. **可量化就量化**：颜色/亮度/尺寸类差异用 `probe` 取前景/背景 RGB 与灰度给出数字，避免"看起来不一样"这类主观描述。
5. **只报现象，不越位下代码根因**：本阶段确认现象是否成立 + 给出根因方向，代码级定位留给 /debug、/locate。

## 前置

- 已有问题工作目录（`issue-mgmt/issues/<IssueKey>/`，由 issue-workdir-init 创建）。
- 录屏已落盘于 `attachments/video/`。产出统一写入该工作目录下的 `analysis/`。
- 环境需 `python3 -c "import cv2"` 可用（本环境为 opencv 5.0）。若缺失再考虑 ffmpeg 或安装。

## 工具

统一用 `scripts/frame_tools.py`（OpenCV 实现，无需 ffmpeg），坐标为原始分辨率像素，时间单位秒：

```bash
S=<skill>/scripts/frame_tools.py
python3 $S info    <video>                                    # 元信息
python3 $S extract <video> <outdir> --interval 0.5            # 全程等间隔拆帧
python3 $S extract <video> <outdir> --interval 0.1 --win 8.0-9.5 13.0-17.5  # 精细拆帧(多窗口)
python3 $S sheet   <framedir> <out.jpg> --cols 5              # 缩略图拼图(带时间戳标签)
python3 $S crop    <video> <out.jpg> --t 6.8 --box x0,y0,x1,y1 --zoom 3     # 裁剪放大
python3 $S probe   <video> --t 14.5 --box x0,y0,x1,y1         # 区域前景/背景取色量化
```

## 工作流

### Step 1 — 准备
- 读问题标题/描述，写下**待验证现象**一句话（例：个性化"加载中"图标与编辑器"正在应用"图标颜色是否一致）。
- `info` 拿视频元信息（fps/时长/尺寸）；建 `analysis/{frames_all,frames_fine,keyframes}`。
- 注意屏幕内录时钟与视频 t0 的对应关系，报告中两者都标。

### Step 2 — 全程拆帧 + 时间线还原
- `extract --interval 0.5`（长视频可 1.0）拆到 `frames_all/`。
- `sheet` 生成 1~2 张拼图快速扫描。
- **直接读图**（分批 read Image）还原操作时间线：每段在做什么界面/操作，标出屏幕时钟。
- 标注哪些时间段与待验证现象**关联**。

### Step 3 — 关联窗口精细拆帧
- 对关联时间窗 `extract --interval 0.1 --win a-b ...` 拆到 `frames_fine/`。
- 精读，定位现象最清晰的帧（如加载态/异常态出现的确切时刻）。

### Step 4 — 提取关键帧 + 量化
- 把关键帧（现象帧 + 正常对照帧 + 结果帧）另存到 `keyframes/`，命名带含义与时间：`KF2_个性化_加载中_18-35-09.jpg`。
- 对现象区域 `crop --zoom 3` 放大留证；涉及两态对比时可并排拼成 `COMPARE_*.jpg`。
- 可量化差异用 `probe` 取色，形成对比表（前景 RGB / 灰度 / 背景 RGB）。
- 关键帧要经自身视觉复核确认，再写进结论。

### Step 5 — 输出报告
- 按 `references/report-template.md` 写 `analysis/录屏分析报告.md`：视频信息、操作时间线、关键帧索引、核心结论（含量化表）、证据文件索引、后续建议。
- 结论只判定现象是否成立 + 根因方向；不写代码级定位。

## 产出结构

```
issue-mgmt/issues/<IssueKey>/analysis/
├── frames_all/      # 全程等间隔拆帧
├── frames_fine/     # 关联窗口精细拆帧
├── keyframes/       # 关键帧 + 裁剪(CROP_) + 对比(COMPARE_)
├── sheet_*.jpg      # 时间线总览拼图
└── 录屏分析报告.md
```

## 常见坑

- **外部识别时间戳错位**：`recognize_image` 可能把 t8 的内容说成别的时刻，务必以直接读图为准。
- **seek 精度**：`CAP_PROP_POS_MSEC` 定位有 ±1 帧误差，精细定位时在目标附近多抽几帧再挑。
- **box 用原始分辨率坐标**：拼图/缩略图是缩放后的，取 box 坐标要回到原始帧尺寸（`info` 的 size）。
- **无 ffmpeg**：本工具全程用 cv2，不要退回 ffmpeg 命令；确需时先确认环境。
