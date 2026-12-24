#!/usr/bin/env python3
"""Render illustrated looping form clips for the home plan.

Each file is a silent WebM under public/form-demos/. The five filmed wger
clips (goblet squat, bench press, incline press, curl, hip thrust) are not
generated here.

    python3 scripts/form-demos.py
    python3 scripts/form-demos.py --only kettlebell-swing
    python3 scripts/form-demos.py --sheets /tmp/form-sheets
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))

from form_figure import (  # noqa: E402
    FARM,
    FLOOR,
    H,
    SHIN,
    THIGH,
    TORSO,
    UARM,
    W,
    Pose,
    clamp,
    cubic_out,
    draw_bench,
    draw_box,
    draw_dumbbell,
    draw_incline_bench,
    draw_kettlebell,
    draw_kettlebell_overhead,
    draw_mat,
    draw_wall,
    hinge_side,
    lerp,
    mix,
    place_head,
    render_frame,
    rep_amount,
    sine_in_out,
    solve_arm,
    solve_leg,
    squat_side,
    standing_front,
    standing_side,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "form-demos"
FPS = 24
FRAMES = 80  # 3.33 s loop

WGER_KEEP = {
    "goblet-squat.webm",
    "flat-dumbbell-bench-press.webm",
    "incline-press.webm",
    "dumbbell-curl.webm",
    "hip-thrust.webm",
}


def kb(hand, ang=0.0, scale=1.0):
    return lambda ctx, h=hand, a=ang, s=scale: draw_kettlebell(ctx, h, a, s)


def kb_oh(hand, scale=1.0):
    return lambda ctx, h=hand, s=scale: draw_kettlebell_overhead(ctx, h, s)


def db(hand, ang=0.0, scale=1.0):
    return lambda ctx, h=hand, a=ang, s=scale: draw_dumbbell(ctx, h, a, s)


def hold_breath(t: float) -> float:
    return 0.5 + 0.5 * math.sin(t * math.tau)


def walk_phase(t: float) -> float:
    return math.sin(t * math.tau)


# ---------------------------------------------------------------------------
# Clip builders. Each returns pose, cue, props_before, props_after, arrow.
# ---------------------------------------------------------------------------


def clip_bulgarian(t: float):
    d = rep_amount(t)
    bench_x, bench_y = 148, FLOOR - 70
    p = standing_side(330)
    p.pelvis = (338 - 4 * d, lerp(FLOOR - 168, FLOOR - 132, d))
    p.chest = (p.pelvis[0] + 5, p.pelvis[1] - 86)
    place_head(p)
    p.hip_n = (p.pelvis[0] + 5, p.pelvis[1] + 5)
    p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 6)
    solve_leg(p, "n", (372, FLOOR - 10), bend=-1)
    # rear foot sits on the bench pad
    p.ankle_f = (196, bench_y - 8)
    p.knee_f = (248, lerp(bench_y + 18, bench_y + 36, d))
    p.toe_f = (178, bench_y - 2)
    p.heel_f = (210, bench_y - 2)
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 4, p.sho_n[1] + 70), -1)
    solve_arm(p, "f", (p.sho_f[0] + 2, p.sho_f[1] + 70), -1)
    p.muscles = ("quads", "glutes")
    p.glow = 0.35 + 0.65 * d
    props_b = [lambda ctx: draw_bench(ctx, bench_x, bench_y, 100)]
    props_a = [db(p.wri_n, 1.5), db(p.wri_f, 1.5)]
    return p, "Front knee tracks", props_b, props_a, None


def clip_step_up(t: float):
    d = rep_amount(t, ecc=0.36, pause_b=0.10, con=0.34)
    box_x, top = 372.0, FLOOR - 32
    ground = standing_side(246)
    on_box = standing_side(408, floor=top)
    if d < 0.42:
        u = sine_in_out(d / 0.42)
        p = standing_side(lerp(246, 300, u))
        p.pelvis = (p.pelvis[0], p.pelvis[1] - 6 * u)
        p.chest = (p.pelvis[0] + 4, p.pelvis[1] - TORSO)
        place_head(p)
        p.hip_n = (p.pelvis[0] + 5, p.pelvis[1] + 5)
        p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 6)
        solve_leg(p, "n", (lerp(254, 404, u), lerp(FLOOR - 10, top - 10, u)), -1, floor=top, plant=False)
        solve_leg(p, "f", (lerp(232, 276, u), FLOOR - 10), -1)
    else:
        u = sine_in_out((d - 0.42) / 0.58)
        p = standing_side(lerp(300, 408, u), floor=top)
        p.pelvis = (lerp(300, 408, u), lerp(ground.pelvis[1] - 6, on_box.pelvis[1], u))
        p.chest = (p.pelvis[0] + 3, p.pelvis[1] - TORSO)
        place_head(p)
        p.hip_n = (p.pelvis[0] + 5, p.pelvis[1] + 5)
        p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 6)
        solve_leg(p, "n", (lerp(404, 416, u), top - 10), -1, floor=top)
        solve_leg(p, "f", (lerp(276, 396, u), lerp(FLOOR - 10, top - 10, u)), -1, floor=top, plant=u > 0.92)
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 4, p.sho_n[1] + 68), -1)
    solve_arm(p, "f", (p.sho_f[0] + 2, p.sho_f[1] + 68), -1)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Drive through heel", [lambda ctx: draw_box(ctx, box_x, top, 112)], [db(p.wri_n, 1.5), db(p.wri_f, 1.5)], ((318, 230), (372, 168))


def clip_rdl(t: float):
    d = rep_amount(t, ecc=0.44, pause_b=0.10, con=0.30)
    p = hinge_side(d, x=308)
    solve_arm(p, "n", (p.sho_n[0] + 6 + 4 * d, lerp(p.sho_n[1] + 78, p.knee_n[1] + 18, d)), -1)
    solve_arm(p, "f", (p.sho_f[0] + 8 + 4 * d, lerp(p.sho_f[1] + 78, p.knee_f[1] + 20, d)), -1)
    p.muscles = ("hamstrings", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Hinge · Soft knees", [], [db(p.wri_n, 1.45), db(p.wri_f, 1.45)], None


def clip_side_plank(t: float):
    breath = hold_breath(t)
    lift = 5 * breath
    mat_y = FLOOR - 8
    p = Pose(view="side")
    p.pelvis = (338, 248 - lift)
    p.chest = (248, 242 - lift * 0.3)
    p.neck = (226, 236)
    p.head = (204, 230)
    p.look = -0.15
    p.hip_n = (340, 252 - lift)
    p.hip_f = (334, 258 - lift)
    p.knee_n = (412, 262 - lift * 0.4)
    p.ankle_n = (478, 272)
    p.toe_n = (500, mat_y - 2)
    p.heel_n = (466, mat_y - 2)
    p.knee_f = (410, 270)
    p.ankle_f = (476, 280)
    p.toe_f = (498, mat_y)
    p.heel_f = (464, mat_y)
    p.sho_n = (250, 250)
    p.elb_n = (248, mat_y - 6)
    p.wri_n = (286, mat_y - 4)
    p.sho_f = (240, 256)
    p.elb_f = (228, 196)
    p.wri_f = (220, 156)
    p.muscles = ("core", "hips")
    p.glow = 0.45 + 0.4 * breath
    return p, "Hips high · Brace", [lambda ctx: draw_mat(ctx, 160, mat_y, 380)], [], None


def clip_chest_row(t: float):
    d = rep_amount(t, ecc=0.34, pause_b=0.12, con=0.36)
    # pad runs from low-left to high-right; chest rests on the high end
    p = Pose(view="side")
    p.chest = (338, 186)
    p.neck = (318, 172)
    p.head = (296, 164)
    p.look = 0.35
    p.pelvis = (430, 228)
    p.hip_n = (432, 220)
    p.hip_f = (424, 224)
    solve_leg(p, "n", (468, FLOOR - 10), -1)
    solve_leg(p, "f", (448, FLOOR - 10), -1)
    p.sho_n = (346, 194)
    p.sho_f = (334, 200)
    hang_n = (360, 270)
    hang_f = (338, 276)
    row_n = (412, 238)
    row_f = (388, 246)
    solve_arm(p, "n", mix(hang_n, row_n, d), 1)
    solve_arm(p, "f", mix(hang_f, row_f, d), 1)
    p.muscles = ("back", "lats", "rear-delts")
    p.glow = 0.25 + 0.75 * d
    props_b = [lambda ctx: draw_incline_bench(ctx, 250, angle=26)]
    return p, "Pull to hips", props_b, [db(p.wri_n, 0.2, 0.92), db(p.wri_f, 0.2, 0.92)], None


def clip_calf_raise(t: float):
    d = rep_amount(t, ecc=0.36, pause_b=0.12, con=0.32)
    p = standing_side(318)
    rise = 16 * d
    p.pelvis = (p.pelvis[0], p.pelvis[1] - rise)
    p.chest = (p.chest[0], p.chest[1] - rise)
    p.neck = (p.neck[0], p.neck[1] - rise)
    p.head = (p.head[0], p.head[1] - rise)
    p.hip_n = (p.hip_n[0], p.hip_n[1] - rise)
    p.hip_f = (p.hip_f[0], p.hip_f[1] - rise)
    # heels lift, toes stay
    for side, sign in (("n", 1), ("f", -1)):
        ankle = getattr(p, f"ankle_{side}")
        ankle = (ankle[0], ankle[1] - rise)
        setattr(p, f"ankle_{side}", ankle)
        knee = getattr(p, f"knee_{side}")
        setattr(p, f"knee_{side}", (knee[0], knee[1] - rise))
        toe = getattr(p, f"toe_{side}")
        setattr(p, f"toe_{side}", (toe[0], FLOOR - 3))
        setattr(p, f"heel_{side}", (ankle[0] - 11, ankle[1] + 2))
    p.sho_n = (p.sho_n[0], p.sho_n[1] - rise)
    p.sho_f = (p.sho_f[0], p.sho_f[1] - rise)
    solve_arm(p, "n", (p.sho_n[0] + 3, p.sho_n[1] + 78), -1)
    solve_arm(p, "f", (p.sho_f[0] + 1, p.sho_f[1] + 78), -1)
    p.muscles = ("calves",)
    p.glow = 0.3 + 0.7 * d
    return p, "Rise · Pause high", [], [], ((360, 250), (360, 210))


def clip_db_row(t: float):
    d = rep_amount(t)
    p = hinge_side(0.78, x=248)
    bench_x, bench_y = 318, FLOOR - 88
    p.sho_f = (p.chest[0] + 18, p.chest[1] + 12)
    p.elb_f = (p.sho_f[0] + 28, bench_y - 28)
    p.wri_f = (368, bench_y - 2)
    hang = (p.sho_n[0] + 2, p.knee_n[1] + 8)
    row = (p.hip_n[0] + 10, p.hip_n[1] + 4)
    solve_arm(p, "n", mix(hang, row, d), 1)
    p.muscles = ("back", "lats")
    p.glow = 0.25 + 0.75 * d
    return p, "Pull to hip", [lambda ctx: draw_bench(ctx, bench_x, bench_y, 120)], [db(p.wri_n, 0.2)], None


def clip_half_kneeling_press(t: float):
    d = rep_amount(t, ecc=0.34, pause_b=0.08, con=0.38)
    p = standing_side(300)
    # half kneeling: near knee down? front foot forward, rear knee down
    p.pelvis = (300, FLOOR - 118)
    p.chest = (304, p.pelvis[1] - 86)
    place_head(p)
    p.hip_n = (306, p.pelvis[1] + 4)
    p.hip_f = (292, p.pelvis[1] + 6)
    solve_leg(p, "n", (348, FLOOR - 10), -1)  # front foot
    # rear knee on floor
    p.knee_f = (248, FLOOR - 12)
    p.ankle_f = (214, FLOOR - 10)
    p.toe_f = (200, FLOOR - 4)
    p.heel_f = (226, FLOOR - 4)
    p.hip_f = (p.pelvis[0] - 6, p.pelvis[1] + 6)
    # re-solve rear thigh from hip to knee visually
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    rack = (p.sho_n[0] + 10, p.sho_n[1] + 8)
    lock = (p.sho_n[0] + 6, p.sho_n[1] - 78)
    solve_arm(p, "n", mix(rack, lock, d), 1)
    solve_arm(p, "f", (p.sho_f[0] - 4, p.sho_f[1] + 70), -1)
    p.muscles = ("shoulders", "triceps")
    p.glow = 0.3 + 0.7 * d
    return p, "Ribs down · Press", [], [db(p.wri_n, 0.1)], ((p.sho_n[0] + 28, p.sho_n[1]), (p.sho_n[0] + 28, p.sho_n[1] - 70))


def clip_rear_delt(t: float):
    d = rep_amount(t)
    # Soft hinge, not a squat: keep the pelvis high and the knees only lightly bent.
    p = standing_front(320)
    p.pelvis = (320, p.pelvis[1] + 4)
    p.chest = (320, p.pelvis[1] - TORSO + 16)
    place_head(p)
    p.hip_n = (334, p.pelvis[1] + 5)
    p.hip_f = (306, p.pelvis[1] + 5)
    solve_leg(p, "n", (340, FLOOR - 10), -1)
    solve_leg(p, "f", (300, FLOOR - 10), 1)
    p.sho_n = (346, p.chest[1] + 8)
    p.sho_f = (294, p.chest[1] + 8)
    hang_n = (352, p.sho_n[1] + 70)
    hang_f = (288, p.sho_f[1] + 70)
    fly_n = (404, p.sho_n[1] + 8)
    fly_f = (236, p.sho_f[1] + 8)
    solve_arm(p, "n", mix(hang_n, fly_n, d), -1)
    solve_arm(p, "f", mix(hang_f, fly_f, d), 1)
    p.muscles = ("rear-delts", "shoulders")
    p.glow = 0.25 + 0.75 * d
    return p, "Soft elbows · Raise", [], [db(p.wri_n, 1.2), db(p.wri_f, 1.2)], None


def clip_triceps(t: float):
    d = rep_amount(t, ecc=0.42, pause_b=0.08, con=0.32)
    p = standing_side(318)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 6)
    p.sho_f = (p.chest[0] - 8, p.chest[1] + 8)
    # both hands on one DB overhead; show near arm clearly, far arm tucked
    elb = (p.sho_n[0] + 4, p.sho_n[1] - 36)
    lock = (p.sho_n[0] + 6, p.sho_n[1] - 78)
    bent = (p.sho_n[0] - 18, p.sho_n[1] - 4)
    p.elb_n = elb
    p.wri_n = mix(lock, bent, d)
    p.elb_f = (p.sho_f[0] + 2, p.sho_f[1] - 34)
    p.wri_f = mix((p.sho_f[0] + 4, p.sho_f[1] - 76), (p.sho_f[0] - 20, p.sho_f[1] - 2), d)
    p.muscles = ("triceps",)
    p.glow = 0.3 + 0.7 * (1 - d)  # brighten on lockout/concentric end... wait d=1 is bent
    p.glow = 0.3 + 0.7 * d
    return p, "Elbows in · Extend", [], [db(p.wri_n, 0.0, 1.05)], None


def clip_dead_bug(t: float):
    d = rep_amount(t, ecc=0.40, pause_b=0.08, con=0.36)
    mat_y = FLOOR - 8
    p = Pose(view="side")
    p.pelvis = (338, mat_y - 22)
    p.chest = (276, mat_y - 28)
    p.neck = (254, mat_y - 32)
    p.head = (232, mat_y - 34)
    p.hip_n = (340, mat_y - 18)
    p.hip_f = (334, mat_y - 14)
    p.knee_n = mix((368, mat_y - 78), (438, mat_y - 36), d)
    p.ankle_n = mix((400, mat_y - 78), (508, mat_y - 28), d)
    p.toe_n = (p.ankle_n[0] + 18, p.ankle_n[1] + 4)
    p.heel_n = (p.ankle_n[0] - 8, p.ankle_n[1] + 6)
    p.knee_f = (366, mat_y - 70)
    p.ankle_f = (398, mat_y - 70)
    p.toe_f = (416, mat_y - 64)
    p.heel_f = (388, mat_y - 62)
    p.sho_n = (278, mat_y - 24)
    p.elb_n = (256, mat_y - 62)
    p.wri_n = (244, mat_y - 92)
    p.sho_f = (270, mat_y - 18)
    p.elb_f = mix((248, mat_y - 54), (204, mat_y - 28), d)
    p.wri_f = mix((236, mat_y - 84), (158, mat_y - 26), d)
    p.muscles = ("core",)
    p.glow = 0.35 + 0.65 * d
    return p, "Low back down", [lambda ctx: draw_mat(ctx, 140, mat_y, 410)], [], None


def clip_swing(t: float):
    # t=0 hike/hinge, t=0.5 tall with KB at chest
    hinge = 0.5 + 0.5 * math.cos(t * math.tau)
    p = hinge_side(hinge * 0.95, x=292)
    if hinge > 0.42:
        u = (hinge - 0.42) / 0.58
        wrist = (p.pelvis[0] + 18, lerp(p.chest[1] + 36, FLOOR - 86, u))
        arm_bend = -1
    else:
        u = cubic_out(1 - hinge / 0.42)
        wrist = (lerp(p.chest[0] + 28, p.chest[0] + 54, u), lerp(p.chest[1] + 28, p.chest[1] - 10, u))
        arm_bend = 1
    solve_arm(p, "n", wrist, arm_bend)
    solve_arm(p, "f", (wrist[0] - 8, wrist[1] + 3), arm_bend)
    kb_pos = (mix(p.wri_n, p.wri_f, 0.5)[0] + 2, mix(p.wri_n, p.wri_f, 0.5)[1] + 4)
    p.muscles = ("glutes", "hamstrings", "hips")
    p.glow = 0.25 + 0.75 * (1 - hinge)
    arrow = ((248, 248), (248, 188)) if hinge < 0.5 else ((368, 188), (318, 248))
    return p, "Hinge · Hip snap", [], [kb(kb_pos, -0.15 if hinge < 0.4 else 0.0)], arrow


def clip_sl_rdl(t: float):
    d = rep_amount(t, ecc=0.44, pause_b=0.10, con=0.30)
    p = hinge_side(d * 0.92, x=318)
    # free leg reaches back
    p.hip_f = (p.pelvis[0] - 6, p.pelvis[1] + 4)
    back = (p.hip_f[0] - 20 - 70 * d, lerp(p.hip_f[1] + 20, p.pelvis[1] - 8, d))
    solve_leg(p, "f", back, 1, plant=False)
    p.toe_f = (p.ankle_f[0] - 18, p.ankle_f[1] + 4)
    p.heel_f = (p.ankle_f[0] + 8, p.ankle_f[1] + 6)
    solve_leg(p, "n", (328, FLOOR - 10), -1)
    solve_arm(p, "n", (p.sho_n[0] + 6, lerp(p.sho_n[1] + 76, p.knee_n[1] + 10, d)), -1)
    solve_arm(p, "f", (p.sho_f[0] + 4, lerp(p.sho_f[1] + 74, p.knee_n[1] + 16, d)), -1)
    p.muscles = ("hamstrings", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Hinge · Square hips", [], [db(p.wri_n, 1.4)], None


def clip_reverse_lunge(t: float):
    d = rep_amount(t)
    p = standing_side(330)
    p.pelvis = (330 - 8 * d, lerp(p.pelvis[1], FLOOR - 128, d))
    p.chest = (p.pelvis[0] + 4, p.pelvis[1] - 86)
    place_head(p)
    p.hip_n = (p.pelvis[0] + 5, p.pelvis[1] + 5)
    p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 6)
    solve_leg(p, "n", (348, FLOOR - 10), -1)
    # rear leg steps back and knee drops
    rear_ankle = (lerp(312, 236, d), lerp(FLOOR - 10, FLOOR - 10, d))
    solve_leg(p, "f", rear_ankle, -1, plant=d < 0.85)
    if d > 0.7:
        p.knee_f = (p.hip_f[0] - 28, FLOOR - 18)
        p.ankle_f = (236, FLOOR - 10)
        p.toe_f = (222, FLOOR - 4)
        p.heel_f = (248, FLOOR - 8)
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 3, p.sho_n[1] + 72), -1)
    solve_arm(p, "f", (p.sho_f[0] + 1, p.sho_f[1] + 72), -1)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Drop straight down", [], [db(p.wri_n, 1.5), db(p.wri_f, 1.5)], None


def clip_sl_hip_thrust(t: float):
    d = rep_amount(t, ecc=0.36, pause_b=0.12, con=0.34)
    bench_x, bench_y = 148, FLOOR - 92
    p = Pose(view="side")
    # upper back on bench edge
    p.chest = (214, bench_y - 8)
    p.neck = (196, bench_y - 16)
    p.head = (176, bench_y - 22)
    hip_low = (330, FLOOR - 58)
    hip_high = (322, bench_y + 6)
    p.pelvis = mix(hip_low, hip_high, d)
    p.hip_n = (p.pelvis[0] + 4, p.pelvis[1] + 4)
    p.hip_f = (p.pelvis[0] - 6, p.pelvis[1] + 6)
    solve_leg(p, "n", (400, FLOOR - 10), -1)
    # free leg extended / slightly up
    p.knee_f = (p.hip_f[0] + 36, p.hip_f[1] - 28 - 10 * d)
    p.ankle_f = (p.knee_f[0] + 40, p.knee_f[1] - 18)
    p.toe_f = (p.ankle_f[0] + 16, p.ankle_f[1] - 4)
    p.heel_f = (p.ankle_f[0] - 6, p.ankle_f[1] + 6)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 4, p.chest[1] + 10)
    solve_arm(p, "n", (p.pelvis[0] - 8, p.pelvis[1] - 10), 1)
    solve_arm(p, "f", (p.chest[0] - 18, p.chest[1] + 28), 1)
    kb_pos = (p.pelvis[0] + 2, p.pelvis[1] - 18)
    p.muscles = ("glutes", "hamstrings")
    p.glow = 0.3 + 0.7 * d
    return p, "Drive hips · Lock out", [lambda ctx: draw_bench(ctx, bench_x, bench_y, 120)], [kb(kb_pos)], ((340, 200), (340, 150))


def clip_push_up(t: float, incline: bool = False):
    d = rep_amount(t, ecc=0.42, pause_b=0.08, con=0.32)
    box_top = FLOOR - 70
    hand_y = (box_top - 6) if incline else (FLOOR - 12)
    shoulder_high = hand_y - 78
    shoulder_low = hand_y - 36
    p = Pose(view="side")
    sy = lerp(shoulder_high, shoulder_low, d)
    p.chest = (214, sy)
    p.neck = (196, sy - 10)
    p.head = (176, sy - 16)
    p.pelvis = (340, sy + 18)
    p.hip_n = (342, sy + 22)
    p.hip_f = (334, sy + 26)
    foot_y = FLOOR - 10
    p.knee_n = mix(p.hip_n, (508, foot_y), 0.55)
    p.ankle_n = (508, foot_y)
    p.toe_n = (526, FLOOR - 4)
    p.heel_n = (496, FLOOR - 4)
    p.knee_f = (p.knee_n[0] - 6, p.knee_n[1] + 5)
    p.ankle_f = (500, foot_y + 2)
    p.toe_f = (518, FLOOR - 2)
    p.heel_f = (488, FLOOR - 2)
    if incline:
        p.knee_n = mix(p.hip_n, (476, FLOOR - 10), 0.55)
        p.ankle_n = (476, FLOOR - 10)
        p.toe_n = (496, FLOOR - 4)
        p.heel_n = (464, FLOOR - 4)
        p.knee_f = (p.knee_n[0] - 6, p.knee_n[1] + 5)
        p.ankle_f = (468, FLOOR - 8)
        p.toe_f = (488, FLOOR - 2)
        p.heel_f = (456, FLOOR - 2)
    p.sho_n = (220, sy + 8)
    p.sho_f = (208, sy + 12)
    hand = (214, hand_y)
    # elbows bend back as d increases
    p.wri_n = hand
    p.wri_f = (hand[0] - 10, hand[1] + 2)
    p.elb_n = (lerp(214, 248, d), lerp(sy + 40, hand_y - 8, 0.3) + 18 * d)
    p.elb_f = (p.elb_n[0] - 10, p.elb_n[1] + 4)
    p.muscles = ("chest", "triceps", "core")
    p.glow = 0.3 + 0.7 * d
    props_b = [lambda ctx: draw_box(ctx, 168, box_top, 92)] if incline else [lambda ctx: draw_mat(ctx, 150, FLOOR - 8, 390)]
    cue = "Straight line · Lower" if not incline else "Hands high · Plank"
    return p, cue, props_b, [], None


def clip_suitcase_carry(t: float):
    stride = walk_phase(t)
    p = standing_front(320)
    bob = 3 * abs(stride)
    p.pelvis = (p.pelvis[0], p.pelvis[1] + bob)
    p.chest = (p.chest[0], p.chest[1] + bob)
    place_head(p)
    # walk: opposite legs
    p.hip_n = (334, p.pelvis[1] + 5)
    p.hip_f = (306, p.pelvis[1] + 5)
    solve_leg(p, "n", (338 + 10 * stride, FLOOR - 10 - 8 * max(stride, 0)), -1, plant=stride < 0.2)
    solve_leg(p, "f", (302 - 10 * stride, FLOOR - 10 - 8 * max(-stride, 0)), 1, plant=stride > -0.2)
    p.sho_n = (344, p.chest[1] + 8)
    p.sho_f = (296, p.chest[1] + 8)
    solve_arm(p, "n", (348, p.sho_n[1] + 78), -1)
    solve_arm(p, "f", (292 - 6 * stride, p.sho_f[1] + 70), 1)
    p.muscles = ("core", "hips")
    p.glow = 0.55 + 0.25 * hold_breath(t)
    return p, "Stay tall · Don't lean", [], [kb(p.wri_n)], None


def clip_farmer(t: float):
    stride = walk_phase(t)
    p = standing_front(320)
    bob = 3 * abs(stride)
    p.pelvis = (320, p.pelvis[1] + bob)
    p.chest = (320, p.chest[1] + bob)
    place_head(p)
    p.hip_n = (334, p.pelvis[1] + 5)
    p.hip_f = (306, p.pelvis[1] + 5)
    solve_leg(p, "n", (338 + 16 * stride, FLOOR - 10 - 12 * max(stride, 0)), -1, plant=stride < 0.15)
    solve_leg(p, "f", (302 - 16 * stride, FLOOR - 10 - 12 * max(-stride, 0)), 1, plant=stride > -0.15)
    p.sho_n = (344, p.chest[1] + 8)
    p.sho_f = (296, p.chest[1] + 8)
    solve_arm(p, "n", (352, p.sho_n[1] + 76), -1)
    solve_arm(p, "f", (288, p.sho_f[1] + 76), 1)
    p.muscles = ("core", "shoulders")
    p.glow = 0.45
    return p, "Tall walk · Soft steps", [], [db(p.wri_n, 1.57, 1.55), db(p.wri_f, 1.57, 1.55)], None


def clip_incline_push_up(t: float):
    return clip_push_up(t, incline=True)


def clip_lateral_lunge(t: float):
    d = rep_amount(t)
    p = standing_front(300)
    # step to the right and sit into the right hip
    p.pelvis = (300 + 36 * d, lerp(p.pelvis[1], FLOOR - 128, d))
    p.chest = (p.pelvis[0] - 4, p.pelvis[1] - 86)
    place_head(p)
    p.hip_n = (p.pelvis[0] + 14, p.pelvis[1] + 5)
    p.hip_f = (p.pelvis[0] - 14, p.pelvis[1] + 5)
    solve_leg(p, "n", (300 + 78 * d, FLOOR - 10), -1)
    solve_leg(p, "f", (268, FLOOR - 10), 1)
    p.sho_n = (p.chest[0] + 24, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 24, p.chest[1] + 8)
    solve_arm(p, "n", (p.sho_n[0] + 2, p.sho_n[1] + 74), -1)
    solve_arm(p, "f", (p.sho_f[0] - 2, p.sho_f[1] + 74), 1)
    # trail leg stays long
    p.knee_f = mix(p.hip_f, p.ankle_f, 0.52)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Sit into hip", [], [db(p.wri_n, 1.57), db(p.wri_f, 1.57)], ((300, 200), (360, 200))


def clip_kb_row(t: float):
    d = rep_amount(t)
    p = hinge_side(0.78, x=248)
    bench_x, bench_y = 318, FLOOR - 88
    p.sho_f = (p.chest[0] + 18, p.chest[1] + 12)
    p.elb_f = (p.sho_f[0] + 28, bench_y - 28)
    p.wri_f = (368, bench_y - 2)
    # The bell hangs below the fist, so the finish has to lift the handle above the hip.
    hang = (p.sho_n[0] + 4, p.knee_n[1] + 22)
    row = (p.hip_n[0] + 6, p.hip_n[1] - 16)
    solve_arm(p, "n", mix(hang, row, d), 1)
    p.muscles = ("back", "lats")
    p.glow = 0.25 + 0.75 * d
    kb_pos = (p.wri_n[0], p.wri_n[1] + 1)
    return p, "Pull to hip", [lambda ctx: draw_bench(ctx, bench_x, bench_y, 120)], [kb(kb_pos, scale=1.05)], None


def clip_oh_hold(t: float):
    breath = hold_breath(t)
    p = standing_side(318)
    dy = 22
    p.pelvis = (p.pelvis[0], p.pelvis[1] + dy)
    p.chest = (p.chest[0], p.chest[1] + dy + 1.5 * breath)
    place_head(p)
    p.hip_n = (p.hip_n[0], p.hip_n[1] + dy)
    p.hip_f = (p.hip_f[0], p.hip_f[1] + dy)
    p.knee_n = (p.knee_n[0], p.knee_n[1] + dy * 0.4)
    p.knee_f = (p.knee_f[0], p.knee_f[1] + dy * 0.4)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 6)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 2, p.sho_n[1] - 72), 1)
    solve_arm(p, "f", (p.sho_f[0] + 2, p.sho_f[1] + 76), -1)
    kb_pos = (p.wri_n[0], p.wri_n[1] + 2)
    p.muscles = ("shoulders", "core")
    p.glow = 0.45 + 0.3 * breath
    return p, "Wrist stacked · Brace", [], [kb_oh(kb_pos)], None


def clip_balance_reach(t: float):
    d = rep_amount(t, ecc=0.40, pause_b=0.12, con=0.32)
    p = standing_front(320)
    p.hip_n = (334, p.pelvis[1] + 5)
    p.hip_f = (306, p.pelvis[1] + 5)
    solve_leg(p, "n", (336, FLOOR - 10), -1)
    # free leg reaches out and slightly back, knee soft, hips level
    reach = (300 - 86 * d, FLOOR - 12 - 34 * d)
    solve_leg(p, "f", reach, 1, plant=False)
    if d > 0.05:
        p.knee_f = mix(p.hip_f, p.ankle_f, 0.5)
        p.knee_f = (p.knee_f[0] - 4 * d, p.knee_f[1] + 6 * d)
    p.sho_n = (344, p.chest[1] + 8)
    p.sho_f = (296, p.chest[1] + 8)
    solve_arm(p, "n", (360, p.sho_n[1] + 40), -1)
    solve_arm(p, "f", (280, p.sho_f[1] + 40), 1)
    p.muscles = ("hips", "glutes")
    p.glow = 0.4 + 0.5 * d
    return p, "Level hips · Reach", [], [], None


def clip_skater(t: float):
    # lateral bound left-right
    phase = math.sin(t * math.tau)
    side = 1 if phase >= 0 else -1
    u = abs(phase)
    p = standing_front(320 + 50 * phase)
    p.pelvis = (p.pelvis[0], p.pelvis[1] + 10 * u)
    p.chest = (p.pelvis[0], p.pelvis[1] - 86)
    place_head(p)
    land = p.pelvis[0] + 8 * side
    trail = p.pelvis[0] - 46 * side
    if side > 0:
        p.hip_n = (p.pelvis[0] + 12, p.pelvis[1] + 5)
        p.hip_f = (p.pelvis[0] - 12, p.pelvis[1] + 5)
        solve_leg(p, "n", (land, FLOOR - 10), -1)
        solve_leg(p, "f", (trail, FLOOR - 18 - 10 * u), 1, plant=False)
        p.sho_n = (p.chest[0] + 24, p.chest[1] + 8)
        p.sho_f = (p.chest[0] - 24, p.chest[1] + 8)
        solve_arm(p, "n", (p.sho_n[0] + 18, p.sho_n[1] + 20), -1)
        solve_arm(p, "f", (p.sho_f[0] - 8, p.sho_f[1] + 50), 1)
    else:
        p.hip_n = (p.pelvis[0] + 12, p.pelvis[1] + 5)
        p.hip_f = (p.pelvis[0] - 12, p.pelvis[1] + 5)
        solve_leg(p, "f", (land, FLOOR - 10), 1)
        solve_leg(p, "n", (trail, FLOOR - 18 - 10 * u), -1, plant=False)
        p.sho_n = (p.chest[0] + 24, p.chest[1] + 8)
        p.sho_f = (p.chest[0] - 24, p.chest[1] + 8)
        solve_arm(p, "f", (p.sho_f[0] - 18, p.sho_f[1] + 20), 1)
        solve_arm(p, "n", (p.sho_n[0] + 8, p.sho_n[1] + 50), -1)
    p.muscles = ("glutes", "quads")
    p.glow = 0.4 + 0.5 * u
    return p, "Stick the landing", [], [], None


def clip_hip_lift(t: float):
    d = rep_amount(t, ecc=0.36, pause_b=0.12, con=0.34)
    p = standing_front(300)
    wall_x = 430
    p.hip_n = (314, p.pelvis[1] + 5)
    p.hip_f = (286, p.pelvis[1] + 5)
    solve_leg(p, "f", (286, FLOOR - 10), 1)
    # free leg abducts out to the side, knee mostly long
    lift = (314 + 58 * d, FLOOR - 10 - 48 * d)
    solve_leg(p, "n", lift, -1, plant=False)
    p.knee_n = mix(p.hip_n, p.ankle_n, 0.5)
    p.knee_n = (p.knee_n[0] + 4 * d, p.knee_n[1])
    p.sho_n = (324, p.chest[1] + 8)
    p.sho_f = (276, p.chest[1] + 8)
    solve_arm(p, "n", (348, p.sho_n[1] + 36), -1)
    solve_arm(p, "f", (268, p.sho_f[1] + 70), 1)
    p.muscles = ("hips", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Level pelvis · Lift", [lambda ctx: draw_wall(ctx, wall_x)], [], ((360, 250), (390, 200))


def clip_woodchop(t: float):
    d = 0.5 - 0.5 * math.cos(t * math.tau)  # 0 high, 1 low? 
    # t=0 high right, t=0.5 low left
    high = 0.5 + 0.5 * math.cos(t * math.tau)
    p = standing_front(320)
    twist = (1 - high) * 10
    p.chest = (320 - twist, p.chest[1] + 8 * (1 - high))
    place_head(p)
    p.sho_n = (p.chest[0] + 24, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 24, p.chest[1] + 8)
    high_hands = (386, p.sho_n[1] - 28)
    low_hands = (246, p.pelvis[1] + 34)
    hands = mix(high_hands, low_hands, 1 - high)
    solve_arm(p, "n", (hands[0] + 6, hands[1]), -1)
    solve_arm(p, "f", (hands[0] - 6, hands[1] + 2), 1)
    # trail foot pivot
    p.hip_n = (334, p.pelvis[1] + 5)
    p.hip_f = (306, p.pelvis[1] + 5)
    solve_leg(p, "n", (338, FLOOR - 10), -1)
    solve_leg(p, "f", (300, FLOOR - 10), 1)
    p.muscles = ("core", "shoulders")
    p.glow = 0.35 + 0.55 * (1 - high)
    db_pos = hands
    return p, "Rotate · Pivot trail foot", [], [db(db_pos, 0.55, 1.35)], ((390, 100), (250, 240))


def clip_step_down(t: float):
    d = rep_amount(t, ecc=0.48, pause_b=0.08, con=0.28)
    box_x, top = 236.0, FLOOR - 32
    tall = standing_side(292, floor=top)
    p = tall
    # Support knee bends so the free heel can reach the floor.
    p.pelvis = (292 + 8 * d, lerp(tall.pelvis[1], FLOOR - 150, d))
    p.chest = (p.pelvis[0] + 10, p.pelvis[1] - TORSO + 2)
    place_head(p, lean=4)
    p.hip_n = (p.pelvis[0] + 5, p.pelvis[1] + 5)
    p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 6)
    solve_leg(p, "n", (304, top - 10), -1, floor=top)
    heel = (lerp(340, 372, d), lerp(top - 6, FLOOR - 8, d))
    solve_leg(p, "f", heel, 1, floor=FLOOR, plant=False)
    p.sho_n = (p.chest[0] + 9, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 10, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 10, p.sho_n[1] + 50), -1)
    solve_arm(p, "f", (p.sho_f[0] + 8, p.sho_f[1] + 50), -1)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Slow lower · Tap heel", [lambda ctx: draw_box(ctx, box_x, top, 118)], [], ((378, 214), (378, 278))


def clip_suitcase_hold(t: float):
    breath = hold_breath(t)
    p = standing_front(320)
    p.chest = (p.chest[0], p.chest[1] + breath)
    place_head(p)
    p.sho_n = (344, p.chest[1] + 8)
    p.sho_f = (296, p.chest[1] + 8)
    solve_arm(p, "n", (350, p.sho_n[1] + 78), -1)
    solve_arm(p, "f", (292, p.sho_f[1] + 70), 1)
    p.muscles = ("core",)
    p.glow = 0.5 + 0.3 * breath
    return p, "Brace · Stay tall", [], [kb(p.wri_n)], None


def clip_wall_sit(t: float):
    breath = hold_breath(t)
    wall_x = 214
    p = standing_side(268)
    p.pelvis = (268, FLOOR - 128 + breath)
    p.chest = (258, p.pelvis[1] - 86)
    place_head(p)
    p.hip_n = (266, p.pelvis[1] + 5)
    p.hip_f = (256, p.pelvis[1] + 6)
    # thighs parallel: knees forward, shins vertical
    p.knee_n = (338, p.pelvis[1] + 6)
    p.ankle_n = (338, FLOOR - 10)
    p.toe_n = (360, FLOOR - 4)
    p.heel_n = (326, FLOOR - 4)
    p.knee_f = (328, p.pelvis[1] + 10)
    p.ankle_f = (328, FLOOR - 10)
    p.toe_f = (350, FLOOR - 4)
    p.heel_f = (316, FLOOR - 4)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 8, p.chest[1] + 10)
    solve_arm(p, "n", (p.sho_n[0] + 18, p.sho_n[1] + 36), -1)
    solve_arm(p, "f", (p.sho_f[0] + 14, p.sho_f[1] + 38), -1)
    p.muscles = ("quads",)
    p.glow = 0.5 + 0.35 * breath
    return p, "Thighs parallel · Hold", [lambda ctx: draw_wall(ctx, wall_x)], [], None


CLIPS = [
    ("bulgarian-split-squat", clip_bulgarian),
    ("step-up", clip_step_up),
    ("dumbbell-romanian-deadlift", clip_rdl),
    ("side-plank", clip_side_plank),
    ("chest-supported-row", clip_chest_row),
    ("standing-calf-raise", clip_calf_raise),
    ("one-arm-dumbbell-row", clip_db_row),
    ("half-kneeling-one-arm-overhead-press", clip_half_kneeling_press),
    ("rear-delt-raise", clip_rear_delt),
    ("overhead-triceps-extension", clip_triceps),
    ("dead-bug", clip_dead_bug),
    ("kettlebell-swing", clip_swing),
    ("single-leg-romanian-deadlift", clip_sl_rdl),
    ("reverse-lunge", clip_reverse_lunge),
    ("single-leg-hip-thrust", clip_sl_hip_thrust),
    ("push-up", clip_push_up),
    ("suitcase-carry", clip_suitcase_carry),
    ("farmer-carry", clip_farmer),
    ("incline-push-up", clip_incline_push_up),
    ("lateral-lunge", clip_lateral_lunge),
    ("one-arm-kettlebell-row", clip_kb_row),
    ("overhead-kettlebell-hold", clip_oh_hold),
    ("single-leg-balance-reach", clip_balance_reach),
    ("skater-side-step", clip_skater),
    ("standing-lateral-hip-lift", clip_hip_lift),
    ("standing-woodchop", clip_woodchop),
    ("step-down", clip_step_down),
    ("suitcase-hold", clip_suitcase_hold),
    ("wall-sit", clip_wall_sit),
]


def surface_to_png(surf, path: Path) -> None:
    surf.write_to_png(str(path))


def encode(folder: Path, dest: Path) -> None:
    subprocess.check_call(
        [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", str(folder / "f_%03d.png"),
            "-an", "-map_metadata", "-1",
            "-c:v", "libvpx-vp9",
            "-pix_fmt", "yuv420p",
            "-crf", "36",
            "-b:v", "0",
            "-row-mt", "1",
            "-cpu-used", "4",
            "-deadline", "good",
            str(dest),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def render_clip(slug: str, builder, dest: Path, still_dir: Path | None = None) -> None:
    with tempfile.TemporaryDirectory(prefix=f"form-{slug}-") as tmp:
        folder = Path(tmp)
        key_idx = {2, FRAMES // 5, int(FRAMES * 0.42), int(FRAMES * 0.72)}
        stills = []
        for i in range(FRAMES):
            t = i / FRAMES
            pose, cue, before, after, arrow = builder(t)
            surf = render_frame(pose, cue, before, after, arrow)
            surface_to_png(surf, folder / f"f_{i:03d}.png")
            if still_dir is not None and i in key_idx:
                stills.append(folder / f"f_{i:03d}.png")
        encode(folder, dest)
        if still_dir is not None:
            still_dir.mkdir(parents=True, exist_ok=True)
            sheet = Image.new("RGB", (W * 2, H * 2), (12, 13, 16))
            for n, src in enumerate(stills[:4]):
                im = Image.open(src).convert("RGB")
                sheet.paste(im, ((n % 2) * W, (n // 2) * H))
            draw = ImageDraw.Draw(sheet)
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf", 18)
            except OSError:
                font = ImageFont.load_default()
            draw.rectangle((0, H * 2 - 28, W * 2, H * 2), fill=(12, 13, 16))
            draw.text((12, H * 2 - 24), slug, fill=(242, 244, 247), font=font)
            sheet.save(still_dir / f"{slug}.png")


def write_contact_sheet(sheet_dir: Path, dest: Path) -> None:
    files = sorted(sheet_dir.glob("*.png"))
    if not files:
        return
    cols = 3
    thumb_w, thumb_h = 426, 240
    rows = math.ceil(len(files) / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (12, 13, 16))
    for i, path in enumerate(files):
        im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % cols) * thumb_w, (i // cols) * thumb_h))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", default=[])
    parser.add_argument("--sheets", type=Path, default=None)
    parser.add_argument("--stills-only", action="store_true")
    args = parser.parse_args()
    if subprocess.call(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        raise SystemExit("ffmpeg is required to encode the form clips")
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set(args.only)
    sheet_dir = args.sheets
    for slug, builder in CLIPS:
        if wanted and slug not in wanted:
            continue
        dest = OUT / f"{slug}.webm"
        if dest.name in WGER_KEEP:
            raise SystemExit(f"refusing to overwrite filmed clip {dest.name}")
        if args.stills_only and sheet_dir is not None:
            # still render frames to build sheets, skip encode by writing dest to tmp
            with tempfile.TemporaryDirectory() as tmp:
                render_clip(slug, builder, Path(tmp) / dest.name, sheet_dir)
        else:
            render_clip(slug, builder, dest, sheet_dir)
        size = dest.stat().st_size if dest.exists() else 0
        print(f"{dest.name:48} {size:7d}")
    if sheet_dir is not None:
        write_contact_sheet(sheet_dir, sheet_dir / "contact-sheet.png")


if __name__ == "__main__":
    main()
