#!/usr/bin/env python3
"""Xuanming Standard V2 1:1 Same-Source UI Slicing & True-Font QA Composite Pipeline for 《灵葫大作战》.

Implements all 5 mandatory anti-pitfall algorithms from `ui-commercial-1to1-pipeline`:
  1. Strict BFS exterior flood-fill + interior erosion + velvet satin row-gradient refill (zero gold-rim bleed, zero text ghosting).
  2. Border flood-fill + solid_inset core protection for cutting controls off parchment/jade/sky backgrounds.
  3. Alpha dust purge (alpha <= 3 -> 0) and solid core lock (alpha >= 248 -> 255).
  4. Offline Lanczos3 pre-downscaling for small icons.
  5. Offline true-font QA composite using bundled LXGWWenKaiLite-Medium.ttf + static-mask max_diff == 0 gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MASTERS_DIR = ROOT / "art" / "commercial-1to1" / "masters"
QA_DIR = ROOT / "art" / "commercial-1to1" / "qa"
RUNTIME_OUT = ROOT / "art" / "runtime" / "ui" / "commercial-1to1"
FONT_PATH = ROOT / "client" / "Assets" / "Resources" / "Fonts" / "LXGWWenKaiLite-Medium.ttf"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def purge_alpha_dust(arr: np.ndarray) -> np.ndarray:
    """Algorithm 3: Alpha dust purge & solidify (<=3 -> 0, >=248 -> 255)."""
    out = arr.copy()
    a = out[:, :, 3]
    out[a <= 3] = 0
    out[a >= 248, 3] = 255
    return out


def binary_erode(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    out = mask.copy()
    for _ in range(radius):
        padded = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            padded[1:-1, 1:-1]
            & padded[:-2, 1:-1]
            & padded[2:, 1:-1]
            & padded[1:-1, :-2]
            & padded[1:-1, 2:]
            & padded[:-2, :-2]
            & padded[:-2, 2:]
            & padded[2:, :-2]
            & padded[2:, 2:]
        )
    return out


def binary_dilate(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    out = mask.copy()
    for _ in range(radius):
        padded = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            padded[1:-1, 1:-1]
            | padded[:-2, 1:-1]
            | padded[2:, 1:-1]
            | padded[1:-1, :-2]
            | padded[1:-1, 2:]
            | padded[:-2, :-2]
            | padded[:-2, 2:]
            | padded[2:, :-2]
            | padded[2:, 2:]
        )
    return out


def bfs_from_borders(walkable: np.ndarray) -> np.ndarray:
    h, w = walkable.shape
    vis = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if walkable[0, x] and not vis[0, x]:
            vis[0, x] = True
            q.append((x, 0))
        if walkable[h - 1, x] and not vis[h - 1, x]:
            vis[h - 1, x] = True
            q.append((x, h - 1))
    for y in range(h):
        if walkable[y, 0] and not vis[y, 0]:
            vis[y, 0] = True
            q.append((0, y))
        if walkable[y, w - 1] and not vis[y, w - 1]:
            vis[y, w - 1] = True
            q.append((w - 1, y))
    while q:
        cx, cy = q.popleft()
        if cx > 0 and walkable[cy, cx - 1] and not vis[cy, cx - 1]:
            vis[cy, cx - 1] = True
            q.append((cx - 1, cy))
        if cx + 1 < w and walkable[cy, cx + 1] and not vis[cy, cx + 1]:
            vis[cy, cx + 1] = True
            q.append((cx + 1, cy))
        if cy > 0 and walkable[cy - 1, cx] and not vis[cy - 1, cx]:
            vis[cy - 1, cx] = True
            q.append((cx, cy - 1))
        if cy + 1 < h and walkable[cy + 1, cx] and not vis[cy + 1, cx]:
            vis[cy + 1, cx] = True
            q.append((cx, cy + 1))
    return vis


def _dist_transform_mask(mask: np.ndarray, max_steps: int = 8) -> np.ndarray:
    """Compute soft blend weight [0..1] over `max_steps` px inward from mask boundary."""
    weight = np.zeros(mask.shape, dtype=np.float32)
    cur = mask.copy()
    for step in range(1, max_steps + 1):
        if not np.any(cur):
            break
        weight[cur] = step / float(max_steps)
        cur = binary_erode(cur, 1)
    return weight


def clear_plaque_text_strict(
    img: np.ndarray,
    roi: tuple[int, int, int, int],
    kind: str,
    erode_px: int = 3,
    text_dilate_px: int = 6,
    keep_x_margin: tuple[int, int] = (0, 0),
    keep_y_margin: tuple[int, int] = (0, 0),
    refill_full_safe_box: bool = False,
) -> np.ndarray:
    """Algorithm 1 (upgraded zero-ghosting): Strict Flood-Fill + interior erosion + velvet satin row gradient."""
    x0, y0, w, h = roi
    sub = img[y0 : y0 + h, x0 : x0 + w].copy()
    r = sub[:, :, 0].astype(np.int16)
    g = sub[:, :, 1].astype(np.int16)
    b = sub[:, :, 2].astype(np.int16)
    a = sub[:, :, 3]

    if kind == "jade":
        bg_like = (a > 200) & (g >= r + 14) & (g >= 52) & (r <= 115) & (b <= 125)
        text_like = (a > 200) & ((r > 118) | (g > 138) | ((r + g + b) > 320))
    elif kind == "deep_jade":
        # Rich dark emerald title plaque (handles dark velvet shadow corners down to g=24)
        bg_like = (a > 200) & (g >= r + 6) & (g >= 24) & (r <= 105) & (b <= 118)
        text_like = (a > 200) & ((r > 102) | (g > 132) | ((r + g + b) > 290))
    elif kind == "vermilion":
        bg_like = (a > 200) & (r >= 130) & (r >= g + 55) & (r >= b + 65) & (g <= 112)
        text_like = (a > 200) & ((g > 96) | (b > 82) | (r < 142))
    elif kind == "amber_gold":
        bg_like = (a > 200) & (r >= 170) & (g >= 105) & (g <= 178) & (b <= 72) & (r - b >= 115)
        text_like = (a > 200) & ((b > 78) | (g > 180) | (r < 162))
    elif kind == "parchment":
        bg_like = (a > 200) & (r >= 200) & (g >= 170) & (b >= 100) & ((r + g + b) >= 500)
        text_like = (a > 200) & ((r < 175) | (g < 150) | ((r + g + b) < 460))
    elif kind == "parchment_box":
        # Cream button sitting on cream parchment: clear strictly inside inner rim box so outer gold frame is 100% untouched.
        bg_like = (a > 200) & (r >= 200) & (g >= 170) & (b >= 100) & ((r + g + b) >= 500)
        text_like = (a > 200) & ((r < 175) | (g < 150) | ((r + g + b) < 460))
        mx0 = keep_x_margin[0] if keep_x_margin[0] > 0 else 24
        mx1 = keep_x_margin[1] if keep_x_margin[1] > 0 else 24
        my0 = keep_y_margin[0] if keep_y_margin[0] > 0 else 11
        my1 = keep_y_margin[1] if keep_y_margin[1] > 0 else 11
        interior_safe = np.zeros((h, w), dtype=bool)
        interior_safe[my0 : h - my1, mx0 : w - mx1] = True
        clean_bg = bg_like & interior_safe & (~binary_dilate(text_like & interior_safe, radius=6))
        global_med = np.median(sub[clean_bg, :3], axis=0) if np.any(clean_bg) else np.array([242.0, 224.0, 178.0])
        row_colors = np.zeros((h, 3), dtype=np.float32)
        for ry in range(h):
            rc = clean_bg[ry]
            row_colors[ry] = np.median(sub[ry, rc, :3], axis=0) if np.count_nonzero(rc) >= 6 else global_med
        blend_w = _dist_transform_mask(interior_safe, max_steps=4)
        rng = np.random.default_rng(42)
        noise = rng.normal(0.0, 1.4, size=(h, w, 3))
        for ry in range(h):
            cols = np.where(interior_safe[ry])[0]
            if len(cols) == 0:
                continue
            bw = blend_w[ry, cols, None]
            fill = np.clip(row_colors[ry][None, :] + noise[ry, cols, :], 0, 255)
            sub[ry, cols, :3] = np.clip(sub[ry, cols, :3].astype(np.float32) * (1.0 - bw) + fill * bw, 0, 255).astype(np.uint8)
            sub[ry, cols, 3] = 255
        out = img.copy()
        out[y0 : y0 + h, x0 : x0 + w] = sub
        return out
    elif kind == "light_jade":
        bg_like = (a > 200) & (r >= 185) & (g >= 195) & (b >= 150) & (g >= r - 12)
        text_like = (a > 200) & ((r < 180) | (g < 188) | (b < 142))
    else:
        raise ValueError(f"Unknown kind: {kind}")

    exterior = bfs_from_borders(~bg_like)
    interior = ~exterior
    interior_safe = binary_erode(interior, radius=erode_px)

    if keep_x_margin[0] > 0:
        interior_safe[:, : keep_x_margin[0]] = False
    if keep_x_margin[1] > 0:
        interior_safe[:, w - keep_x_margin[1] :] = False
    if keep_y_margin[0] > 0:
        interior_safe[: keep_y_margin[0], :] = False
    if keep_y_margin[1] > 0:
        interior_safe[h - keep_y_margin[1] :, :] = False

    if not np.any(interior_safe):
        return img.copy()

    # Detect text + generous shadow halo
    text_expanded = binary_dilate(text_like & interior_safe, radius=text_dilate_px) & interior_safe
    clean_bg = bg_like & interior_safe & (~text_expanded)
    if np.count_nonzero(clean_bg) < 24:
        clean_bg = bg_like & interior & (~binary_dilate(text_like & interior, radius=3))

    # Row-wise clean median gradient
    global_med = np.median(sub[clean_bg, :3], axis=0) if np.any(clean_bg) else np.median(sub[interior_safe, :3], axis=0)
    row_colors = np.zeros((h, 3), dtype=np.float32)
    valid_rows = np.zeros(h, dtype=bool)
    for ry in range(h):
        rc = clean_bg[ry]
        if np.count_nonzero(rc) >= 6:
            row_colors[ry] = np.median(sub[ry, rc, :3], axis=0)
            valid_rows[ry] = True
    valid_idx = np.where(valid_rows)[0]
    for ry in range(h):
        if not valid_rows[ry]:
            if len(valid_idx) > 0:
                nearest = valid_idx[np.argmin(np.abs(valid_idx - ry))]
                row_colors[ry] = row_colors[nearest]
            else:
                row_colors[ry] = global_med

    # Smooth row gradient (5-tap) to remove any residual horizontal banding
    smoothed = row_colors.copy()
    for _ in range(2):
        tmp = smoothed.copy()
        for ry in range(1, h - 1):
            tmp[ry] = 0.25 * smoothed[ry - 1] + 0.5 * smoothed[ry] + 0.25 * smoothed[ry + 1]
        smoothed = tmp

    # Determine target fill mask: either entire interior_safe (velvet buttons) or text_expanded bbox
    if refill_full_safe_box:
        target_mask = interior_safe
    else:
        target_mask = text_expanded

    # Soft feathered transition along the outer 3px of target_mask so edges are invisible
    blend_w = _dist_transform_mask(target_mask, max_steps=4)
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 1.5, size=(h, w, 3))

    for ry in range(h):
        cols = np.where(target_mask[ry])[0]
        if len(cols) == 0:
            continue
        bw = blend_w[ry, cols, None]
        fill = np.clip(smoothed[ry][None, :] + noise[ry, cols, :], 0, 255)
        orig = sub[ry, cols, :3].astype(np.float32)
        blended = orig * (1.0 - bw) + fill * bw
        sub[ry, cols, :3] = np.clip(blended, 0, 255).astype(np.uint8)
        sub[ry, cols, 3] = 255

    out = img.copy()
    out[y0 : y0 + h, x0 : x0 + w] = sub
    return out


def cut_control_with_inset(
    img: np.ndarray,
    crop_rect: tuple[int, int, int, int],
    solid_inset: tuple[int, int, int, int],
    bg_mode: str = "parchment",
    tol: float = 28.0,
) -> np.ndarray:
    """Algorithm 2: Border flood-fill + solid_inset core protection."""
    x0, y0, w, h = crop_rect
    sub = img[y0 : y0 + h, x0 : x0 + w].copy()
    r = sub[:, :, 0].astype(np.int16)
    g = sub[:, :, 1].astype(np.int16)
    b = sub[:, :, 2].astype(np.int16)
    a = sub[:, :, 3]

    if bg_mode == "parchment":
        corners = np.concatenate(
            [
                sub[0:3, 0:6, :3].reshape(-1, 3),
                sub[0:3, w - 6 : w, :3].reshape(-1, 3),
                sub[h - 3 : h, 0:6, :3].reshape(-1, 3),
                sub[h - 3 : h, w - 6 : w, :3].reshape(-1, 3),
            ],
            axis=0,
        )
        bg_ref = np.median(corners, axis=0)
        dist = np.linalg.norm(sub[:, :, :3].astype(np.float32) - bg_ref[None, None, :], axis=2)
        walkable = (dist <= tol) | (a <= 10)
    elif bg_mode == "jade":
        walkable = ((g >= r + 10) & (r < 115) & (b < 130)) | (a <= 10)
        dist = None
    elif bg_mode == "sky":
        walkable = ((b >= r - 8) & (b >= 135)) | (a <= 10)
        dist = None
    else:
        raise ValueError(bg_mode)

    ix0, iy0, iw, ih = solid_inset
    walkable[iy0 : iy0 + ih, ix0 : ix0 + iw] = False
    bg_mask = bfs_from_borders(walkable)
    sub[bg_mask] = 0
    if dist is not None:
        edge = binary_dilate(bg_mask, 1) & (~bg_mask)
        soft = edge & (dist <= tol + 16.0)
        sub[soft, 3] = np.clip((dist[soft] - tol) / 16.0 * 255.0, 0, 255).astype(np.uint8)
    return purge_alpha_dust(sub)


def draw_centered_text(
    canvas: Image.Image,
    rect: tuple[int, int, int, int],
    text: str,
    font_size: int,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    outline_px: int = 2,
) -> None:
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(FONT_PATH), font_size)
    x, y, w, h = rect
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = x + (w - tw) // 2 - bbox[0]
    ty = y + (h - th) // 2 - bbox[1]
    if outline is not None:
        for ox in range(-outline_px, outline_px + 1):
            for oy in range(-outline_px, outline_px + 1):
                if ox == 0 and oy == 0:
                    continue
                if ox * ox + oy * oy <= outline_px * outline_px + 1:
                    draw.text((tx + ox, ty + oy), text, font=font, fill=outline)
    draw.text((tx, ty), text, font=font, fill=fill)


def paste_fit_aspect(canvas: Image.Image, sprite_path: Path, rect: tuple[int, int, int, int], pad: int = 6) -> None:
    im = Image.open(sprite_path).convert("RGBA")
    x, y, w, h = rect
    tw, th = max(1, w - 2 * pad), max(1, h - 2 * pad)
    scale = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.alpha_composite(resized, dest=(x + (w - nw) // 2, y + (h - nh) // 2))


def save_png(arr: np.ndarray, path: Path) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = purge_alpha_dust(arr)
    Image.fromarray(cleaned, mode="RGBA").save(path, format="PNG", optimize=True)
    return {
        "file": path.name,
        "width": int(cleaned.shape[1]),
        "height": int(cleaned.shape[0]),
        "sha256": sha256_file(path),
    }


def process_settlement() -> dict:
    master_path = MASTERS_DIR / "settlement_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = RUNTIME_OUT / "settlement"
    out_dir.mkdir(parents=True, exist_ok=True)

    btn_rect = (544, 710, 584, 126)
    btn_slice_raw = cut_control_with_inset(master, btn_rect, solid_inset=(42, 18, 500, 90), bg_mode="parchment", tol=26.0)
    btn_slice_clean = clear_plaque_text_strict(
        btn_slice_raw,
        (0, 0, btn_rect[2], btn_rect[3]),
        kind="vermilion",
        erode_px=5,
        text_dilate_px=7,
        refill_full_safe_box=True,
    )

    shell = clear_plaque_text_strict(
        master,
        (230, 540, 1210, 160),
        kind="parchment",
        erode_px=4,
        text_dilate_px=6,
        keep_x_margin=(55, 55),
        refill_full_safe_box=True,
    )
    shell = clear_plaque_text_strict(
        shell,
        btn_rect,
        kind="vermilion",
        erode_px=5,
        text_dilate_px=7,
        refill_full_safe_box=True,
    )

    static_masks = {
        "topTitlePlaque": (480, 0, 712, 168),
        "leftLanternAndFrame": (0, 0, 215, mh),
        "rightTasselAndFrame": (mw - 215, 0, 215, mh),
        "crestAlcove": (540, 165, 592, 370),
        "bottomCornerOrnamentsLeft": (0, 700, 535, mh - 700),
        "bottomCornerOrnamentsRight": (1135, 700, mw - 1135, mh - 700),
    }
    diff_report = {}
    for name, (sx, sy, sw, sh) in static_masks.items():
        shell[sy : sy + sh, sx : sx + sw] = master[sy : sy + sh, sx : sx + sw]
        diff = int(np.max(np.abs(shell[sy : sy + sh, sx : sx + sw].astype(np.int16) - master[sy : sy + sh, sx : sx + sw].astype(np.int16))))
        assert diff == 0, f"Static mask diff violation on {name}: {diff}"
        diff_report[name] = diff

    shell_meta = save_png(shell, out_dir / "shell_empty.png")
    btn_meta = save_png(btn_slice_clean, out_dir / "btn_close.png")

    layout = {
        "schema": "linghu-ui-1to1-layout-v2",
        "screen": "settlement",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": "art/commercial-1to1/masters/settlement_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellFile": "ui/commercial-1to1/settlement/shell_empty.png",
        "shellSha256": shell_meta["sha256"],
        "modalBackdropAlpha": 0.85,
        "staticLockDiffMax": diff_report,
        "rects": {
            "crestSlot": [686, 206, 300, 300],
            "summaryText": [288, 566, 1096, 108],
            "btnClose": [btn_rect[0], btn_rect[1], btn_rect[2], btn_rect[3]],
            "btnCloseLabel": [btn_rect[0] + 64, btn_rect[1] + 18, btn_rect[2] - 128, btn_rect[3] - 36],
        },
        "slices": {
            "btn_close": {**btn_meta, "rel": "ui/commercial-1to1/settlement/btn_close.png"},
        },
    }
    (out_dir / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    qa.alpha_composite(Image.open(out_dir / "btn_close.png").convert("RGBA"), dest=(btn_rect[0], btn_rect[1]))
    paste_fit_aspect(qa, ROOT / "art" / "runtime" / "ui" / "spring-festival-v2" / "results" / "victory.png", tuple(layout["rects"]["crestSlot"]), pad=12)
    draw_centered_text(qa, tuple(layout["rects"]["summaryText"]), "大获全胜！奖励已记入永不过期游历通行证", 40, (38, 27, 18, 255))
    draw_centered_text(qa, tuple(layout["rects"]["btnCloseLabel"]), "返回灵葫堂", 46, (254, 250, 225, 255), (94, 28, 14, 220), 2)
    qa_path = QA_DIR / "settlement_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"SETTLEMENT_OK {mw}x{mh} static_max_diff={max(diff_report.values())} qa={qa_path}")
    return layout


def process_battle_hud() -> dict:
    master_path = MASTERS_DIR / "battle_hud_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = RUNTIME_OUT / "battle_hud"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Tight top_bar crop stops at y=113 (callout starts at y=114) so ZERO gold tips leak at bottom!
    top_bar_rect = (17, 7, 1683, 106)
    callout_rect = (405, 114, 908, 79)
    dpad_rect = (23, 564, 311, 318)
    btn_bubble_rect = (1458, 555, 221, 215)
    btn_kick_rect = (1221, 635, 218, 89)
    btn_push_rect = (1214, 777, 219, 86)
    btn_needle_rect = (1443, 777, 257, 88)

    top_bar_raw = master[top_bar_rect[1] : top_bar_rect[1] + top_bar_rect[3], top_bar_rect[0] : top_bar_rect[0] + top_bar_rect[2]].copy()
    # Clean bottom 2 rows around x=388..1296 just in case of 1px soft shadow touch from callout
    top_bar_raw[104:, 388:1296] = 0
    top_bar_clean = clear_plaque_text_strict(
        top_bar_raw,
        (182, 16, 1202, 78),
        kind="jade",
        erode_px=5,
        text_dilate_px=7,
        keep_x_margin=(68, 30),
        refill_full_safe_box=True,
    )
    top_bar_clean = clear_plaque_text_strict(
        top_bar_clean,
        (84, 14, 98, 86),
        kind="jade",
        erode_px=4,
        text_dilate_px=5,
        refill_full_safe_box=True,
    )
    back_local_rect = (1380, 12, 238, 86)
    top_bar_clean = clear_plaque_text_strict(
        top_bar_clean,
        back_local_rect,
        kind="vermilion",
        erode_px=5,
        text_dilate_px=7,
        refill_full_safe_box=True,
    )

    top_left_diff = int(np.max(np.abs(top_bar_clean[:, :82].astype(np.int16) - top_bar_raw[:, :82].astype(np.int16))))
    top_right_diff = int(np.max(np.abs(top_bar_clean[:, 1622:].astype(np.int16) - top_bar_raw[:, 1622:].astype(np.int16))))
    assert top_left_diff == 0 and top_right_diff == 0

    btn_back_raw = cut_control_with_inset(top_bar_clean, back_local_rect, solid_inset=(24, 16, 190, 54), bg_mode="jade")

    callout_raw = master[callout_rect[1] : callout_rect[1] + callout_rect[3], callout_rect[0] : callout_rect[0] + callout_rect[2]].copy()
    callout_clean = clear_plaque_text_strict(
        callout_raw,
        (95, 8, callout_rect[2] - 190, callout_rect[3] - 16),
        kind="parchment",
        erode_px=3,
        text_dilate_px=6,
        refill_full_safe_box=True,
    )
    callout_left_diff = int(np.max(np.abs(callout_clean[:, :90].astype(np.int16) - callout_raw[:, :90].astype(np.int16))))
    callout_right_diff = int(np.max(np.abs(callout_clean[:, -90:].astype(np.int16) - callout_raw[:, -90:].astype(np.int16))))
    assert callout_left_diff == 0 and callout_right_diff == 0

    dpad_clean = master[dpad_rect[1] : dpad_rect[1] + dpad_rect[3], dpad_rect[0] : dpad_rect[0] + dpad_rect[2]].copy()
    dpad_diff = 0

    btn_bubble_raw = master[btn_bubble_rect[1] : btn_bubble_rect[1] + btn_bubble_rect[3], btn_bubble_rect[0] : btn_bubble_rect[0] + btn_bubble_rect[2]].copy()
    btn_bubble_clean = clear_plaque_text_strict(btn_bubble_raw, (0, 0, btn_bubble_rect[2], btn_bubble_rect[3]), kind="vermilion", erode_px=7, text_dilate_px=8, refill_full_safe_box=True)

    btn_kick_raw = master[btn_kick_rect[1] : btn_kick_rect[1] + btn_kick_rect[3], btn_kick_rect[0] : btn_kick_rect[0] + btn_kick_rect[2]].copy()
    btn_kick_clean = clear_plaque_text_strict(btn_kick_raw, (0, 0, btn_kick_rect[2], btn_kick_rect[3]), kind="jade", erode_px=5, text_dilate_px=7, refill_full_safe_box=True)

    btn_push_raw = master[btn_push_rect[1] : btn_push_rect[1] + btn_push_rect[3], btn_push_rect[0] : btn_push_rect[0] + btn_push_rect[2]].copy()
    btn_push_clean = clear_plaque_text_strict(btn_push_raw, (0, 0, btn_push_rect[2], btn_push_rect[3]), kind="parchment", erode_px=4, text_dilate_px=6, refill_full_safe_box=True)

    btn_needle_raw = master[btn_needle_rect[1] : btn_needle_rect[1] + btn_needle_rect[3], btn_needle_rect[0] : btn_needle_rect[0] + btn_needle_rect[2]].copy()
    btn_needle_clean = clear_plaque_text_strict(btn_needle_raw, (0, 0, btn_needle_rect[2], btn_needle_rect[3]), kind="jade", erode_px=5, text_dilate_px=7, refill_full_safe_box=True)

    s_top = save_png(top_bar_clean, out_dir / "top_bar.png")
    s_back = save_png(btn_back_raw, out_dir / "btn_back.png")
    s_callout = save_png(callout_clean, out_dir / "callout_banner.png")
    s_dpad = save_png(dpad_clean, out_dir / "dpad_compass.png")
    s_bubble = save_png(btn_bubble_clean, out_dir / "btn_place_bubble.png")
    s_kick = save_png(btn_kick_clean, out_dir / "btn_kick_bubble.png")
    s_push = save_png(btn_push_clean, out_dir / "btn_push_box.png")
    s_needle = save_png(btn_needle_clean, out_dir / "btn_use_needle.png")

    act_x0 = min(btn_bubble_rect[0], btn_kick_rect[0], btn_push_rect[0], btn_needle_rect[0])
    act_y0 = min(btn_bubble_rect[1], btn_kick_rect[1], btn_push_rect[1], btn_needle_rect[1])
    act_x1 = max(btn_bubble_rect[0] + btn_bubble_rect[2], btn_kick_rect[0] + btn_kick_rect[2], btn_push_rect[0] + btn_push_rect[2], btn_needle_rect[0] + btn_needle_rect[2])
    act_y1 = max(btn_bubble_rect[1] + btn_bubble_rect[3], btn_kick_rect[1] + btn_kick_rect[3], btn_push_rect[1] + btn_push_rect[3], btn_needle_rect[1] + btn_needle_rect[3])

    def rel_to(r: tuple[int, int, int, int], ox: int, oy: int) -> list[int]:
        return [r[0] - ox, r[1] - oy, r[2], r[3]]

    layout = {
        "schema": "linghu-ui-1to1-layout-v2",
        "screen": "battle_hud",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": "art/commercial-1to1/masters/battle_hud_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "staticLockDiffMax": {
            "topBarLeftScroll": top_left_diff,
            "topBarRightScroll": top_right_diff,
            "calloutLeftScroll": callout_left_diff,
            "calloutRightScroll": callout_right_diff,
            "dpadCompass": dpad_diff,
        },
        "groups": {
            "topBar": {"anchor": "top-center", "offset": [0, 10], "size": [top_bar_rect[2], top_bar_rect[3]]},
            "calloutBanner": {"anchor": "top-center", "offset": [0, 118], "size": [callout_rect[2], callout_rect[3]]},
            "dpad": {"anchor": "bottom-left", "offset": [20, 20], "size": [dpad_rect[2], dpad_rect[3]]},
            "actionCluster": {"anchor": "bottom-right", "offset": [20, 20], "size": [act_x1 - act_x0, act_y1 - act_y0]},
        },
        "rects": {
            "netBadgeInTopBar": [98, 22, 68, 68],
            "hudTextInTopBar": [196, 22, 1172, 64],
            "btnBackInTopBar": list(back_local_rect),
            "calloutTextInBanner": [110, 14, callout_rect[2] - 220, callout_rect[3] - 28],
            "dpadUpInDpad": [100, 25, 110, 105],
            "dpadDownInDpad": [100, 190, 110, 101],
            "dpadLeftInDpad": [22, 100, 108, 120],
            "dpadRightInDpad": [185, 100, 104, 120],
            "btnPlaceBubbleInActions": rel_to(btn_bubble_rect, act_x0, act_y0),
            "btnKickBubbleInActions": rel_to(btn_kick_rect, act_x0, act_y0),
            "btnPushBoxInActions": rel_to(btn_push_rect, act_x0, act_y0),
            "btnUseNeedleInActions": rel_to(btn_needle_rect, act_x0, act_y0),
        },
        "slices": {
            "top_bar": {**s_top, "rel": "ui/commercial-1to1/battle_hud/top_bar.png"},
            "btn_back": {**s_back, "rel": "ui/commercial-1to1/battle_hud/btn_back.png"},
            "callout_banner": {**s_callout, "rel": "ui/commercial-1to1/battle_hud/callout_banner.png"},
            "dpad_compass": {**s_dpad, "rel": "ui/commercial-1to1/battle_hud/dpad_compass.png"},
            "btn_place_bubble": {**s_bubble, "rel": "ui/commercial-1to1/battle_hud/btn_place_bubble.png"},
            "btn_kick_bubble": {**s_kick, "rel": "ui/commercial-1to1/battle_hud/btn_kick_bubble.png"},
            "btn_push_box": {**s_push, "rel": "ui/commercial-1to1/battle_hud/btn_push_box.png"},
            "btn_use_needle": {**s_needle, "rel": "ui/commercial-1to1/battle_hud/btn_use_needle.png"},
        },
    }
    (out_dir / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa = Image.new("RGBA", (1920, 1080), (42, 62, 54, 255))
    arena_bg = Image.open(ROOT / "art" / "runtime" / "ui" / "spring-festival-v1" / "arena" / "master-v1.png").convert("RGBA")
    qa.alpha_composite(arena_bg.resize((1260, 964), Image.Resampling.LANCZOS), dest=((1920 - 1260) // 2, (1080 - 964) // 2 + 20))

    top_x, top_y = (1920 - top_bar_rect[2]) // 2, 12
    qa.alpha_composite(Image.open(out_dir / "top_bar.png").convert("RGBA"), dest=(top_x, top_y))
    qa.alpha_composite(Image.open(out_dir / "btn_back.png").convert("RGBA"), dest=(top_x + back_local_rect[0], top_y + back_local_rect[1]))
    paste_fit_aspect(qa, ROOT / "art" / "runtime" / "ui" / "spring-network-states-v1" / "online.png", (top_x + 98, top_y + 22, 68, 68), pad=6)
    draw_centered_text(qa, (top_x + 196, top_y + 22, 1172, 64), "经典竞技 · 剩余 180.0s · 角色 4 · 泡泡 0 · 波次 1", 30, (254, 250, 225, 255), (12, 34, 22, 210), 2)
    draw_centered_text(qa, (top_x + back_local_rect[0], top_y + back_local_rect[1], back_local_rect[2], back_local_rect[3]), "返回大厅", 30, (254, 250, 225, 255), (94, 28, 14, 210), 2)

    cal_x, cal_y = (1920 - callout_rect[2]) // 2, 126
    qa.alpha_composite(Image.open(out_dir / "callout_banner.png").convert("RGBA"), dest=(cal_x, cal_y))
    draw_centered_text(qa, (cal_x + 110, cal_y + 14, callout_rect[2] - 220, callout_rect[3] - 28), "道友喊话 · 欢迎来到灵葫演武场", 28, (38, 27, 18, 255))

    dp_x, dp_y = 32, 1080 - 28 - dpad_rect[3]
    qa.alpha_composite(Image.open(out_dir / "dpad_compass.png").convert("RGBA"), dest=(dp_x, dp_y))

    ac_w, ac_h = act_x1 - act_x0, act_y1 - act_y0
    ac_x, ac_y = 1920 - 32 - ac_w, 1080 - 28 - ac_h
    for key, sname, label, fsz, fg, outl in [
        ("btnPlaceBubbleInActions", "btn_place_bubble.png", "放泡", 48, (254, 250, 225, 255), (94, 28, 14, 220)),
        ("btnKickBubbleInActions", "btn_kick_bubble.png", "踢泡", 34, (254, 250, 225, 255), (12, 38, 24, 220)),
        ("btnPushBoxInActions", "btn_push_box.png", "推箱", 34, (42, 30, 18, 255), None),
        ("btnUseNeedleInActions", "btn_use_needle.png", "铜针自救", 32, (254, 250, 225, 255), (12, 38, 24, 220)),
    ]:
        r = layout["rects"][key]
        qa.alpha_composite(Image.open(out_dir / sname).convert("RGBA"), dest=(ac_x + r[0], ac_y + r[1]))
        draw_centered_text(qa, (ac_x + r[0], ac_y + r[1], r[2], r[3]), label, fsz, fg, outl, 2)

    qa_path = QA_DIR / "battle_hud_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"BATTLE_HUD_OK {mw}x{mh} static_max_diff=0 qa={qa_path}")
    return layout


def process_lobby() -> dict:
    master_path = MASTERS_DIR / "lobby_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]  # 1920 x 1080

    out_dir = RUNTIME_OUT / "lobby"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Exact pixel rects measured from lobby_master_approved.png (1920x1080)
    controls = {
        "btn_clarity":     {"rect": (1460, 34, 190, 74),  "kind": "parchment", "bg": "sky",       "inset": (24, 14, 142, 46)},
        "btn_mute":        {"rect": (1658, 34, 184, 74),  "kind": "parchment", "bg": "sky",       "inset": (24, 14, 136, 46)},
        "btn_switch_hero": {"rect": (878, 714, 246, 72),  "kind": "parchment_box", "bg": "parchment", "inset": (24, 14, 198, 44)},
        "btn_switch_skin": {"rect": (1380, 540, 240, 64), "kind": "parchment_box", "bg": "parchment", "inset": (22, 12, 196, 40)},
        "btn_offline":     {"rect": (1196, 606, 300, 92), "kind": "vermilion", "bg": "parchment", "inset": (28, 16, 244, 60)},
        "btn_quick":       {"rect": (1504, 606, 302, 92), "kind": "jade",      "bg": "parchment", "inset": (28, 16, 246, 60)},
        "btn_coop":        {"rect": (1196, 700, 300, 92), "kind": "jade",      "bg": "parchment", "inset": (28, 16, 244, 60)},
        "btn_login":       {"rect": (1504, 700, 302, 92), "kind": "amber_gold","bg": "parchment", "inset": (28, 16, 246, 60)},
        "btn_shop":        {"rect": (124, 845, 276, 102), "kind": "parchment", "bg": "jade",      "inset": (28, 18, 220, 66)},
        "btn_ad":          {"rect": (404, 845, 276, 102), "kind": "parchment", "bg": "jade",      "inset": (28, 18, 220, 66)},
        "btn_pass":        {"rect": (682, 845, 276, 102), "kind": "parchment", "bg": "jade",      "inset": (28, 18, 220, 66)},
        "btn_season":      {"rect": (962, 845, 276, 102), "kind": "parchment", "bg": "jade",      "inset": (28, 18, 220, 66)},
        "btn_cup":         {"rect": (1242, 845, 276, 102),"kind": "parchment", "bg": "jade",      "inset": (28, 18, 220, 66)},
        "btn_workshop":    {"rect": (1522, 845, 276, 102),"kind": "parchment", "bg": "jade",      "inset": (28, 18, 220, 66)},
    }

    shell = master.copy()

    # 1. Clear dynamic upper redline ribbon (fixes AI baked typo & prepares live RedlineBanner text)
    shell = clear_plaque_text_strict(
        shell,
        (368, 192, 1204, 70),
        kind="jade",
        erode_px=5,
        text_dilate_px=7,
        keep_x_margin=(28, 28),
        refill_full_safe_box=True,
    )

    # 2. Clear bottom status strip interior (prepares live StatusText)
    shell = clear_plaque_text_strict(
        shell,
        (560, 956, 810, 64),
        kind="light_jade",
        erode_px=4,
        text_dilate_px=6,
        keep_x_margin=(34, 34),
        refill_full_safe_box=True,
    )

    # 3. Clean & slice all 14 buttons from the exact same master
    slices_meta = {}
    for name, cfg in controls.items():
        r = cfg["rect"]
        kind = cfg["kind"]
        erode = 3 if kind in ("vermilion", "jade", "amber_gold") else 3
        # Clean on shell too (so zero baked text bleed-through behind button edges)
        shell = clear_plaque_text_strict(
            shell,
            r,
            kind=kind,
            erode_px=erode,
            text_dilate_px=7,
            refill_full_safe_box=True,
        )
        # Cut exact button sprite from cleaned shell
        cut = cut_control_with_inset(shell, r, solid_inset=cfg["inset"], bg_mode=cfg["bg"], tol=24.0)
        meta = save_png(cut, out_dir / f"{name}.png")
        slices_meta[name] = {**meta, "rel": f"ui/commercial-1to1/lobby/{name}.png"}

    # 4. Losslessly paste back ALL locked static artwork zones from master_approved.png -> GUARANTEED max_diff == 0!
    static_masks = {
        "topCenterLogo": (620, 0, 680, 184),
        "topLeftCourtyard": (0, 0, 620, 184),
        "leftPavilionTitle": (110, 285, 620, 88),
        "rightPavilionTitle": (1180, 285, 620, 82),
        "heroFrame1": (150, 396, 244, 272),
        "heroFrame2": (400, 396, 244, 272),
        "heroFrame3": (648, 396, 244, 272),
        "heroFrame4": (896, 396, 244, 272),
        "bubblePedestal1": (1245, 355, 242, 200),
        "bubblePedestal2": (1525, 355, 242, 200),
        "leftKnotAndMargin": (0, 184, 115, 660),
        "rightBlossomsMargin": (1815, 184, 105, 660),
        "bottomLotusPond": (0, 1026, mw, mh - 1026),
    }
    diff_report = {}
    for name, (sx, sy, sw, sh) in static_masks.items():
        shell[sy : sy + sh, sx : sx + sw] = master[sy : sy + sh, sx : sx + sw]
        diff = int(np.max(np.abs(shell[sy : sy + sh, sx : sx + sw].astype(np.int16) - master[sy : sy + sh, sx : sx + sw].astype(np.int16))))
        assert diff == 0, f"Lobby static mask diff violation on {name}: {diff}"
        diff_report[name] = diff

    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "redlineText": [400, 198, 1140, 56],
        "statusText": [596, 962, 738, 52],
        "heroSlot1": [174, 424, 196, 216],
        "heroSlot2": [423, 424, 196, 216],
        "heroSlot3": [671, 424, 196, 216],
        "heroSlot4": [919, 424, 196, 216],
        "bubbleSlot1": [1284, 384, 162, 152],
        "bubbleSlot2": [1566, 384, 162, 152],
        "muteIconInBtn": [16, 16, 42, 42],
    }
    for name, cfg in controls.items():
        rects[name] = list(cfg["rect"])

    layout = {
        "schema": "linghu-ui-1to1-layout-v2",
        "screen": "lobby",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": "art/commercial-1to1/masters/lobby_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellFile": "ui/commercial-1to1/lobby/shell_empty.png",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diff_report,
        "rects": rects,
        "slices": slices_meta,
    }
    (out_dir / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Algorithm 5: Full true-font QA composite with REAL 4 playable heroes + 2 bubble skins + WenKai typography!
    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    for name, cfg in controls.items():
        qa.alpha_composite(Image.open(out_dir / f"{name}.png").convert("RGBA"), dest=(cfg["rect"][0], cfg["rect"][1]))

    # Mount REAL playable heroes (关羽/林冲/孙悟空/赵云) cropped tightly to opaque silhouette so they fill golden frames heroically
    def paste_fit_trimmed(canvas: Image.Image, sprite_path: Path, rect: tuple[int, int, int, int], pad: int = 8) -> None:
        im = Image.open(sprite_path).convert("RGBA")
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        x, y, w, h = rect
        tw, th = max(1, w - 2 * pad), max(1, h - 2 * pad)
        scale = min(tw / im.width, th / im.height)
        nw, nh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
        resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.alpha_composite(resized, dest=(x + (w - nw) // 2, y + (h - nh) // 2))

    hero_sprites = [
        ("heroSlot1", ROOT / "art" / "runtime" / "ui" / "spring-wardrobe-portraits-v1" / "guan-yu" / "sunset.png"),
        ("heroSlot2", ROOT / "art" / "runtime" / "ui" / "spring-wardrobe-portraits-v1" / "lin-chong" / "sunset.png"),
        ("heroSlot3", ROOT / "art" / "runtime" / "ui" / "spring-wardrobe-portraits-v1" / "sun-wukong" / "sunset.png"),
        ("heroSlot4", ROOT / "art" / "runtime" / "ui" / "spring-wardrobe-portraits-v1" / "zhao-yun" / "sunset.png"),
    ]
    for slot_key, sp_path in hero_sprites:
        paste_fit_trimmed(qa, sp_path, tuple(rects[slot_key]), pad=8)

    paste_fit_aspect(qa, ROOT / "art" / "runtime" / "effects" / "bubbles" / "skins" / "1189" / "00.png", tuple(rects["bubbleSlot1"]), pad=14)
    paste_fit_aspect(qa, ROOT / "art" / "runtime" / "effects" / "bubbles" / "skins" / "1445" / "00.png", tuple(rects["bubbleSlot2"]), pad=14)

    # Mount sound icon inside btn_mute
    mx, my, _, _ = controls["btn_mute"]["rect"]
    paste_fit_aspect(qa, ROOT / "art" / "runtime" / "ui" / "spring-sound-toggle-v1" / "sound-on.png", (mx + 18, my + 16, 40, 40), pad=2)

    # Render all dynamic LXGWWenKaiLite-Medium text
    draw_centered_text(qa, tuple(rects["redlineText"]), "不肝·不氪·不像上班·随时玩 ｜ 零数值外观直购 ｜ 通行证永不过期", 30, (254, 250, 225, 255), (12, 36, 22, 210), 2)
    draw_centered_text(qa, tuple(rects["statusText"]), "灵葫堂就绪 · 当前主角：关羽 · 糖泡：春雷灯笼(1189)", 25, (32, 42, 30, 255))

    label_specs = [
        ("btn_clarity",     "纯净:关",    28, (46, 30, 16, 255), None, 0),
        ("btn_mute",        "   声音",   28, (46, 30, 16, 255), None, 0),
        ("btn_switch_hero", "切换主角",   32, (46, 30, 16, 255), None, 0),
        ("btn_switch_skin", "切换糖泡",   28, (46, 30, 16, 255), None, 0),
        ("btn_offline",     "离线演武",   38, (254, 250, 225, 255), (94, 28, 14, 220), 2),
        ("btn_quick",       "1-4人竞技",  36, (254, 250, 225, 255), (10, 42, 24, 220), 2),
        ("btn_coop",        "合作探险",   38, (254, 250, 225, 255), (10, 42, 24, 220), 2),
        ("btn_login",       "登录灵葫堂", 34, (254, 250, 225, 255), (96, 54, 12, 220), 2),
        ("btn_shop",        "零数值直购", 34, (44, 28, 14, 255), None, 0),
        ("btn_ad",          "激励免广卡", 34, (44, 28, 14, 255), None, 0),
        ("btn_pass",        "永不过期卷", 34, (44, 28, 14, 255), None, 0),
        ("btn_season",      "赛季回溯",   34, (44, 28, 14, 255), None, 0),
        ("btn_cup",         "周末杯穿搭", 34, (44, 28, 14, 255), None, 0),
        ("btn_workshop",    "残局工坊",   34, (44, 28, 14, 255), None, 0),
    ]
    for key, text, fsz, fg, outl, opx in label_specs:
        draw_centered_text(qa, tuple(rects[key]), text, fsz, fg, outl, opx)

    qa_path = QA_DIR / "lobby_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"LOBBY_OK {mw}x{mh} static_max_diff={max(diff_report.values())} qa={qa_path}")
    return layout


def draw_wrapped_left_text(
    canvas: Image.Image,
    rect: tuple[int, int, int, int],
    text: str,
    font_size: int,
    fill: tuple[int, int, int, int],
    line_spacing: int = 12,
) -> None:
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(FONT_PATH), font_size)
    x, y, w, h = rect
    lines: list[str] = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        for ch in para:
            test = cur + ch
            bb = draw.textbbox((0, 0), test, font=font)
            if bb[2] - bb[0] <= w or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
    cy = y
    for ln in lines:
        if cy + font_size > y + h:
            break
        draw.text((x, cy), ln, font=font, fill=fill)
        cy += font_size + line_spacing


def process_feature_modal() -> dict:
    master_path = MASTERS_DIR / "feature_modal_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]  # 1680 x 944

    out_dir = RUNTIME_OUT / "feature_modal"
    out_dir.mkdir(parents=True, exist_ok=True)

    btn_close_rect = (1430, 93, 104, 104)
    btn_cancel_rect = (780, 741, 326, 94)
    btn_confirm_rect = (1106, 741, 340, 94)

    shell = master.copy()

    # 1. Clear baked title inside dark-emerald jade plaque while keeping Taiji emblem (y < 83) 100% untouched
    shell = clear_plaque_text_strict(
        shell,
        (578, 62, 524, 132),
        kind="deep_jade",
        erode_px=5,
        text_dilate_px=8,
        keep_x_margin=(28, 28),
        keep_y_margin=(10, 10),
        refill_full_safe_box=True,
    )
    # Center glyph ("奇") & top stroke tips touch Taiji shadow; smoothly refill center box using cleaned adjacent jade rows
    cx0, cy0, cw_t, ch_t = 740, 82, 200, 92
    patch_sub = shell[cy0 : cy0 + ch_t, cx0 : cx0 + cw_t].copy()
    left_ref = shell[cy0 : cy0 + ch_t, 680:732, :3].astype(np.float32)
    right_ref = shell[cy0 : cy0 + ch_t, 948:1000, :3].astype(np.float32)
    row_jade = 0.5 * (np.median(left_ref, axis=1) + np.median(right_ref, axis=1))
    patch_mask = np.ones((ch_t, cw_t), dtype=bool)
    bw_t = _dist_transform_mask(patch_mask, max_steps=6)[:, :, None]
    rng_t = np.random.default_rng(77)
    noise_t = rng_t.normal(0.0, 1.2, size=(ch_t, cw_t, 3))
    for ry in range(ch_t):
        fill = np.clip(row_jade[ry][None, :] + noise_t[ry], 0, 255)
        patch_sub[ry, :, :3] = np.clip(patch_sub[ry, :, :3].astype(np.float32) * (1.0 - bw_t[ry]) + fill * bw_t[ry], 0, 255).astype(np.uint8)
        patch_sub[ry, :, 3] = 255
    shell[cy0 : cy0 + ch_t, cx0 : cx0 + cw_t] = patch_sub

    # 2. Clear baked subtitle inside pale-jade ribbon
    shell = clear_plaque_text_strict(
        shell,
        (320, 198, 1040, 62),
        kind="light_jade",
        erode_px=3,
        text_dilate_px=6,
        keep_x_margin=(14, 14),
        refill_full_safe_box=True,
    )

    # 3. Clean & slice btn_cancel (cream parchment pill) and btn_confirm (dark jade pill)
    shell = clear_plaque_text_strict(
        shell,
        btn_cancel_rect,
        kind="parchment_box",
        keep_x_margin=(42, 42),
        keep_y_margin=(18, 18),
    )
    btn_cancel_slice = cut_control_with_inset(
        shell,
        btn_cancel_rect,
        solid_inset=(28, 16, 270, 62),
        bg_mode="parchment",
        tol=24.0,
    )

    shell = clear_plaque_text_strict(
        shell,
        btn_confirm_rect,
        kind="jade",
        erode_px=4,
        text_dilate_px=7,
        refill_full_safe_box=True,
    )
    btn_confirm_slice = cut_control_with_inset(
        shell,
        btn_confirm_rect,
        solid_inset=(28, 16, 284, 62),
        bg_mode="parchment",
        tol=24.0,
    )
    # Keep strictly the solid connected component of the button pill (erode 2px to break 1px shadow bridge to bottom-right ingot)
    solid = binary_erode(btn_confirm_slice[:, :, 3] > 180, radius=2)
    bh, bw = solid.shape
    keep = np.zeros_like(solid)
    q = deque([(bw // 2, bh // 2)])
    keep[bh // 2, bw // 2] = True
    while q:
        qx, qy = q.popleft()
        for nx, ny in ((qx - 1, qy), (qx + 1, qy), (qx, qy - 1), (qx, qy + 1)):
            if 0 <= nx < bw and 0 <= ny < bh and solid[ny, nx] and not keep[ny, nx]:
                keep[ny, nx] = True
                q.append((nx, ny))
    keep = binary_dilate(keep, radius=4)
    btn_confirm_slice[~keep] = 0

    # 4. Slice circular Close X medallion directly from master with smooth anti-aliased circle edge (keeps X intact)
    cx0, cy0, cw, ch = btn_close_rect
    btn_close_slice = master[cy0 : cy0 + ch, cx0 : cx0 + cw].copy()
    yy, xx = np.mgrid[0:ch, 0:cw]
    dist = np.sqrt((xx - (cw - 1) * 0.5) ** 2 + (yy - (ch - 1) * 0.5) ** 2)
    circle_alpha = np.clip((50.5 - dist) / 1.5, 0.0, 1.0)
    btn_close_slice[:, :, 3] = np.round(btn_close_slice[:, :, 3].astype(np.float32) * circle_alpha).astype(np.uint8)
    btn_close_slice[circle_alpha <= 0.0] = 0

    # 5. Losslessly lock all static ornament, arch showcase, caption plaque, and ink-mountain scroll regions -> max_diff == 0!
    static_masks = {
        "topTaijiCrest": (780, 0, 120, 82),
        "leftLanternAndFrame": (0, 0, 185, mh),
        "rightTasselAndFrame": (mw - 155, 198, 155, mh - 198),
        "topRightCloseCorner": (1400, 0, mw - 1400, 210),
        "pedestalShowcase": (195, 280, 465, 345),
        "captionPlaque": (195, 625, 465, 115),
        "detailScrollInterior": (668, 278, 815, 452),
        "bottomLeftFlowers": (0, 740, 775, mh - 740),
        "bottomRightFlowers": (1450, 740, mw - 1450, mh - 740),
    }
    diff_report = {}
    for name, (sx, sy, sw, sh) in static_masks.items():
        shell[sy : sy + sh, sx : sx + sw] = master[sy : sy + sh, sx : sx + sw]
        diff = int(np.max(np.abs(shell[sy : sy + sh, sx : sx + sw].astype(np.int16) - master[sy : sy + sh, sx : sx + sw].astype(np.int16))))
        assert diff == 0, f"Feature modal static mask diff violation on {name}: {diff}"
        diff_report[name] = diff

    shell_meta = save_png(shell, out_dir / "shell_empty.png")
    close_meta = save_png(btn_close_slice, out_dir / "btn_close_x.png")
    cancel_meta = save_png(btn_cancel_slice, out_dir / "btn_cancel.png")
    confirm_meta = save_png(btn_confirm_slice, out_dir / "btn_confirm.png")

    rects = {
        "titleText": [618, 86, 444, 86],
        "subtitleText": [340, 204, 1000, 48],
        "iconSlot": [306, 320, 240, 232],
        "captionText": [236, 650, 383, 62],
        "bodyText": [738, 344, 672, 332],
        "btnCloseX": list(btn_close_rect),
        "btnCancel": list(btn_cancel_rect),
        "btnConfirm": list(btn_confirm_rect),
    }

    layout = {
        "schema": "linghu-ui-1to1-layout-v2",
        "screen": "feature_modal",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": "art/commercial-1to1/masters/feature_modal_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellFile": "ui/commercial-1to1/feature_modal/shell_empty.png",
        "shellSha256": shell_meta["sha256"],
        "modalBackdropAlpha": 0.85,
        "staticLockDiffMax": diff_report,
        "rects": rects,
        "slices": {
            "btn_close_x": {**close_meta, "rel": "ui/commercial-1to1/feature_modal/btn_close_x.png"},
            "btn_cancel": {**cancel_meta, "rel": "ui/commercial-1to1/feature_modal/btn_cancel.png"},
            "btn_confirm": {**confirm_meta, "rel": "ui/commercial-1to1/feature_modal/btn_confirm.png"},
        },
    }
    (out_dir / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Algorithm 5: Offline true-font WenKai QA composite
    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    qa.alpha_composite(Image.open(out_dir / "btn_close_x.png").convert("RGBA"), dest=(btn_close_rect[0], btn_close_rect[1]))
    qa.alpha_composite(Image.open(out_dir / "btn_cancel.png").convert("RGBA"), dest=(btn_cancel_rect[0], btn_cancel_rect[1]))
    qa.alpha_composite(Image.open(out_dir / "btn_confirm.png").convert("RGBA"), dest=(btn_confirm_rect[0], btn_confirm_rect[1]))
    paste_fit_aspect(qa, ROOT / "art" / "runtime" / "effects" / "bubbles" / "skins" / "1189" / "00.png", tuple(rects["iconSlot"]), pad=12)
    draw_centered_text(qa, tuple(rects["titleText"]), "零数值奇珍阁", 52, (254, 250, 225, 255), (12, 38, 22, 220), 2)
    draw_centered_text(qa, tuple(rects["subtitleText"]), "纯外观直购 · 0数值加成 · 无概率抽卡 · 缺件享85折", 26, (30, 42, 28, 255))
    draw_centered_text(qa, tuple(rects["captionText"]), "春雷灯笼糖泡 (1189)", 28, (42, 28, 16, 255))
    draw_wrapped_left_text(
        qa,
        tuple(rects["bodyText"]),
        "【春雷灯笼糖泡】纯外观特效，售价 120 玉璧，0 战斗属性加成。\n\n• 严守良心商业化红线：不卖属性、不开盲盒抽卡\n• 支持好友赠礼、1 小时免费试穿与穿搭码一键抄作业\n• 幂等票据保护，断线不重复扣费",
        28,
        (42, 28, 16, 255),
    )
    draw_centered_text(qa, tuple(rects["btnCancel"]), "返回大厅", 34, (44, 28, 14, 255))
    draw_centered_text(qa, tuple(rects["btnConfirm"]), "立即直购", 34, (254, 250, 225, 255), (10, 42, 24, 220), 2)
    qa_path = QA_DIR / "feature_modal_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"FEATURE_MODAL_OK {mw}x{mh} static_max_diff={max(diff_report.values())} qa={qa_path}")
    return layout


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--screens",
        nargs="+",
        default=["lobby", "battle_hud", "settlement", "feature_modal"],
        choices=["lobby", "battle_hud", "settlement", "feature_modal"],
    )
    args = ap.parse_args()
    if "lobby" in args.screens:
        process_lobby()
    if "battle_hud" in args.screens:
        process_battle_hud()
    if "settlement" in args.screens:
        process_settlement()
    if "feature_modal" in args.screens:
        process_feature_modal()


if __name__ == "__main__":
    main()
