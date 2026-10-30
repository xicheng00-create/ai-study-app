#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视频视觉层体检（接 VideoKit，2026-10-28 重写）。

旧版体检脚本检查的是老渲染器的皮肤/镜头/开场器（`script.py` + `video_base.py`），
那套已在 2026-10-22 被 `~/VideoKit/videokit` 取代。旧断言对象消失后脚本还在跑，
容易给「全绿」的假信号 —— 所以旧脚本整份归档到 `scripts/_retired_20261028/`，
这里换成针对 VideoKit 的真断言。

用法：
    python3 scripts/video_visual_audit.py            # 全绿才算过
    python3 scripts/video_visual_audit.py --card X   # 指定卡片
    python3 scripts/video_visual_audit.py --red      # 反证：错位判据必须真红

退出码：0 通过；1 有失败。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VK = Path(os.environ.get("VIDEOKIT_HOME", Path.home() / "VideoKit"))
PY = os.environ.get("VIDEOKIT_PYTHON", sys.executable)
# 默认用合规范例卡（app 里 10-26 那张是旧格式：19 场 / 77 秒，会如实地报红）
DEFAULT_CARD = VK / "cards" / "ziwo-yanshen-2026-10-27.json"

fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("✓ " if ok else "✗ ") + name + (("  " + detail) if detail else ""))
    if not ok:
        fails.append(name)


def _run(args: list[str]) -> tuple[int, str]:
    env = dict(os.environ, PYTHONPATH=str(VK))
    env.setdefault("VIDEOKIT_MANIM", str(Path.home() / ".hermes/profiles/brain/workspace/venvs/manim312/bin/manim"))
    p = subprocess.run([PY, "-m", *args], capture_output=True, text=True, env=env, timeout=900)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def red_proof() -> None:
    """判据自检：故意喂一组错的几何，必须报红。"""
    sys.path.insert(0, str(VK))
    from videokit.aligncheck import _check_crossout  # noqa: E402
    from videokit.stylepack import load  # noqa: E402
    import numpy as np

    arr = np.zeros((1280, 720, 3), dtype=int)
    bad, _ = _check_crossout(arr, load(None), [{"kind": "crossout", "box_bottom": 1.0, "tag_top": 0.95}])
    check("反证：红字贴框（0.05 单位）必须被判红", bool(bad), "; ".join(bad)[:80])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--card", default=str(DEFAULT_CARD))
    ap.add_argument("--red", action="store_true", help="反证模式：错位判据必须真红")
    args = ap.parse_args()

    check("VideoKit 在位", (VK / "videokit" / "cli.py").is_file(), str(VK))
    if fails:
        return 1

    card = Path(args.card)
    check("待检卡片存在", card.is_file(), str(card))
    if fails:
        return 1

    rc, out = _run(["videokit.check", str(card)])
    check("硬错闸门通过（场数/时长/末场出处）", rc == 0, out.strip().splitlines()[-1][:120] if out.strip() else "")

    rc, out = _run(["videokit.aligncheck", str(card)])
    tail = [ln for ln in out.strip().splitlines() if ln.strip()][-1:] or [""]
    check("对齐自检通过（序号/红字/枝线）", rc == 0, tail[0][:120])

    if args.red:
        red_proof()

    print("\n结论：%s" % ("全部通过" if not fails else "%d 项失败" % len(fails)))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
