"""Illustrated athletic figure for the form-demo generator.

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

# Near limbs read as cool off-white; far limbs stay a darker slate so the
# two sides never merge.
NEAR = (0.875, 0.902, 0.922)       # #dfe6eb
NEAR_HI = (0.945, 0.957, 0.969)
NEAR_LO = (0.62, 0.68, 0.73)
FAR = (0.400, 0.451, 0.494)        # #66737e
FAR_HI = (0.50, 0.55, 0.59)
FAR_LO = (0.28, 0.32, 0.36)
SHOE = (0.18, 0.20, 0.24)
SHOE_FAR = (0.12, 0.14, 0.17)
SOLE = (0.42, 0.47, 0.52)

THIGH = 70.0
SHIN = 68.0
UARM = 42.0
FARM = 40.0
TORSO = 88.0
HEAD_R = 16.5
ARM_REACH = UARM + FARM - 2.5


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


def cubic_out(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    u = 1 - t
    return 1 - u * u * u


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
    max_d = len1 + len2 - 0.8
    min_d = abs(len1 - len2) + 0.8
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


def reach_point(origin: tuple[float, float], target: tuple[float, float], length: float) -> tuple[float, float]:
    dx, dy = target[0] - origin[0], target[1] - origin[1]
    d = math.hypot(dx, dy) or 1.0
    return (origin[0] + dx / d * length, origin[1] + dy / d * length)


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
    floor: float = FLOOR
    extras: dict = field(default_factory=dict)


def set_foot(
    p: Pose,
    side: str,
    ankle: tuple[float, float],
    floor: float,
    planted: bool = True,
    facing: float = 1.0,
) -> None:
    """Place a shoe. Planted feet sit on `floor`. Airborne feet keep their height."""
    setattr(p, f"ankle_{side}", ankle)
    if p.view == "side":
        sole = floor - 3 if planted else ankle[1] + 7
        toe = (ankle[0] + 22 * facing, sole)
        heel = (ankle[0] - 10 * facing, sole if planted else ankle[1] + 6)
        if not planted:
            toe = (ankle[0] + 20 * facing, ankle[1] + 8)
            heel = (ankle[0] - 9 * facing, ankle[1] + 5)
    else:
        sign = 1.0 if side == "n" else -1.0
        sole = floor - 3 if planted else ankle[1] + 6
        toe = (ankle[0] + 6 * sign, sole)
        heel = (ankle[0] - 4 * sign, sole)
    setattr(p, f"toe_{side}", toe)
    setattr(p, f"heel_{side}", heel)


def solve_leg(
    p: Pose,
    side: str,
    ankle: tuple[float, float],
    bend: float,
    floor: float = FLOOR,
    plant: bool = True,
) -> None:
    hip = getattr(p, f"hip_{side}")
    knee, ankle = two_bone(hip, ankle, THIGH, SHIN, bend)
    setattr(p, f"knee_{side}", knee)
    setattr(p, f"ankle_{side}", ankle)
    if plant:
        ankle = (ankle[0], min(ankle[1], floor - 10))
        knee, ankle = two_bone(hip, ankle, THIGH, SHIN, bend)
        setattr(p, f"knee_{side}", knee)
        setattr(p, f"ankle_{side}", ankle)
    set_foot(p, side, ankle, floor, planted=plant)


def solve_arm(p: Pose, side: str, wrist: tuple[float, float], bend: float) -> tuple[float, float]:
    sho = getattr(p, f"sho_{side}")
    elb, wrist = two_bone(sho, wrist, UARM, FARM, bend)
    setattr(p, f"elb_{side}", elb)
    setattr(p, f"wri_{side}", wrist)
    return wrist


def lock_arm(p: Pose, side: str, target: tuple[float, float], bend: float = 1.0) -> tuple[float, float]:
    """Soft-locked arm: wrist sits at full reach toward the target."""
    sho = getattr(p, f"sho_{side}")
    wrist = reach_point(sho, target, ARM_REACH)
    return solve_arm(p, side, wrist, bend)


def place_head(p: Pose, lean: float = 0.0) -> None:
    dx, dy = p.chest[0] - p.pelvis[0], p.chest[1] - p.pelvis[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    p.neck = (p.chest[0] + ux * 15, p.chest[1] + uy * 15)
    p.head = (p.neck[0] + ux * 20 + lean, p.neck[1] + uy * 20)
    p.look = math.atan2(ux, -uy)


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
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 10)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 12)
    solve_arm(p, "n", (p.sho_n[0] + 2, p.sho_n[1] + ARM_REACH), bend=-1)
    solve_arm(p, "f", (p.sho_f[0] + 1, p.sho_f[1] + ARM_REACH - 1), bend=-1)
    return p


def standing_front(x: float = 320.0, floor: float = FLOOR) -> Pose:
    ankle_y = floor - 10
    pelvis = (x, ankle_y - (THIGH + SHIN) - 2)
    p = Pose(view="front", pelvis=pelvis)
    p.chest = (x, pelvis[1] - TORSO)
    place_head(p)
    p.hip_n = (x + 12, pelvis[1] + 5)
    p.hip_f = (x - 12, pelvis[1] + 5)
    solve_leg(p, "n", (x + 13, ankle_y), bend=-1, floor=floor)
    solve_leg(p, "f", (x - 13, ankle_y), bend=1, floor=floor)
    # Quiet hip-width stance. Knees stay over the feet, never caving inward.
    p.knee_n = (x + 13, mix(p.hip_n, p.ankle_n, 0.52)[1])
    p.knee_f = (x - 13, mix(p.hip_f, p.ankle_f, 0.52)[1])
    p.sho_n = (x + 23, p.chest[1] + 9)
    p.sho_f = (x - 23, p.chest[1] + 9)
    solve_arm(p, "n", (x + 26, p.sho_n[1] + ARM_REACH), bend=-1)
    solve_arm(p, "f", (x - 26, p.sho_f[1] + ARM_REACH), bend=1)
    return p


def hinge_side(amount: float, x: float = 300.0, floor: float = FLOOR) -> Pose:
    """amount 0 = tall stand, 1 = full hip hinge with a long spine."""
    amount = clamp(amount, 0.0, 1.0)
    p = standing_side(x, floor)
    pelvis = (x - 26 * amount, lerp(p.pelvis[1], floor - 128, amount))
    chest = (pelvis[0] + 8 + 74 * amount, pelvis[1] - TORSO + 48 * amount)
    p.pelvis = pelvis
    p.chest = chest
    place_head(p, lean=4 * amount)
    p.hip_n = (pelvis[0] + 5, pelvis[1] + 5)
    p.hip_f = (pelvis[0] - 7, pelvis[1] + 6)
    solve_leg(p, "n", (x + 8, floor - 10), bend=-1, floor=floor)
    solve_leg(p, "f", (x - 10, floor - 10), bend=-1, floor=floor)
    p.sho_n = (p.chest[0] + 7, p.chest[1] + 9)
    p.sho_f = (p.chest[0] - 9, p.chest[1] + 11)
    return p


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------


def _taper(ctx: cairo.Context, a, b, ra: float, rb: float) -> None:
    ang = ang_of(a, b)
    nx, ny = -math.sin(ang), math.cos(ang)
    ctx.move_to(a[0] + nx * ra, a[1] + ny * ra)
    ctx.line_to(b[0] + nx * rb, b[1] + ny * rb)
    ctx.arc(b[0], b[1], rb, ang - math.pi / 2, ang + math.pi / 2)
    ctx.line_to(a[0] - nx * ra, a[1] - ny * ra)
    ctx.arc(a[0], a[1], ra, ang + math.pi / 2, ang + 3 * math.pi / 2)
    ctx.close_path()
    ctx.fill()


def _limb(ctx, a, b, r_prox: float, r_dist: float, fill, hi, lo, outline: bool = False) -> None:
    if outline:
        set_rgb(ctx, (0.10, 0.12, 0.15), 0.85)
        _taper(ctx, a, b, r_prox + 1.15, r_dist + 1.05)
    set_rgb(ctx, lo)
    _taper(ctx, a, b, r_prox, r_dist)
    ang = ang_of(a, b)
    ox, oy = -math.sin(ang) * r_prox * 0.18, math.cos(ang) * r_prox * 0.18
    set_rgb(ctx, fill)
    _taper(ctx, (a[0] + ox * 0.15, a[1] + oy * 0.15), (b[0] + ox * 0.1, b[1] + oy * 0.1), r_prox * 0.88, r_dist * 0.86)
    set_rgb(ctx, hi, 0.28)
    _taper(ctx, (a[0] + ox, a[1] + oy), (b[0] + ox * 0.55, b[1] + oy * 0.55), r_prox * 0.22, r_dist * 0.18)


def _blend(ctx, pt, r: float, fill) -> None:
    """Cover the seam where two capsules meet so the joint reads as one limb."""
    set_rgb(ctx, fill)
    ctx.arc(pt[0], pt[1], r, 0, math.tau)
    ctx.fill()


def _joint(ctx, pt, r, fill) -> None:
    set_rgb(ctx, fill)
    ctx.arc(pt[0], pt[1], r, 0, math.tau)
    ctx.fill()


def _hand(ctx, wrist, elbow, fill, scale: float = 1.0) -> None:
    ang = ang_of(elbow, wrist)
    hx = wrist[0] + math.cos(ang) * 7.2 * scale
    hy = wrist[1] + math.sin(ang) * 7.2 * scale
    set_rgb(ctx, fill)
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    ctx.scale(1.15 * scale, 0.78 * scale)
    ctx.arc(0, 0, 6.6, 0, math.tau)
    ctx.fill()
    ctx.restore()


def _shoe(ctx, ankle, toe, heel, fill, view: str) -> None:
    set_rgb(ctx, fill)
    if view == "side":
        facing = 1.0 if toe[0] >= heel[0] else -1.0
        lifted = heel[1] < toe[1] - 5
        # A raised heel pivots the shoe onto the ball of the foot.
        sole_heel = heel[1] + (1.2 if lifted else 2.4)
        sole_toe = toe[1] + 2.4
        ctx.move_to(heel[0] - 3 * facing, heel[1] - 6)
        ctx.line_to(ankle[0] - 2 * facing, ankle[1] - 2)
        ctx.line_to(ankle[0] + 7 * facing, ankle[1] + 1)
        ctx.line_to(toe[0] + 3 * facing, toe[1] - 3)
        ctx.curve_to(toe[0] + 8 * facing, toe[1], toe[0] + 2 * facing, sole_toe + 1.4, toe[0] - 6 * facing, sole_toe)
        ctx.line_to(heel[0] - 4 * facing, sole_heel)
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, SOLE, 0.95)
        ctx.set_line_width(2.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(heel[0] - 2 * facing, sole_heel)
        ctx.line_to(toe[0] + 1 * facing, sole_toe)
        ctx.stroke()
    else:
        cx = (toe[0] + heel[0]) / 2
        cy = max(toe[1], heel[1]) - 0.4
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1.22, 0.52)
        ctx.arc(0, 0, 12.2, 0, math.tau)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, SOLE, 0.8)
        ctx.set_line_width(1.5)
        ctx.move_to(cx - 11, cy + 3.2)
        ctx.line_to(cx + 11, cy + 3.2)
        ctx.stroke()


def _torso(ctx, p: Pose, fill, hi, lo) -> None:
    chest, pelvis = p.chest, p.pelvis
    ang = ang_of(pelvis, chest)
    px, py = math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)
    if p.view == "side":
        # Continuous profile: traps, ribcage, waist, glute.
        shoulder = (chest[0] + 2, chest[1] + 2)
        pts_front = [
            (chest[0] + px * 16 + 3, chest[1] + py * 16),
            mix(chest, pelvis, 0.42),
            (pelvis[0] + px * 13, pelvis[1] + py * 13),
        ]
        set_rgb(ctx, lo)
        ctx.move_to(chest[0] - px * 15, chest[1] - py * 15)
        ctx.curve_to(chest[0] - px * 18, mix(chest, pelvis, 0.35)[1], pelvis[0] - px * 16, pelvis[1] - 6, pelvis[0] - px * 8, pelvis[1] + 12)
        ctx.curve_to(pelvis[0] + 4, pelvis[1] + 16, pelvis[0] + px * 16, pelvis[1] + 4, pelvis[0] + px * 14, pelvis[1] - 2)
        ctx.curve_to(mix(chest, pelvis, 0.55)[0] + px * 15, mix(chest, pelvis, 0.45)[1], chest[0] + px * 18, chest[1] + 8, shoulder[0] + 8, shoulder[1])
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, fill)
        ctx.move_to(chest[0] - px * 12.5, chest[1] - py * 12)
        ctx.curve_to(chest[0] - px * 15, mix(chest, pelvis, 0.38)[1], pelvis[0] - px * 13, pelvis[1] - 4, pelvis[0] - px * 6, pelvis[1] + 9)
        ctx.curve_to(pelvis[0] + 3, pelvis[1] + 13, pelvis[0] + px * 13, pelvis[1] + 2, pelvis[0] + px * 12, pelvis[1] - 2)
        ctx.curve_to(mix(chest, pelvis, 0.5)[0] + px * 13, mix(chest, pelvis, 0.42)[1], chest[0] + px * 15, chest[1] + 6, shoulder[0] + 6, shoulder[1] + 1)
        ctx.close_path()
        ctx.fill()
        # glute round
        set_rgb(ctx, fill)
        ctx.arc(pelvis[0] - 8, pelvis[1] + 4, 11.5, 0, math.tau)
        ctx.fill()
        set_rgb(ctx, hi, 0.18)
        ctx.arc(mix(chest, pelvis, 0.28)[0] + 4, mix(chest, pelvis, 0.28)[1], 9, 0, math.tau)
        ctx.fill()
        del pts_front
    else:
        set_rgb(ctx, lo)
        ctx.move_to(chest[0] - 27, chest[1] + 4)
        ctx.curve_to(chest[0] - 24, mix(chest, pelvis, 0.45)[1], pelvis[0] - 18, pelvis[1] - 4, pelvis[0] - 16, pelvis[1] + 8)
        ctx.curve_to(pelvis[0] - 8, pelvis[1] + 16, pelvis[0] + 8, pelvis[1] + 16, pelvis[0] + 16, pelvis[1] + 8)
        ctx.curve_to(pelvis[0] + 18, pelvis[1] - 4, chest[0] + 24, mix(chest, pelvis, 0.45)[1], chest[0] + 27, chest[1] + 4)
        ctx.curve_to(chest[0] + 16, chest[1] - 8, chest[0] - 16, chest[1] - 8, chest[0] - 27, chest[1] + 4)
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, fill)
        ctx.move_to(chest[0] - 24, chest[1] + 5)
        ctx.curve_to(chest[0] - 21, mix(chest, pelvis, 0.48)[1], pelvis[0] - 15, pelvis[1] - 2, pelvis[0] - 14, pelvis[1] + 7)
        ctx.curve_to(pelvis[0] - 6, pelvis[1] + 13, pelvis[0] + 6, pelvis[1] + 13, pelvis[0] + 14, pelvis[1] + 7)
        ctx.curve_to(pelvis[0] + 15, pelvis[1] - 2, chest[0] + 21, mix(chest, pelvis, 0.48)[1], chest[0] + 24, chest[1] + 5)
        ctx.curve_to(chest[0] + 14, chest[1] - 5, chest[0] - 14, chest[1] - 5, chest[0] - 24, chest[1] + 5)
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, hi, 0.16)
        ctx.arc(chest[0], chest[1] + 10, 10, 0, math.tau)
        ctx.fill()


def _head(ctx, p: Pose, fill, hi, lo) -> None:
    hx, hy = p.head
    set_rgb(ctx, lo)
    if p.view == "side":
        ctx.save()
        ctx.translate(hx, hy)
        ctx.rotate(p.look)
        # Featureless athletic profile: cranium, brow, jaw, chin. No eye.
        ctx.move_to(-12, -2)
        ctx.curve_to(-14, -16, 2, -20, 12, -12)
        ctx.curve_to(18, -6, 17, 2, 13, 6)
        ctx.curve_to(12, 12, 6, 15, 1, 13)
        ctx.curve_to(-6, 14, -12, 8, -12, -2)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, fill)
        ctx.save()
        ctx.translate(hx - 0.3, hy - 0.4)
        ctx.rotate(p.look)
        ctx.move_to(-10.5, -2)
        ctx.curve_to(-12, -14.5, 2, -18, 10.5, -10.5)
        ctx.curve_to(16, -5, 15, 2, 11.5, 5.5)
        ctx.curve_to(10.5, 10.5, 5, 13, 1, 11.5)
        ctx.curve_to(-5, 12.5, -10.5, 7, -10.5, -2)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, hi, 0.18)
        ctx.arc(hx + 1.5, hy - 6.5, 4.6, 0, math.tau)
        ctx.fill()
    else:
        ctx.save()
        ctx.translate(hx, hy)
        ctx.scale(0.92, 1.14)
        ctx.arc(0, 0, HEAD_R + 0.8, 0, math.tau)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, fill)
        ctx.save()
        ctx.translate(hx, hy - 0.4)
        ctx.scale(0.88, 1.10)
        ctx.arc(0, 0, HEAD_R - 1.0, 0, math.tau)
        ctx.fill()
        ctx.restore()
        set_rgb(ctx, hi, 0.16)
        ctx.arc(hx - 2.2, hy - 6.0, 4.2, 0, math.tau)
        ctx.fill()


def _neck(ctx, p: Pose, fill, lo) -> None:
    if p.view == "side":
        # Traps rise from the upper back into the base of the skull, so the
        # neck is a continuous column rather than a thin stalk.
        back_top = (p.head[0] - 11, p.head[1] + 8)
        back_base = (p.chest[0] - 15, p.chest[1] + 6)
        front_base = (p.chest[0] + 7, p.chest[1] + 2)
        front_top = (p.head[0] + 6, p.head[1] + 10)
        set_rgb(ctx, lo)
        ctx.move_to(back_top[0] - 1.2, back_top[1])
        ctx.curve_to(back_base[0] - 2, back_top[1] + 10, back_base[0] - 1, back_base[1] - 4, back_base[0], back_base[1])
        ctx.line_to(front_base[0] + 1, front_base[1])
        ctx.curve_to(front_top[0] + 2, front_base[1] - 8, front_top[0] + 1, front_top[1] + 2, front_top[0], front_top[1])
        ctx.close_path()
        ctx.fill()
        set_rgb(ctx, fill)
        ctx.move_to(*back_top)
        ctx.curve_to(back_base[0], back_top[1] + 8, back_base[0] + 1, back_base[1] - 3, back_base[0] + 1.5, back_base[1] - 1)
        ctx.line_to(front_base[0], front_base[1] - 1)
        ctx.curve_to(front_top[0], front_base[1] - 6, front_top[0], front_top[1] + 1, front_top[0] - 0.5, front_top[1])
        ctx.close_path()
        ctx.fill()
        return
    set_rgb(ctx, lo)
    _taper(ctx, p.chest, p.neck, 8.2, 6.2)
    set_rgb(ctx, fill)
    _taper(ctx, (p.chest[0], p.chest[1] + 1), mix(p.neck, p.head, 0.55), 6.6, 5.4)


def _glow(ctx, center, rx, ry, ang, glow: float) -> None:
    ctx.save()
    ctx.translate(*center)
    ctx.rotate(ang)
    ctx.scale(rx, ry)
    g = cairo.RadialGradient(0, 0, 0.15, 0, 0, 1.0)
    g.add_color_stop_rgba(0, SPRUCE[0], SPRUCE[1], SPRUCE[2], 0.08 + 0.22 * glow)
    g.add_color_stop_rgba(0.45, SPRUCE[0], SPRUCE[1], SPRUCE[2], 0.05 + 0.12 * glow)
    g.add_color_stop_rgba(1, SPRUCE[0], SPRUCE[1], SPRUCE[2], 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, 1.0, 0, math.tau)
    ctx.fill()
    ctx.restore()


def _muscles(ctx: cairo.Context, p: Pose) -> None:
    if not p.muscles or p.glow <= 0.02:
        return
    g = p.glow
    spots = {
        "quads": [(p.hip_n, p.knee_n, 0.48, 18, 26), (p.hip_f, p.knee_f, 0.48, 14, 20)],
        "glutes": [(p.pelvis, (p.pelvis[0] - 8, p.pelvis[1] + 6), 0.15, 20, 16)],
        "hamstrings": [(p.hip_n, p.knee_n, 0.55, 16, 24), (p.hip_f, p.knee_f, 0.55, 13, 18)],
        "calves": [(p.knee_n, p.ankle_n, 0.38, 13, 18), (p.knee_f, p.ankle_f, 0.38, 11, 16)],
        "chest": [(p.chest, p.sho_n, 0.25, 16, 13)],
        "back": [(p.chest, p.pelvis, 0.38, 18, 20)],
        "lats": [(p.chest, p.pelvis, 0.34, 17, 19)],
        "shoulders": [(p.sho_n, p.elb_n, 0.12, 13, 12), (p.sho_f, p.elb_f, 0.12, 11, 10)],
        "triceps": [(p.sho_n, p.elb_n, 0.52, 12, 16)],
        "core": [(p.chest, p.pelvis, 0.58, 16, 18)],
        "rear-delts": [(p.sho_n, p.chest, 0.15, 12, 10), (p.sho_f, p.chest, 0.15, 10, 8)],
        "hips": [(p.hip_n, p.pelvis, 0.25, 15, 13)],
    }
    for name in p.muscles:
        for a, b, t, rx, ry in spots.get(name, []):
            pt = mix(a, b, t)
            _glow(ctx, pt, rx, ry, ang_of(a, b), g)


def draw_figure(ctx: cairo.Context, p: Pose) -> None:
    near = (NEAR, NEAR_HI, NEAR_LO)
    far = (FAR, FAR_HI, FAR_LO)

    _limb(ctx, p.hip_f, p.knee_f, 14.2, 10.2, *far, outline=True)
    _limb(ctx, p.knee_f, p.ankle_f, 10.0, 7.2, *far, outline=True)
    _blend(ctx, p.knee_f, 9.6, FAR)
    _shoe(ctx, p.ankle_f, p.toe_f, p.heel_f, SHOE_FAR, p.view)
    _limb(ctx, p.sho_f, p.elb_f, 9.0, 7.0, *far, outline=True)
    _limb(ctx, p.elb_f, p.wri_f, 6.8, 5.4, *far, outline=True)
    _blend(ctx, p.elb_f, 6.6, FAR)
    _hand(ctx, p.wri_f, p.elb_f, FAR, 0.9)

    _torso(ctx, p, NEAR, NEAR_HI, NEAR_LO)
    _neck(ctx, p, NEAR, NEAR_LO)
    behind = bool(p.extras.get("near_arm_behind"))
    if behind:
        _joint(ctx, p.sho_n, 8.6, NEAR)
        _limb(ctx, p.sho_n, p.elb_n, 9.4, 7.2, *near)
        _limb(ctx, p.elb_n, p.wri_n, 7.0, 5.5, *near)
        _blend(ctx, p.elb_n, 6.8, NEAR)
        _hand(ctx, p.wri_n, p.elb_n, NEAR, 1.0)
    _head(ctx, p, NEAR, NEAR_HI, NEAR_LO)

    _limb(ctx, p.hip_n, p.knee_n, 15.0, 10.8, *near)
    _limb(ctx, p.knee_n, p.ankle_n, 10.6, 7.6, *near)
    _blend(ctx, p.knee_n, 10.2, NEAR)
    _shoe(ctx, p.ankle_n, p.toe_n, p.heel_n, SHOE, p.view)
    if not behind:
        # Round shoulder caps blend the arms into the torso.
        _joint(ctx, p.sho_n, 9.6, NEAR)
        _limb(ctx, p.sho_n, p.elb_n, 9.4, 7.2, *near)
        _limb(ctx, p.elb_n, p.wri_n, 7.0, 5.5, *near)
        _blend(ctx, p.elb_n, 6.8, NEAR)
        _hand(ctx, p.wri_n, p.elb_n, NEAR, 1.0)

    _muscles(ctx, p)


def draw_kettlebell(ctx: cairo.Context, hand: tuple[float, float], ang: float = 0.0, scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(*hand)
    ctx.rotate(ang)
    ctx.scale(scale, scale)
    ctx.set_line_width(3.4)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    set_rgb(ctx, METAL)
    ctx.arc(0, 8, 8.6, math.pi * 1.05, math.pi * 1.95)
    ctx.stroke()
    g = cairo.RadialGradient(-3, 21, 2, 0, 23, 14.5)
    g.add_color_stop_rgb(0, 0.90, 0.70, 0.32)
    g.add_color_stop_rgb(1, KB_DARK[0], KB_DARK[1], KB_DARK[2])
    ctx.set_source(g)
    ctx.arc(0, 23, 12.6, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_kettlebell_overhead(ctx: cairo.Context, hand: tuple[float, float], scale: float = 1.0) -> None:
    """Bell stacked on a locked fist, handle under the bell."""
    ctx.save()
    ctx.translate(*hand)
    ctx.scale(scale, scale)
    ctx.set_line_width(3.4)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    set_rgb(ctx, METAL)
    ctx.arc(0, -6, 7.4, math.pi * 0.08, math.pi * 0.92)
    ctx.stroke()
    g = cairo.RadialGradient(-3, -18, 2, 0, -20, 13.5)
    g.add_color_stop_rgb(0, 0.90, 0.70, 0.32)
    g.add_color_stop_rgb(1, KB_DARK[0], KB_DARK[1], KB_DARK[2])
    ctx.set_source(g)
    ctx.arc(0, -20, 12.2, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_dumbbell(ctx: cairo.Context, hand: tuple[float, float], ang: float = 0.0, scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(*hand)
    ctx.rotate(ang)
    ctx.scale(scale, scale)
    set_rgb(ctx, METAL)
    ctx.rectangle(-11, -2.1, 22, 4.2)
    ctx.fill()
    for sx in (-14.5, 14.5):
        set_rgb(ctx, METAL_DARK)
        ctx.save()
        ctx.translate(sx, 0)
        ctx.rotate(math.pi / 6)
        ctx.move_to(6.2, 0)
        for i in range(1, 6):
            a = i * math.pi / 3
            ctx.line_to(6.2 * math.cos(a), 6.2 * math.sin(a))
        ctx.close_path()
        ctx.fill()
        ctx.restore()
    ctx.restore()


def _shadow(ctx, x, y, w, h=7) -> None:
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w, h)
    g = cairo.RadialGradient(0, 0, 0.2, 0, 0, 1)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.28)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g)
    ctx.arc(0, 0, 1, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_bench(ctx: cairo.Context, x: float, y: float, length: float = 168, thick: float = 13, floor: float = FLOOR) -> None:
    _shadow(ctx, x + length / 2, floor + 2, length * 0.42, 6)
    set_rgb(ctx, BENCH_PAD)
    _round_rect(ctx, x, y, length, thick, 4)
    ctx.fill()
    set_rgb(ctx, (0.32, 0.37, 0.44))
    ctx.rectangle(x + 2, y, length - 4, 3.0)
    ctx.fill()
    set_rgb(ctx, BENCH_FRAME)
    ctx.rectangle(x + 16, y + thick, 7, max(floor - (y + thick) - 1, 8))
    ctx.fill()
    ctx.rectangle(x + length - 24, y + thick, 7, max(floor - (y + thick) - 1, 8))
    ctx.fill()


def draw_incline_bench(ctx: cairo.Context, x: float, floor: float = FLOOR, angle: float = 32) -> tuple[float, float, float, float]:
    rad = math.radians(angle)
    length = 176
    x0, y0 = x, floor - 92
    x1 = x + length * math.cos(rad)
    y1 = y0 - length * math.sin(rad)
    _shadow(ctx, (x0 + x1) / 2, floor + 2, 70, 6)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(15)
    set_rgb(ctx, BENCH_PAD)
    ctx.move_to(x0, y0)
    ctx.line_to(x1, y1)
    ctx.stroke()
    set_rgb(ctx, BENCH_FRAME)
    ctx.set_line_width(6.0)
    ctx.move_to(x0 + 20, y0 + 8)
    ctx.line_to(x0 + 20, floor - 2)
    ctx.stroke()
    ctx.move_to(x1 - 18, y1 + 10)
    ctx.line_to(x1 - 12, floor - 2)
    ctx.stroke()
    return (x0, y0, x1, y1)


def draw_box(ctx: cairo.Context, x: float, top: float, w: float = 96, floor: float = FLOOR) -> None:
    _shadow(ctx, x + w / 2, floor + 2, w * 0.48, 6)
    set_rgb(ctx, (0.18, 0.21, 0.26))
    ctx.rectangle(x, top, w, floor - top)
    ctx.fill()
    set_rgb(ctx, (0.32, 0.37, 0.44))
    ctx.rectangle(x, top, w, 7)
    ctx.fill()
    set_rgb(ctx, LINE, 0.8)
    ctx.set_line_width(1.4)
    ctx.rectangle(x + 0.5, top + 0.5, w - 1, floor - top - 1)
    ctx.stroke()


def draw_wall(ctx: cairo.Context, x: float, floor: float = FLOOR) -> None:
    set_rgb(ctx, WALL)
    ctx.rectangle(x, 24, 36, floor - 24)
    ctx.fill()
    set_rgb(ctx, (0.26, 0.30, 0.36))
    ctx.rectangle(x, 24, 4, floor - 24)
    ctx.fill()


def draw_mat(ctx: cairo.Context, x: float, y: float, w: float, h: float = 11) -> None:
    set_rgb(ctx, (0.11, 0.15, 0.17))
    _round_rect(ctx, x, y, w, h, 3)
    ctx.fill()
    set_rgb(ctx, SPRUCE_DIM, 0.35)
    ctx.rectangle(x + 4, y, w - 8, 2.0)
    ctx.fill()


def draw_studio(ctx: cairo.Context, floor: float = FLOOR) -> None:
    g = cairo.RadialGradient(W * 0.5, H * 0.38, 40, W * 0.5, H * 0.45, 420)
    g.add_color_stop_rgb(0, 0.075, 0.082, 0.098)
    g.add_color_stop_rgb(1, BG[0], BG[1], BG[2])
    ctx.set_source(g)
    ctx.paint()
    set_rgb(ctx, (0.09, 0.10, 0.125))
    ctx.rectangle(0, floor, W, H - floor)
    ctx.fill()
    set_rgb(ctx, (0.28, 0.33, 0.38), 0.7)
    ctx.set_line_width(1.6)
    ctx.move_to(28, floor)
    ctx.line_to(W - 28, floor)
    ctx.stroke()


def draw_contact_shadows(ctx: cairo.Context, pose: Pose, floor: float = FLOOR) -> None:
    for side in ("f", "n"):
        heel = getattr(pose, f"heel_{side}")
        toe = getattr(pose, f"toe_{side}")
        sole = max(heel[1], toe[1])
        if sole >= floor - 8:
            _shadow(ctx, (heel[0] + toe[0]) / 2, floor + 1.5, 16, 4.5)


def _round_rect(ctx, x, y, w, h, r) -> None:
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_cue(ctx: cairo.Context, text: str) -> None:
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(14.5)
    ext = ctx.text_extents(text)
    pad_x = 11
    bw, bh = ext.width + pad_x * 2, 26
    x, y = 16, 14
    set_rgb(ctx, CARD, 0.82)
    _round_rect(ctx, x, y, bw, bh, 13)
    ctx.fill()
    set_rgb(ctx, SPRUCE, 0.55)
    ctx.set_line_width(1.1)
    _round_rect(ctx, x, y, bw, bh, 13)
    ctx.stroke()
    set_rgb(ctx, INK, 0.95)
    ctx.move_to(x + pad_x, y + 18)
    ctx.show_text(text)


def draw_arrow(ctx, points, alpha: float = 0.42) -> None:
    if len(points) < 2:
        return
    set_rgb(ctx, SPRUCE, alpha)
    ctx.set_line_width(1.8)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*points[0])
    if len(points) == 2:
        ctx.line_to(*points[1])
    else:
        ctx.curve_to(points[1][0], points[1][1], points[-2][0], points[-2][1], points[-1][0], points[-1][1])
    ctx.stroke()
    a, b = points[-2], points[-1]
    ang = ang_of(a, b)
    ctx.move_to(*b)
    ctx.line_to(b[0] - 8 * math.cos(ang - 0.42), b[1] - 8 * math.sin(ang - 0.42))
    ctx.move_to(*b)
    ctx.line_to(b[0] - 8 * math.cos(ang + 0.42), b[1] - 8 * math.sin(ang + 0.42))
    ctx.stroke()


PropFn = Callable[[cairo.Context], None]
Arrow = tuple | list | None


def render_frame(
    pose: Pose,
    cue: str,
    props_before: Iterable[PropFn] | None = None,
    props_after: Iterable[PropFn] | None = None,
    arrow: Arrow = None,
) -> cairo.ImageSurface:
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    floor = pose.floor
    draw_studio(ctx, floor)
    if props_before:
        for fn in props_before:
            fn(ctx)
    draw_contact_shadows(ctx, pose, floor)
    draw_figure(ctx, pose)
    if props_after:
        for fn in props_after:
            fn(ctx)
    if arrow:
        pts = list(arrow) if not (isinstance(arrow, tuple) and len(arrow) == 2 and isinstance(arrow[0], tuple)) else [arrow[0], arrow[1]]
        # arrow may be ((x,y),(x,y)) or a list of points
        if isinstance(arrow, tuple) and len(arrow) == 2 and isinstance(arrow[0], (tuple, list)):
            pts = [arrow[0], arrow[1]]
        elif isinstance(arrow, list):
            pts = arrow
        draw_arrow(ctx, pts, 0.40)
    draw_cue(ctx, cue)
    return surf


def rep_amount(t: float, ecc: float = 0.40, pause_b: float = 0.10, con: float = 0.32) -> float:
    """0 at the start/end of the loop, 1 at the working end-range."""
    t = t % 1.0
    if t < ecc:
        return sine_in_out(t / ecc)
    t -= ecc
    if t < pause_b:
        return 1.0
    t -= pause_b
    if t < con:
        return 1.0 - cubic_out(t / con)
    return 0.0
