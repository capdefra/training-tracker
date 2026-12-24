"""Illustrated 2D mannequin used by the form-demo generator.

Side view faces right. Front view faces the camera. Coordinates are pixels
on a 640×360 dark studio canvas that matches the app form sheet.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Iterable

import cairo

W, H = 640, 360
FLOOR = 326.0

BG = (0.047, 0.051, 0.063)
CARD = (0.090, 0.102, 0.129)
LINE = (0.192, 0.216, 0.267)
INK = (0.949, 0.957, 0.969)
SPRUCE = (0.243, 0.812, 0.557)
SPRUCE_DIM = (0.086, 0.478, 0.314)
METAL = (0.62, 0.66, 0.72)
METAL_DARK = (0.28, 0.31, 0.36)
KB_DARK = (0.48, 0.32, 0.12)
BENCH_PAD = (0.22, 0.26, 0.32)
BENCH_FRAME = (0.38, 0.42, 0.48)
WALL = (0.16, 0.18, 0.22)

NEAR = (0.82, 0.86, 0.91)
NEAR_HI = (0.93, 0.95, 0.98)
NEAR_LO = (0.56, 0.61, 0.68)
FAR = (0.38, 0.42, 0.49)
FAR_HI = (0.48, 0.52, 0.59)
FAR_LO = (0.28, 0.31, 0.37)
SHOE = (0.16, 0.18, 0.22)
SHOE_FAR = (0.12, 0.13, 0.16)

THIGH = 70.0
SHIN = 68.0
UARM = 42.0
FARM = 40.0
TORSO = 88.0
HEAD_R = 17.0


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def mix(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))


def dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def ang_of(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.atan2(b[1] - a[1], b[0] - a[0])


def sine_in_out(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def cubic_in_out(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    if t < 0.5:
        return 4 * t * t * t
    u = -2 * t + 2
    return 1 - (u * u * u) / 2


def cubic_out(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    u = 1 - t
    return 1 - u * u * u


def pulse(amount: float) -> float:
    return clamp(amount, 0.0, 1.0)


def two_bone(
    root: tuple[float, float],
    end: tuple[float, float],
    len1: float,
    len2: float,
    bend: float,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Return (mid joint, clamped end). `bend` +1/-1 chooses the fold side."""
    dx, dy = end[0] - root[0], end[1] - root[1]
    d = math.hypot(dx, dy)
    max_d = len1 + len2 - 0.6
    min_d = abs(len1 - len2) + 0.6
    if d < 1e-4:
        end = (root[0], root[1] + min_d)
        dx, dy = end[0] - root[0], end[1] - root[1]
        d = min_d
    elif d > max_d:
        s = max_d / d
        end = (root[0] + dx * s, root[1] + dy * s)
        dx, dy = end[0] - root[0], end[1] - root[1]
        d = max_d
    elif d < min_d:
        s = min_d / d
        end = (root[0] + dx * s, root[1] + dy * s)
        dx, dy = end[0] - root[0], end[1] - root[1]
        d = min_d
    a = (len1 * len1 - len2 * len2 + d * d) / (2 * d)
    h = math.sqrt(max(len1 * len1 - a * a, 0.0))
    mx, my = root[0] + dx * a / d, root[1] + dy * a / d
    px, py = -dy / d, dx / d
    mid = (mx + px * h * bend, my + py * h * bend)
    return mid, end


def set_rgb(ctx: cairo.Context, c: tuple[float, float, float], a: float = 1.0) -> None:
    ctx.set_source_rgba(c[0], c[1], c[2], a)


@dataclass
class Pose:
    view: str = "side"
    pelvis: tuple[float, float] = (320, 186)
    chest: tuple[float, float] = (322, 100)
    neck: tuple[float, float] = (324, 82)
    head: tuple[float, float] = (328, 60)
    hip_n: tuple[float, float] = (324, 190)
    knee_n: tuple[float, float] = (328, 256)
    ankle_n: tuple[float, float] = (326, 316)
    toe_n: tuple[float, float] = (350, 322)
    heel_n: tuple[float, float] = (312, 322)
    hip_f: tuple[float, float] = (312, 192)
    knee_f: tuple[float, float] = (310, 258)
    ankle_f: tuple[float, float] = (306, 316)
    toe_f: tuple[float, float] = (328, 322)
    heel_f: tuple[float, float] = (292, 322)
    sho_n: tuple[float, float] = (330, 104)
    elb_n: tuple[float, float] = (338, 146)
    wri_n: tuple[float, float] = (334, 186)
    sho_f: tuple[float, float] = (312, 106)
    elb_f: tuple[float, float] = (302, 148)
    wri_f: tuple[float, float] = (298, 188)
    look: float = 0.0
    muscles: tuple[str, ...] = ()
    glow: float = 0.0
    extras: dict = field(default_factory=dict)


def _feet_side(ankle: tuple[float, float], floor: float, facing: float = 1.0) -> tuple[tuple[float, float], tuple[float, float]]:
    toe = (ankle[0] + 24 * facing, min(ankle[1] + 8, floor - 3))
    heel = (ankle[0] - 11 * facing, min(ankle[1] + 8, floor - 3))
    return toe, heel


def _feet_front(ankle: tuple[float, float], floor: float, sign: float) -> tuple[tuple[float, float], tuple[float, float]]:
    toe = (ankle[0] + 7 * sign, min(ankle[1] + 8, floor - 3))
    heel = (ankle[0] - 5 * sign, min(ankle[1] + 8, floor - 3))
    return toe, heel


def solve_leg(p: Pose, side: str, ankle: tuple[float, float], bend: float, floor: float = FLOOR, plant: bool = True) -> None:
    hip = getattr(p, f"hip_{side}")
    knee, ankle = two_bone(hip, ankle, THIGH, SHIN, bend)
    setattr(p, f"knee_{side}", knee)
    setattr(p, f"ankle_{side}", ankle)
    if plant:
        ankle = (ankle[0], min(ankle[1], floor - 10))
        setattr(p, f"ankle_{side}", ankle)
        knee, ankle = two_bone(hip, ankle, THIGH, SHIN, bend)
        setattr(p, f"knee_{side}", knee)
        setattr(p, f"ankle_{side}", ankle)
    if p.view == "side":
        toe, heel = _feet_side(ankle, floor)
    else:
        toe, heel = _feet_front(ankle, floor, 1.0 if side == "n" else -1.0)
    setattr(p, f"toe_{side}", toe)
    setattr(p, f"heel_{side}", heel)


def solve_arm(p: Pose, side: str, wrist: tuple[float, float], bend: float) -> tuple[float, float]:
    sho = getattr(p, f"sho_{side}")
    elb, wrist = two_bone(sho, wrist, UARM, FARM, bend)
    setattr(p, f"elb_{side}", elb)
    setattr(p, f"wri_{side}", wrist)
    return wrist


def place_head(p: Pose, lean: float = 0.0) -> None:
    dx, dy = p.chest[0] - p.pelvis[0], p.chest[1] - p.pelvis[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    p.neck = (p.chest[0] + ux * 16, p.chest[1] + uy * 16)
    p.head = (p.neck[0] + ux * 20 + lean, p.neck[1] + uy * 20)
    p.look = math.atan2(ux, -uy) * 0.35


def standing_side(x: float = 312.0, floor: float = FLOOR) -> Pose:
    ankle_y = floor - 10
    pelvis = (x, ankle_y - (THIGH + SHIN) - 2)
    p = Pose(view="side", pelvis=pelvis)
    p.chest = (x + 3, pelvis[1] - TORSO)
    place_head(p)
    p.hip_n = (pelvis[0] + 5, pelvis[1] + 5)
    p.hip_f = (pelvis[0] - 8, pelvis[1] + 6)
    solve_leg(p, "n", (x + 7, ankle_y), bend=-1, floor=floor)
    solve_leg(p, "f", (x - 11, ankle_y), bend=-1, floor=floor)
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 11, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 3, p.sho_n[1] + UARM + FARM - 2), bend=-1)
    solve_arm(p, "f", (p.sho_f[0] + 1, p.sho_f[1] + UARM + FARM - 3), bend=-1)
    return p


def standing_front(x: float = 320.0, floor: float = FLOOR) -> Pose:
    ankle_y = floor - 10
    pelvis = (x, ankle_y - (THIGH + SHIN) - 2)
    p = Pose(view="front", pelvis=pelvis)
    p.chest = (x, pelvis[1] - TORSO)
    place_head(p)
    p.hip_n = (x + 13, pelvis[1] + 5)
    p.hip_f = (x - 13, pelvis[1] + 5)
    solve_leg(p, "n", (x + 14, ankle_y), bend=-1, floor=floor)
    solve_leg(p, "f", (x - 14, ankle_y), bend=1, floor=floor)
    # keep a quiet athletic stance instead of a wide bow
    p.knee_n = mix(p.hip_n, p.ankle_n, 0.52)
    p.knee_n = (p.knee_n[0] + 2.5, p.knee_n[1])
    p.knee_f = mix(p.hip_f, p.ankle_f, 0.52)
    p.knee_f = (p.knee_f[0] - 2.5, p.knee_f[1])
    p.sho_n = (x + 24, p.chest[1] + 8)
    p.sho_f = (x - 24, p.chest[1] + 8)
    solve_arm(p, "n", (x + 27, p.sho_n[1] + UARM + FARM - 2), bend=-1)
    solve_arm(p, "f", (x - 27, p.sho_f[1] + UARM + FARM - 2), bend=1)
    return p


def hinge_side(amount: float, x: float = 300.0, floor: float = FLOOR, knee_soft: float = 0.12) -> Pose:
    """amount 0 = tall, 1 = full hip hinge. Spine stays long."""
    amount = clamp(amount, 0.0, 1.0)
    p = standing_side(x, floor)
    ankle_n = (x + 10, floor - 10)
    ankle_f = (x - 10, floor - 10)
    # hips travel back, chest travels forward/down
    pelvis = (x - 22 * amount, lerp(p.pelvis[1], floor - 132, amount))
    chest = (pelvis[0] + 10 + 68 * amount, pelvis[1] - TORSO + 42 * amount)
    p.pelvis = pelvis
    p.chest = chest
    place_head(p, lean=6 * amount)
    p.hip_n = (pelvis[0] + 5, pelvis[1] + 5)
    p.hip_f = (pelvis[0] - 8, pelvis[1] + 6)
    # slight knee bend
    ankle_n = (ankle_n[0], ankle_n[1] - 0)
    solve_leg(p, "n", ankle_n, bend=-1, floor=floor)
    solve_leg(p, "f", ankle_f, bend=-1, floor=floor)
    if knee_soft:
        # pull ankles slightly closer to hips to keep a soft knee
        pass
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    return p


def squat_side(depth: float, x: float = 318.0, floor: float = FLOOR) -> Pose:
    depth = clamp(depth, 0.0, 1.0)
    p = standing_side(x, floor)
    pelvis = (x - 12 * depth, lerp(p.pelvis[1], floor - 124, depth))
    chest = (pelvis[0] + 6 + 8 * depth, pelvis[1] - TORSO + 6 * depth)
    p.pelvis = pelvis
    p.chest = chest
    place_head(p, lean=2 * depth)
    p.hip_n = (pelvis[0] + 5, pelvis[1] + 5)
    p.hip_f = (pelvis[0] - 8, pelvis[1] + 6)
    solve_leg(p, "n", (x + 14, floor - 10), bend=-1, floor=floor)
    solve_leg(p, "f", (x - 8, floor - 10), bend=-1, floor=floor)
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 11, p.chest[1] + 10)
    return p


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------


def _capsule(ctx: cairo.Context, a: tuple[float, float], b: tuple[float, float], r: float) -> None:
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(r * 2)
    ctx.move_to(*a)
    ctx.line_to(*b)
    ctx.stroke()


def _limb(ctx, a, b, r, fill, hi, lo) -> None:
    set_rgb(ctx, lo)
    _capsule(ctx, a, b, r)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    ox, oy = -dy / L * r * 0.26, dx / L * r * 0.26
    set_rgb(ctx, fill)
    _capsule(ctx, (a[0] + ox * 0.15, a[1] + oy * 0.15), (b[0] + ox * 0.15, b[1] + oy * 0.15), r * 0.90)
    set_rgb(ctx, hi, 0.50)
    _capsule(ctx, (a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), r * 0.34)


def _joint(ctx, p, r, fill) -> None:
    set_rgb(ctx, fill)
    ctx.arc(p[0], p[1], r, 0, math.tau)
    ctx.fill()


def _hand(ctx, wrist, elbow, fill, hi, scale: float = 1.0) -> None:
    ang = ang_of(elbow, wrist)
    hx = wrist[0] + math.cos(ang) * 8 * scale
    hy = wrist[1] + math.sin(ang) * 8 * scale
    set_rgb(ctx, fill)
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    ctx.scale(1.2 * scale, 0.82 * scale)
    ctx.arc(0, 0, 7.4, 0, math.tau)
    ctx.fill()
    ctx.restore()
    set_rgb(ctx, hi, 0.35)
    ctx.arc(hx - 1.4, hy - 1.4, 2.3 * scale, 0, math.tau)
    ctx.fill()


def _shoe(ctx, ankle, toe, heel, fill, view: str) -> None:
    set_rgb(ctx, fill)
    if view == "side":
        ctx.move_to(heel[0] - 1, heel[1] - 3)
        ctx.line_to(ankle[0] - 1, ankle[1] - 1)
        ctx.line_to(ankle[0] + 5, ankle[1] + 3)
        ctx.line_to(toe[0] + 3, toe[1] - 1)
        ctx.curve_to(toe[0] + 7, toe[1] + 2, toe[0] + 1, toe[1] + 5, toe[0] - 6, toe[1] + 4)
        ctx.line_to(heel[0] - 3, heel[1] + 4)
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, (0.32, 0.36, 0.42), 0.75)
        ctx.set_line_width(1.5)
        ctx.move_to(heel[0] - 1, heel[1] + 3.4)
        ctx.line_to(toe[0] + 1, toe[1] + 3.4)
        ctx.stroke()
    else:
        cx = (toe[0] + heel[0]) / 2
        cy = min(toe[1], heel[1]) + 2
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1.05, 0.52)
        ctx.arc(0, 0, 12, 0, math.tau)
        ctx.fill()
        ctx.restore()


def _torso(ctx, p: Pose, fill, hi, lo) -> None:
    chest, pelvis = p.chest, p.pelvis
    ang = ang_of(pelvis, chest)
    px, py = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
    if p.view == "side":
        cw, pw = 18.0, 14.5
        c1 = (chest[0] + px * cw + 2.5, chest[1] + py * cw)
        c2 = (chest[0] - px * cw + 1.0, chest[1] - py * cw)
        b1 = (pelvis[0] + px * pw, pelvis[1] + py * pw)
        b2 = (pelvis[0] - px * pw, pelvis[1] - py * pw)
    else:
        cw, pw = 26.0, 17.5
        c1 = (chest[0] + cw, chest[1] + 3)
        c2 = (chest[0] - cw, chest[1] + 3)
        b1 = (pelvis[0] + pw, pelvis[1] + 2)
        b2 = (pelvis[0] - pw, pelvis[1] + 2)
    set_rgb(ctx, lo)
    ctx.move_to(*c1)
    ctx.curve_to(c1[0] + 3, (c1[1] + b1[1]) / 2, b1[0] + 2, b1[1] - 4, b1[0], b1[1] + 7)
    ctx.line_to(b2[0], b2[1] + 7)
    ctx.curve_to(b2[0] - 2, b2[1] - 4, c2[0] - 3, (c2[1] + b2[1]) / 2, c2[0], c2[1])
    ctx.close_path()
    ctx.fill()
    set_rgb(ctx, fill)
    ctx.move_to(c1[0] - 1.6, c1[1] + 1.2)
    ctx.line_to(b1[0] - 1.2, b1[1] + 4)
    ctx.line_to(b2[0] + 1.2, b2[1] + 4)
    ctx.line_to(c2[0] + 1.6, c2[1] + 1.2)
    ctx.close_path()
    ctx.fill()
    set_rgb(ctx, hi, 0.22)
    mx, my = mix(chest, pelvis, 0.20)
    ctx.arc(mx + (3 if p.view == "side" else 0), my, 10, 0, math.tau)
    ctx.fill()


def _head(ctx, p: Pose, fill, hi, lo) -> None:
    hx, hy = p.head
    set_rgb(ctx, lo)
    if p.view == "side":
        ctx.save()
        ctx.translate(hx, hy)
        ctx.rotate(p.look)
        ctx.scale(1.02, 1.16)
        ctx.arc(0, 0, HEAD_R, 0, math.tau)
        ctx.fill()
        ctx.move_to(5, 7)
        ctx.curve_to(13, 9, 15, 3, 11, -2)
        ctx.line_to(5, 1)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, fill)
        ctx.save()
        ctx.translate(hx - 0.5, hy - 0.5)
        ctx.rotate(p.look)
        ctx.scale(0.98, 1.12)
        ctx.arc(0, 0, HEAD_R - 1.5, 0, math.tau)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, lo)
        ctx.arc(hx - 6.5, hy + 1.5, 3.5, 0, math.tau)
        ctx.fill()
        set_rgb(ctx, hi, 0.32)
        ctx.arc(hx + 3, hy - 5, 4.6, 0, math.tau)
        ctx.fill()
    else:
        ctx.save()
        ctx.translate(hx, hy)
        ctx.scale(1.0, 1.14)
        ctx.arc(0, 0, HEAD_R + 0.4, 0, math.tau)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, fill)
        ctx.save()
        ctx.translate(hx, hy - 0.4)
        ctx.scale(0.96, 1.10)
        ctx.arc(0, 0, HEAD_R - 1.3, 0, math.tau)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, hi, 0.28)
        ctx.arc(hx - 3, hy - 5, 4.4, 0, math.tau)
        ctx.fill()
        set_rgb(ctx, lo)
        ctx.arc(hx - HEAD_R + 1, hy + 1, 3.1, 0, math.tau)
        ctx.fill()
        ctx.arc(hx + HEAD_R - 1, hy + 1, 3.1, 0, math.tau)
        ctx.fill()


def _neck(ctx, p: Pose, fill, lo) -> None:
    set_rgb(ctx, lo)
    _capsule(ctx, p.chest, p.neck, 6.6)
    set_rgb(ctx, fill)
    _capsule(ctx, p.chest, p.neck, 5.5)
    _capsule(ctx, p.neck, mix(p.neck, p.head, 0.62), 5.8)


def _muscle_blob(ctx, a, b, t, rx, ry, glow: float) -> None:
    pt = mix(a, b, t)
    ang = ang_of(a, b)
    ctx.save()
    ctx.translate(*pt)
    ctx.rotate(ang)
    ctx.scale(rx, ry)
    set_rgb(ctx, SPRUCE, 0.16 + 0.40 * glow)
    ctx.arc(0, 0, 1.0, 0, math.tau)
    ctx.fill()
    ctx.restore()


def _muscles(ctx: cairo.Context, p: Pose) -> None:
    if not p.muscles or p.glow <= 0.02:
        return
    g = p.glow
    table = {
        "quads": [("hip_n", "knee_n", 0.48, 16, 8), ("hip_f", "knee_f", 0.48, 14, 7)],
        "glutes": [("pelvis", "hip_n", 0.15, 13, 10), ("pelvis", "hip_f", 0.15, 11, 9)],
        "hamstrings": [("hip_n", "knee_n", 0.55, 15, 7), ("hip_f", "knee_f", 0.55, 13, 6)],
        "calves": [("knee_n", "ankle_n", 0.38, 12, 6), ("knee_f", "ankle_f", 0.38, 11, 5.5)],
        "chest": [("chest", "sho_n", 0.15, 12, 9)],
        "back": [("chest", "pelvis", 0.38, 14, 16)],
        "lats": [("chest", "pelvis", 0.30, 13, 14)],
        "shoulders": [("sho_n", "elb_n", 0.12, 10, 8), ("sho_f", "elb_f", 0.12, 9, 7)],
        "triceps": [("sho_n", "elb_n", 0.55, 11, 6), ("sho_f", "elb_f", 0.55, 10, 5.5)],
        "biceps": [("sho_n", "elb_n", 0.55, 11, 6), ("sho_f", "elb_f", 0.55, 10, 5.5)],
        "core": [("chest", "pelvis", 0.58, 12, 14)],
        "rear-delts": [("sho_n", "chest", 0.25, 9, 7), ("sho_f", "chest", 0.25, 8, 6)],
        "hips": [("pelvis", "hip_n", 0.4, 12, 9)],
    }
    for name in p.muscles:
        for spec in table.get(name, []):
            k1, k2, t, rx, ry = spec
            if p.view == "front" or k1.endswith("_n") or k1 in ("chest", "pelvis") or True:
                # skip far-side extras in front? draw both
                if p.view == "side" and k1.endswith("_f") and name not in ("quads", "glutes", "hamstrings", "calves"):
                    continue
                _muscle_blob(ctx, getattr(p, k1), getattr(p, k2), t, rx, ry, g if not k1.endswith("_f") else g * 0.55)


def draw_figure(ctx: cairo.Context, p: Pose) -> None:
    near = (NEAR, NEAR_HI, NEAR_LO)
    far = (FAR, FAR_HI, FAR_LO)

    _limb(ctx, p.hip_f, p.knee_f, 10.0, *far)
    _limb(ctx, p.knee_f, p.ankle_f, 8.0, *far)
    _joint(ctx, p.knee_f, 7.6, FAR)
    _shoe(ctx, p.ankle_f, p.toe_f, p.heel_f, SHOE_FAR, p.view)
    _limb(ctx, p.sho_f, p.elb_f, 7.0, *far)
    _limb(ctx, p.elb_f, p.wri_f, 5.9, *far)
    _joint(ctx, p.elb_f, 5.8, FAR)
    _hand(ctx, p.wri_f, p.elb_f, FAR, FAR_HI, 0.92)

    _torso(ctx, p, NEAR, NEAR_HI, NEAR_LO)
    _neck(ctx, p, NEAR, NEAR_LO)
    _head(ctx, p, NEAR, NEAR_HI, NEAR_LO)

    _limb(ctx, p.hip_n, p.knee_n, 10.8, *near)
    _limb(ctx, p.knee_n, p.ankle_n, 8.6, *near)
    _joint(ctx, p.knee_n, 8.2, NEAR)
    _shoe(ctx, p.ankle_n, p.toe_n, p.heel_n, SHOE, p.view)
    _limb(ctx, p.sho_n, p.elb_n, 7.6, *near)
    _limb(ctx, p.elb_n, p.wri_n, 6.3, *near)
    _joint(ctx, p.sho_n, 7.8, NEAR)
    _joint(ctx, p.elb_n, 6.3, NEAR)
    _hand(ctx, p.wri_n, p.elb_n, NEAR, NEAR_HI, 1.0)

    _muscles(ctx, p)


def draw_kettlebell(ctx: cairo.Context, hand: tuple[float, float], ang: float = 0.0, scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(*hand)
    ctx.rotate(ang)
    ctx.scale(scale, scale)
    ctx.set_line_width(3.6)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    set_rgb(ctx, METAL)
    ctx.arc(0, 9, 9.0, math.pi * 1.05, math.pi * 1.95)
    ctx.stroke()
    g = cairo.RadialGradient(-3, 22, 2, 0, 24, 15)
    g.add_color_stop_rgb(0, 0.90, 0.70, 0.32)
    g.add_color_stop_rgb(1, KB_DARK[0], KB_DARK[1], KB_DARK[2])
    ctx.set_source(g)
    ctx.arc(0, 24, 13.2, 0, math.tau)
    ctx.fill()
    set_rgb(ctx, (0.95, 0.82, 0.45), 0.35)
    ctx.arc(-3.6, 19.5, 3.5, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_kettlebell_overhead(ctx: cairo.Context, hand: tuple[float, float], scale: float = 1.0) -> None:
    """Bell stacked above a locked-out fist."""
    ctx.save()
    ctx.translate(*hand)
    ctx.scale(scale, scale)
    ctx.set_line_width(3.6)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    set_rgb(ctx, METAL)
    ctx.arc(0, -8, 8.5, math.pi * 0.08, math.pi * 0.92)
    ctx.stroke()
    g = cairo.RadialGradient(-3, -24, 2, 0, -26, 15)
    g.add_color_stop_rgb(0, 0.90, 0.70, 0.32)
    g.add_color_stop_rgb(1, KB_DARK[0], KB_DARK[1], KB_DARK[2])
    ctx.set_source(g)
    ctx.arc(0, -26, 13.2, 0, math.tau)
    ctx.fill()
    set_rgb(ctx, (0.95, 0.82, 0.45), 0.35)
    ctx.arc(-3.6, -30, 3.5, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_dumbbell(ctx: cairo.Context, hand: tuple[float, float], ang: float = 0.0, scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(*hand)
    ctx.rotate(ang)
    ctx.scale(scale, scale)
    set_rgb(ctx, METAL)
    ctx.rectangle(-12, -2.2, 24, 4.4)
    ctx.fill()
    for sx in (-15.5, 15.5):
        set_rgb(ctx, METAL_DARK)
        ctx.save()
        ctx.translate(sx, 0)
        ctx.rotate(math.pi / 6)
        ctx.move_to(6.6, 0)
        for i in range(1, 6):
            a = i * math.pi / 3
            ctx.line_to(6.6 * math.cos(a), 6.6 * math.sin(a))
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, METAL, 0.55)
        ctx.arc(0, 0, 2.3, 0, math.tau)
        ctx.fill()
        ctx.restore()
    ctx.restore()


def draw_bench(ctx: cairo.Context, x: float, y: float, length: float = 168, thick: float = 13, floor: float = FLOOR) -> None:
    set_rgb(ctx, BENCH_PAD)
    ctx.rectangle(x, y, length, thick)
    ctx.fill()
    set_rgb(ctx, (0.32, 0.37, 0.44))
    ctx.rectangle(x, y, length, 3.2)
    ctx.fill()
    set_rgb(ctx, BENCH_FRAME)
    ctx.rectangle(x + 16, y + thick, 8, max(floor - (y + thick) - 1, 8))
    ctx.fill()
    ctx.rectangle(x + length - 26, y + thick, 8, max(floor - (y + thick) - 1, 8))
    ctx.fill()


def draw_incline_bench(ctx: cairo.Context, x: float, floor: float = FLOOR, angle: float = 32) -> tuple[float, float, float, float]:
    rad = math.radians(angle)
    length = 176
    x0, y0 = x, floor - 92
    x1 = x + length * math.cos(rad)
    y1 = y0 - length * math.sin(rad)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(15)
    set_rgb(ctx, BENCH_PAD)
    ctx.move_to(x0, y0)
    ctx.line_to(x1, y1)
    ctx.stroke()
    set_rgb(ctx, BENCH_FRAME)
    ctx.set_line_width(6.5)
    ctx.move_to(x0 + 20, y0 + 8)
    ctx.line_to(x0 + 20, floor - 2)
    ctx.stroke()
    ctx.move_to(x1 - 18, y1 + 10)
    ctx.line_to(x1 - 12, floor - 2)
    ctx.stroke()
    return (x0, y0, x1, y1)


def draw_box(ctx: cairo.Context, x: float, top: float, w: float = 96, floor: float = FLOOR) -> None:
    set_rgb(ctx, (0.18, 0.21, 0.26))
    ctx.rectangle(x, top, w, floor - top)
    ctx.fill()
    set_rgb(ctx, (0.30, 0.35, 0.42))
    ctx.rectangle(x, top, w, 8)
    ctx.fill()
    set_rgb(ctx, LINE)
    ctx.set_line_width(1.5)
    ctx.rectangle(x + 0.5, top + 0.5, w - 1, floor - top - 1)
    ctx.stroke()


def draw_wall(ctx: cairo.Context, x: float, floor: float = FLOOR) -> None:
    set_rgb(ctx, WALL)
    ctx.rectangle(x, 28, 34, floor - 28)
    ctx.fill()
    set_rgb(ctx, (0.24, 0.27, 0.33))
    ctx.rectangle(x, 28, 5, floor - 28)
    ctx.fill()


def draw_mat(ctx: cairo.Context, x: float, y: float, w: float, h: float = 11) -> None:
    set_rgb(ctx, (0.11, 0.15, 0.17))
    ctx.rectangle(x, y, w, h)
    ctx.fill()
    set_rgb(ctx, SPRUCE_DIM, 0.40)
    ctx.rectangle(x, y, w, 2.2)
    ctx.fill()


def draw_studio(ctx: cairo.Context, floor: float = FLOOR) -> None:
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.055, 0.060, 0.075)
    g.add_color_stop_rgb(1, BG[0], BG[1], BG[2])
    ctx.set_source(g)
    ctx.paint()
    set_rgb(ctx, LINE, 0.22)
    ctx.set_line_width(1)
    for i in range(7):
        y = floor + 7 + i * 4.5
        ctx.move_to(36, y)
        ctx.line_to(W - 36, y)
        ctx.stroke()
    set_rgb(ctx, LINE, 0.14)
    for x in range(48, W, 52):
        ctx.move_to(x, floor + 4)
        ctx.line_to(W / 2 + (x - W / 2) * 1.22, H - 3)
        ctx.stroke()
    set_rgb(ctx, (0.10, 0.11, 0.14))
    ctx.rectangle(0, floor, W, H - floor)
    ctx.fill()
    set_rgb(ctx, SPRUCE_DIM, 0.55)
    ctx.set_line_width(2)
    ctx.move_to(24, floor)
    ctx.line_to(W - 24, floor)
    ctx.stroke()
    vg = cairo.RadialGradient(W / 2, H / 2, 90, W / 2, H / 2, 390)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, 0, 0, 0, 0.30)
    ctx.set_source(vg)
    ctx.paint()


def _round_rect(ctx, x, y, w, h, r) -> None:
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_cue(ctx: cairo.Context, text: str) -> None:
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(13.5)
    ext = ctx.text_extents(text)
    pad_x = 10
    bw, bh = ext.width + pad_x * 2, 25
    x, y = 16, 14
    set_rgb(ctx, CARD, 0.94)
    _round_rect(ctx, x, y, bw, bh, 6)
    ctx.fill()
    set_rgb(ctx, SPRUCE, 0.9)
    ctx.set_line_width(1.2)
    _round_rect(ctx, x, y, bw, bh, 6)
    ctx.stroke()
    set_rgb(ctx, INK)
    ctx.move_to(x + pad_x, y + 17)
    ctx.show_text(text)


def draw_arrow(ctx, a, b, alpha: float = 0.5) -> None:
    set_rgb(ctx, SPRUCE, alpha)
    ctx.set_line_width(2.0)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*a)
    ctx.line_to(*b)
    ctx.stroke()
    ang = ang_of(a, b)
    ctx.move_to(*b)
    ctx.line_to(b[0] - 8 * math.cos(ang - 0.45), b[1] - 8 * math.sin(ang - 0.45))
    ctx.move_to(*b)
    ctx.line_to(b[0] - 8 * math.cos(ang + 0.45), b[1] - 8 * math.sin(ang + 0.45))
    ctx.stroke()


PropFn = Callable[[cairo.Context], None]


def render_frame(
    pose: Pose,
    cue: str,
    props_before: Iterable[PropFn] | None = None,
    props_after: Iterable[PropFn] | None = None,
    arrow: tuple[tuple[float, float], tuple[float, float]] | None = None,
) -> cairo.ImageSurface:
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    draw_studio(ctx)
    if props_before:
        for fn in props_before:
            fn(ctx)
    if arrow:
        draw_arrow(ctx, arrow[0], arrow[1], 0.38)
    draw_figure(ctx, pose)
    if props_after:
        for fn in props_after:
            fn(ctx)
    draw_cue(ctx, cue)
    return surf


def rep_amount(t: float, ecc: float = 0.40, pause_b: float = 0.10, con: float = 0.32) -> float:
    """0 at the start/end of the loop, 1 at the working end-range."""
    t = t % 1.0
    pause_t = max(0.0, 1.0 - ecc - pause_b - con)
    if t < ecc:
        return sine_in_out(t / ecc)
    t -= ecc
    if t < pause_b:
        return 1.0
    t -= pause_b
    if t < con:
        return 1.0 - cubic_out(t / con)
    return 0.0
