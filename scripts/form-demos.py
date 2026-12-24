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
    ARM_REACH,
    FLOOR,
    H,
    SHIN,
    THIGH,
    TORSO,
    W,
    Pose,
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
    lock_arm,
    mix,
    place_head,
    render_frame,
    rep_amount,
    set_foot,
    sine_in_out,
    solve_arm,
    solve_leg,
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

# start, mid, peak / end-range, return
REP_KEYS = (0.02, 0.20, 0.45, 0.78)
CYCLE_KEYS = (0.00, 0.25, 0.50, 0.75)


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


def arms_down(p: Pose) -> None:
    solve_arm(p, "n", (p.sho_n[0] + 2, p.sho_n[1] + ARM_REACH), -1)
    solve_arm(p, "f", (p.sho_f[0] + 1, p.sho_f[1] + ARM_REACH - 1), -1)


def straight_leg(p: Pose, side: str, ankle: tuple[float, float], floor: float, planted: bool) -> None:
    hip = getattr(p, f"hip_{side}")
    knee = mix(hip, ankle, THIGH / (THIGH + SHIN))
    setattr(p, f"knee_{side}", knee)
    setattr(p, f"ankle_{side}", ankle)
    set_foot(p, side, ankle, floor, planted=planted)


# ---------------------------------------------------------------------------
# Clip builders. Each returns pose, cue, props_before, props_after, arrow.
# ---------------------------------------------------------------------------


def clip_bulgarian(t: float):
    d = rep_amount(t)
    bench_x, bench_y = 168, FLOOR - 58
    p = standing_side(340)
    p.pelvis = (338 - 2 * d, lerp(FLOOR - 166, FLOOR - 128, d))
    p.chest = (p.pelvis[0] + 6, p.pelvis[1] - 84)
    place_head(p)
    p.hip_n = (p.pelvis[0] + 4, p.pelvis[1] + 4)
    p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 5)
    solve_leg(p, "n", (366, FLOOR - 10), bend=-1)
    # Rear foot stays planted on the bench pad; the knee drops as the hips sink.
    rear = (214, bench_y - 8)
    # Bend the rear knee down toward the floor. The foot stays on the pad.
    solve_leg(p, "f", rear, bend=-1, floor=bench_y, plant=True)
    set_foot(p, "f", rear, bench_y, planted=True)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 9)
    p.sho_f = (p.chest[0] - 9, p.chest[1] + 11)
    arms_down(p)
    p.muscles = ("quads", "glutes")
    p.glow = 0.35 + 0.65 * d
    return p, "Front knee tracks", [lambda ctx: draw_bench(ctx, bench_x, bench_y, 108)], [db(p.wri_n, 1.5), db(p.wri_f, 1.5)], None


def clip_step_up(t: float):
    """Lead foot plants on the box, then the trail foot joins it.

    Planted feet stay inside leg reach of the hips, so a foot that should be
    on the floor or the box top never hangs in the air.
    """
    ground = 346.0
    box_h = 30.0
    top = ground - box_h
    box_x, box_w = 332.0, 136.0
    floor_ankle = ground - 10
    box_ankle = top - 10

    # Start close enough that the trail leg can stay planted while the lead
    # foot steps onto the near half of the box.
    trail_floor = (262.0, floor_ankle)
    lead_floor = (286.0, floor_ankle)
    lead_on = (356.0, box_ankle)
    trail_on = (334.0, box_ankle)
    stand_x = 274.0
    top_x = 346.0

    if t < 0.14:
        phase, u = "floor", 0.0
    elif t < 0.38:
        phase, u = "step", sine_in_out((t - 0.14) / 0.24)
    elif t < 0.56:
        phase, u = "drive", sine_in_out((t - 0.38) / 0.18)
    elif t < 0.70:
        phase, u = "top", 1.0
    elif t < 0.86:
        phase, u = "lower", sine_in_out((t - 0.70) / 0.16)
    else:
        phase, u = "down", sine_in_out((t - 0.86) / 0.14)

    if phase == "floor":
        body_x = stand_x
        pelvis_y = floor_ankle - (THIGH + SHIN) - 2
        lead, trail = lead_floor, trail_floor
        lead_plant = trail_plant = True
        lead_surf, trail_surf = ground, ground
    elif phase == "step":
        # Pelvis stays over the planted trail foot. Only the lead foot travels.
        body_x = stand_x
        pelvis_y = floor_ankle - (THIGH + SHIN) - 2
        lead = mix(lead_floor, lead_on, u)
        # Small lift so the shoe clears the box edge, then plant on the top.
        if 0.08 < u < 0.92:
            lead = (lead[0], lead[1] - 16 * math.sin(u * math.pi))
        trail = trail_floor
        lead_plant, trail_plant = u >= 0.92, True
        lead_surf, trail_surf = (top if lead_plant else ground), ground
    elif phase == "drive":
        body_x = lerp(stand_x, top_x, u)
        pelvis_y = lerp(floor_ankle - (THIGH + SHIN) - 2, box_ankle - (THIGH + SHIN) - 2, u)
        lead = lead_on
        trail = mix(trail_floor, trail_on, u)
        if 0.08 < u < 0.92:
            trail = (trail[0], trail[1] - 14 * math.sin(u * math.pi))
        lead_plant, trail_plant = True, u >= 0.92
        lead_surf, trail_surf = top, (top if trail_plant else ground)
    elif phase == "top":
        body_x = top_x
        pelvis_y = box_ankle - (THIGH + SHIN) - 2
        lead, trail = lead_on, trail_on
        lead_plant = trail_plant = True
        lead_surf = trail_surf = top
    elif phase == "lower":
        body_x = lerp(top_x, stand_x, u)
        pelvis_y = lerp(box_ankle - (THIGH + SHIN) - 2, floor_ankle - (THIGH + SHIN) - 2, u)
        lead = lead_on
        trail = mix(trail_on, trail_floor, u)
        if 0.08 < u < 0.92:
            trail = (trail[0], trail[1] - 14 * math.sin(u * math.pi))
        lead_plant, trail_plant = True, u >= 0.92
        lead_surf, trail_surf = top, (ground if trail_plant else top)
    else:
        body_x = stand_x
        pelvis_y = floor_ankle - (THIGH + SHIN) - 2
        lead = mix(lead_on, lead_floor, u)
        if 0.08 < u < 0.92:
            lead = (lead[0], lead[1] - 16 * math.sin(u * math.pi))
        trail = trail_floor
        lead_plant, trail_plant = u >= 0.92, True
        lead_surf, trail_surf = (ground if lead_plant else top), ground

    p = standing_side(body_x, floor=ground)
    p.floor = ground
    p.pelvis = (body_x, pelvis_y)
    p.chest = (body_x + 3, pelvis_y - TORSO)
    place_head(p)
    p.hip_n = (body_x + 4, pelvis_y + 4)
    p.hip_f = (body_x - 8, pelvis_y + 5)
    solve_leg(p, "n", lead, -1, floor=lead_surf, plant=lead_plant)
    solve_leg(p, "f", trail, -1, floor=trail_surf, plant=trail_plant)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 9)
    p.sho_f = (p.chest[0] - 9, p.chest[1] + 11)
    arms_down(p)
    effort = 0.0 if phase == "floor" else (1.0 if phase == "top" else 0.55)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.6 * effort
    return p, "Drive through heel", [lambda ctx, g=ground: draw_box(ctx, box_x, top, box_w, g)], [db(p.wri_n, 1.5), db(p.wri_f, 1.5)], None


def clip_rdl(t: float):
    d = rep_amount(t, ecc=0.44, pause_b=0.10, con=0.30)
    p = hinge_side(d, x=308)
    # Dumbbells stay close to the thighs and shins.
    hang = (p.sho_n[0] + 4, p.sho_n[1] + ARM_REACH - 4)
    low = (p.knee_n[0] + 8, p.knee_n[1] + 28)
    solve_arm(p, "n", mix(hang, low, d), -1)
    solve_arm(p, "f", (p.wri_n[0] - 8, p.wri_n[1] + 2), -1)
    p.muscles = ("hamstrings", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Hinge · Soft knees", [], [db(p.wri_n, 1.45), db(p.wri_f, 1.45)], None


def clip_side_plank(t: float):
    breath = hold_breath(t)
    lift = 4 * breath
    mat_y = FLOOR - 8
    p = Pose(view="side")
    # Straight line from head through heels. Top arm reaches straight up.
    p.pelvis = (340, 250 - lift)
    p.chest = (250, 246 - lift * 0.25)
    p.neck = (228, 242 - lift * 0.2)
    p.head = (206, 238 - lift * 0.15)
    p.look = -0.05
    p.hip_n = (342, 254 - lift)
    p.hip_f = (334, 258 - lift)
    p.knee_n = (414, 258 - lift * 0.3)
    p.ankle_n = (482, 266)
    set_foot(p, "n", p.ankle_n, mat_y + 6, planted=True)
    p.knee_f = (410, 264)
    p.ankle_f = (476, 272)
    set_foot(p, "f", p.ankle_f, mat_y + 8, planted=True)
    p.sho_n = (252, 254)
    p.elb_n = (250, mat_y - 4)
    p.wri_n = (286, mat_y - 2)
    p.sho_f = (244, 250)
    p.elb_f = (242, 206)
    p.wri_f = (240, 164)
    p.muscles = ("core", "hips")
    p.glow = 0.45 + 0.4 * breath
    return p, "Hips high · Brace", [lambda ctx: draw_mat(ctx, 160, mat_y, 380)], [], None


def clip_chest_row(t: float):
    d = rep_amount(t, ecc=0.34, pause_b=0.12, con=0.36)
    p = Pose(view="side")
    # Incline pad rises to the right: (262, 234) -> (423, 162).
    # Chest and belly sit on the pad. Head stays past the high edge.
    p.pelvis = (322, 198)
    p.chest = (376, 168)
    p.neck = (396, 156)
    p.head = (418, 146)
    p.look = -0.55
    p.hip_n = (326, 202)
    p.hip_f = (316, 204)
    # Soft standing knees behind the bench, feet flat on the floor.
    solve_leg(p, "n", (256, FLOOR - 10), 1)
    solve_leg(p, "f", (238, FLOOR - 10), 1)
    p.sho_n = (370, 178)
    p.sho_f = (362, 184)
    hang_n = (368, 258)
    hang_f = (356, 264)
    # Pull back toward the hip. Elbows stay under the torso and drive back.
    row_n = (308, 210)
    row_f = (296, 216)
    solve_arm(p, "n", mix(hang_n, row_n, d), -1)
    solve_arm(p, "f", mix(hang_f, row_f, d), -1)
    p.muscles = ("back", "lats", "rear-delts")
    p.glow = 0.25 + 0.75 * d
    return p, "Pull to hips", [lambda ctx: draw_incline_bench(ctx, 262, angle=24)], [db(p.wri_n, 0.15, 0.9), db(p.wri_f, 0.15, 0.9)], None


def clip_calf_raise(t: float):
    d = rep_amount(t, ecc=0.34, pause_b=0.16, con=0.30)
    p = standing_side(318)
    # Rise far enough to show the heel, and keep the head inside the stage.
    rise = 26 * d
    for attr in ("pelvis", "chest", "neck", "head", "hip_n", "hip_f", "sho_n", "sho_f"):
        pt = getattr(p, attr)
        setattr(p, attr, (pt[0], pt[1] - rise))
    for side in ("n", "f"):
        ankle = getattr(p, f"ankle_{side}")
        knee = getattr(p, f"knee_{side}")
        toe = getattr(p, f"toe_{side}")
        ankle = (ankle[0], ankle[1] - rise)
        setattr(p, f"ankle_{side}", ankle)
        setattr(p, f"knee_{side}", (knee[0], knee[1] - rise))
        # Toes stay planted; heels rise so the lift is obvious.
        setattr(p, f"toe_{side}", (toe[0], FLOOR - 3))
        setattr(p, f"heel_{side}", (ankle[0] - 12, FLOOR - 3 - rise))
    arms_down(p)
    p.muscles = ("calves",)
    p.glow = 0.3 + 0.7 * d
    return p, "Rise · Pause high", [], [], None


def _supported_row(t: float, kettlebell: bool):
    d = rep_amount(t)
    p = hinge_side(0.72, x=228)
    # Pad sits inside a normal arm reach so the support hand can rest on it
    # without stretching the forearm. Head stays clear of the pad edge.
    bench_x, bench_y = 286, 222
    p.sho_f = (p.chest[0] - 6, p.chest[1] + 12)
    support = (p.sho_f[0] + 36, bench_y - 3)
    solve_arm(p, "f", support, 1)
    hang = (p.sho_n[0] + 4, p.sho_n[1] + 72)
    # Finish beside the hip, elbow driving back, not up to the shoulder.
    row = (p.hip_n[0] + 10, p.hip_n[1] + 6)
    solve_arm(p, "n", mix(hang, row, d), -1)
    p.muscles = ("back", "lats")
    p.glow = 0.25 + 0.75 * d
    held = kb((p.wri_n[0], p.wri_n[1] + 1), scale=1.02) if kettlebell else db(p.wri_n, 0.15)
    return p, "Pull to hip", [lambda ctx: draw_bench(ctx, bench_x, bench_y, 132)], [held], None


def clip_db_row(t: float):
    return _supported_row(t, kettlebell=False)


def clip_kb_row(t: float):
    return _supported_row(t, kettlebell=True)


def clip_half_kneeling_press(t: float):
    d = rep_amount(t, ecc=0.34, pause_b=0.08, con=0.38)
    # Lower the stance so the locked dumbbell stays inside the stage.
    floor = 348.0
    p = standing_side(308, floor)
    p.floor = floor
    p.pelvis = (300, floor - 116)
    p.chest = (304, p.pelvis[1] - 84)
    place_head(p)
    p.hip_n = (306, p.pelvis[1] + 4)
    p.hip_f = (292, p.pelvis[1] + 5)
    solve_leg(p, "n", (352, floor - 10), -1, floor=floor)
    # Rear knee and the top of the rear foot stay on the floor.
    p.knee_f = (246, floor - 14)
    p.ankle_f = (214, floor - 12)
    set_foot(p, "f", p.ankle_f, floor, planted=True)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 9, p.chest[1] + 10)
    rack = (p.sho_n[0] + 8, p.sho_n[1] + 6)
    lock = (p.sho_n[0] + 2, p.sho_n[1] - ARM_REACH)
    solve_arm(p, "n", mix(rack, lock, d), 1)
    solve_arm(p, "f", (p.sho_f[0] - 2, p.sho_f[1] + 68), -1)
    p.muscles = ("shoulders", "triceps")
    p.glow = 0.3 + 0.7 * d
    return p, "Ribs down · Press", [], [db(p.wri_n, 0.05)], None


def clip_rear_delt(t: float):
    d = rep_amount(t)
    # Side view so the forward hinge is unmistakable. Arms sweep back and out.
    p = hinge_side(0.58, x=318)
    hang_n = (p.sho_n[0] + 2, p.sho_n[1] + 56)
    hang_f = (p.sho_f[0], p.sho_f[1] + 58)
    # Arc back and up so the hands finish behind the torso at shoulder height.
    mid_n = (p.sho_n[0] - 24, p.sho_n[1] + 30)
    mid_f = (p.sho_f[0] - 22, p.sho_f[1] + 32)
    raised_n = (p.sho_n[0] - 58, p.sho_n[1] + 2)
    raised_f = (p.sho_f[0] - 54, p.sho_f[1] + 6)
    if d < 0.5:
        target_n, target_f = mix(hang_n, mid_n, d / 0.5), mix(hang_f, mid_f, d / 0.5)
    else:
        target_n, target_f = mix(mid_n, raised_n, (d - 0.5) / 0.5), mix(mid_f, raised_f, (d - 0.5) / 0.5)
    solve_arm(p, "n", target_n, -1)
    solve_arm(p, "f", target_f, -1)
    p.muscles = ("rear-delts", "shoulders")
    p.glow = 0.25 + 0.75 * d
    return p, "Hinge · Raise wide", [], [db(p.wri_n, 0.15, 0.95), db(p.wri_f, 0.15, 0.95)], None


def clip_triceps(t: float):
    d = rep_amount(t, ecc=0.42, pause_b=0.08, con=0.32)
    # Lower the stance so the overhead dumbbell stays inside the stage.
    floor = 350.0
    p = standing_side(318, floor)
    p.floor = floor
    p.sho_n = (p.chest[0] + 6, p.chest[1] + 6)
    p.sho_f = (p.chest[0] - 6, p.chest[1] + 8)
    # Elbows stay stacked. The forearm keeps its length and the dumbbell
    # sweeps backward around the skull instead of crossing through it.
    p.elb_n = (p.sho_n[0] + 1, p.sho_n[1] - 40)
    p.elb_f = (p.sho_f[0], p.sho_f[1] - 38)
    ang = lerp(-math.pi / 2, -math.pi - 0.12, d)
    reach = 39.5
    p.wri_n = (p.elb_n[0] + math.cos(ang) * reach, p.elb_n[1] + math.sin(ang) * reach)
    p.wri_f = (p.elb_f[0] + math.cos(ang) * reach, p.elb_f[1] + math.sin(ang) * reach)
    # Once the hands pass behind the skull, draw the arms behind the head.
    p.extras["near_arm_behind"] = d > 0.42
    p.muscles = ("triceps",)
    p.glow = 0.3 + 0.7 * d
    return p, "Elbows in · Extend", [], [db((p.wri_n[0] - 2, p.wri_n[1]), 0.0, 0.78)], None


def clip_dead_bug(t: float):
    d = rep_amount(t, ecc=0.40, pause_b=0.08, con=0.36)
    mat_y = FLOOR - 8
    p = Pose(view="side")
    p.pelvis = (338, mat_y - 22)
    p.chest = (276, mat_y - 28)
    p.neck = (254, mat_y - 32)
    p.head = (232, mat_y - 34)
    p.hip_n = (340, mat_y - 18)
    p.hip_f = (332, mat_y - 16)
    # Opposite arm and leg reach long; the other pair stay bent over the body.
    p.knee_n = mix((366, mat_y - 74), (430, mat_y - 34), d)
    p.ankle_n = mix((392, mat_y - 74), (500, mat_y - 26), d)
    set_foot(p, "n", p.ankle_n, FLOOR, planted=False)
    p.knee_f = (364, mat_y - 68)
    p.ankle_f = (392, mat_y - 68)
    set_foot(p, "f", p.ankle_f, FLOOR, planted=False)
    p.sho_n = (278, mat_y - 24)
    p.elb_n = (258, mat_y - 58)
    p.wri_n = (248, mat_y - 90)
    p.sho_f = (270, mat_y - 20)
    p.elb_f = mix((250, mat_y - 52), (214, mat_y - 30), d)
    p.wri_f = mix((238, mat_y - 82), (168, mat_y - 28), d)
    p.muscles = ("core",)
    p.glow = 0.35 + 0.65 * d
    return p, "Low back down", [lambda ctx: draw_mat(ctx, 140, mat_y, 410)], [], None


def clip_swing(t: float):
    # t=0 is the hinged hike, t=0.5 is the tall lockout.
    hinge = 0.5 + 0.5 * math.cos(t * math.tau)
    p = hinge_side(hinge, x=292)
    if hinge < 0.06:
        # Tall lockout: ribs stacked, knees straight, no forward lean.
        p = standing_side(292)
        straight_leg(p, "n", (300, FLOOR - 10), FLOOR, planted=True)
        straight_leg(p, "f", (282, FLOOR - 10), FLOOR, planted=True)
        p.chest = (p.pelvis[0] + 2, p.pelvis[1] - TORSO)
        place_head(p)
        p.sho_n = (p.chest[0] + 7, p.chest[1] + 9)
        p.sho_f = (p.chest[0] - 9, p.chest[1] + 11)
    if hinge >= 0.5:
        u = (hinge - 0.5) / 0.5
        # Straight arms, bell hiked back between the legs.
        target = (lerp(p.sho_n[0] + 36, p.pelvis[0] + 8, u), lerp(p.chest[1] + 28, FLOOR - 78, u))
    else:
        u = 1.0 - hinge / 0.5
        # Float the bell out in front to chest height. Arms stay long.
        target = (p.sho_n[0] + 18 + 62 * u, lerp(p.sho_n[1] + 36, p.chest[1] + 4, u))
    lock_arm(p, "n", target, 1)
    lock_arm(p, "f", (target[0] - 7, target[1] + 2), 1)
    hands = mix(p.wri_n, p.wri_f, 0.5)
    kb_pos = (hands[0] + 1, hands[1] + 2)
    p.muscles = ("glutes", "hamstrings", "hips")
    p.glow = 0.25 + 0.75 * (1 - hinge)
    # Arc sits in front of the body, not through the torso.
    arrow = [(368, 250), (404, 196), (392, 148)] if hinge < 0.55 else None
    return p, "Hinge · Hip snap", [], [kb(kb_pos)], arrow


def clip_sl_rdl(t: float):
    d = rep_amount(t, ecc=0.44, pause_b=0.10, con=0.30)
    p = hinge_side(d * 0.95, x=330)
    solve_leg(p, "n", (338, FLOOR - 10), -1)
    # Free leg reaches straight back, in line with the hinged torso.
    p.hip_f = (p.pelvis[0] - 4, p.pelvis[1] + 3)
    reach = THIGH + SHIN - 6
    ankle = (
        lerp(p.hip_f[0] - 16, p.hip_f[0] - reach, d),
        lerp(FLOOR - 10, p.hip_f[1] + 10, d),
    )
    straight_leg(p, "f", ankle, FLOOR, planted=d < 0.08)
    hang = (p.sho_n[0] + 3, p.sho_n[1] + ARM_REACH - 6)
    low = (p.knee_n[0] + 6, lerp(p.sho_n[1] + 70, p.knee_n[1] + 24, d))
    solve_arm(p, "n", mix(hang, low, d), -1)
    solve_arm(p, "f", (p.wri_n[0] - 7, p.wri_n[1] + 2), -1)
    p.muscles = ("hamstrings", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Hinge · Square hips", [], [db(p.wri_n, 1.4)], None


def clip_reverse_lunge(t: float):
    d = rep_amount(t)
    p = standing_side(348)
    p.pelvis = (346 - 6 * d, lerp(p.pelvis[1], FLOOR - 126, d))
    p.chest = (p.pelvis[0] + 4, p.pelvis[1] - 84)
    place_head(p)
    p.hip_n = (p.pelvis[0] + 4, p.pelvis[1] + 4)
    p.hip_f = (p.pelvis[0] - 8, p.pelvis[1] + 5)
    solve_leg(p, "n", (366, FLOOR - 10), -1)
    rear = (lerp(326, 248, d), FLOOR - 10)
    solve_leg(p, "f", rear, -1, plant=True)
    if d > 0.72:
        # Rear knee drops toward the floor; the front foot stays planted.
        p.knee_f = (p.ankle_f[0] + 16, FLOOR - 16)
        set_foot(p, "f", (p.ankle_f[0], FLOOR - 12), FLOOR, planted=True)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 9)
    p.sho_f = (p.chest[0] - 9, p.chest[1] + 11)
    arms_down(p)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Drop straight down", [], [db(p.wri_n, 1.5), db(p.wri_f, 1.5)], None


def clip_sl_hip_thrust(t: float):
    d = rep_amount(t, ecc=0.36, pause_b=0.12, con=0.34)
    bench_x, bench_y = 150, FLOOR - 88
    p = Pose(view="side")
    # Upper back rests on the bench edge.
    p.chest = (214, bench_y - 6)
    p.neck = (196, bench_y - 14)
    p.head = (176, bench_y - 20)
    p.look = -0.2
    hip_low = (328, FLOOR - 56)
    hip_high = (318, bench_y + 8)
    p.pelvis = mix(hip_low, hip_high, d)
    p.hip_n = (p.pelvis[0] + 3, p.pelvis[1] + 3)
    p.hip_f = (p.pelvis[0] - 6, p.pelvis[1] + 5)
    solve_leg(p, "n", (392, FLOOR - 10), -1)
    # Free leg stays bent and lifted, knee driving up with the hips.
    p.knee_f = (p.hip_f[0] + 28, p.hip_f[1] - 36 - 8 * d)
    p.ankle_f = (p.knee_f[0] + 8, p.knee_f[1] - 34)
    set_foot(p, "f", p.ankle_f, FLOOR, planted=False)
    p.sho_n = (p.chest[0] + 6, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 4, p.chest[1] + 10)
    # Bell rests on the hip crease. The near hand stays on the handle.
    kb_pos = (p.pelvis[0] - 2, p.pelvis[1] - 36)
    p.wri_n = kb_pos
    p.elb_n = (mix(p.sho_n, kb_pos, 0.5)[0], mix(p.sho_n, kb_pos, 0.5)[1] + 7)
    solve_arm(p, "f", (p.chest[0] - 16, bench_y + 8), 1)
    p.muscles = ("glutes", "hamstrings")
    p.glow = 0.3 + 0.7 * d
    return p, "Drive hips · Lock out", [lambda ctx: draw_bench(ctx, bench_x, bench_y, 118)], [kb(kb_pos)], None


def clip_push_up(t: float, incline: bool = False):
    d = rep_amount(t, ecc=0.42, pause_b=0.08, con=0.32)
    box_top = FLOOR - 64
    hand = (196.0, (box_top - 4) if incline else (FLOOR - 11))
    heel = (500.0, FLOOR - 8) if not incline else (468.0, FLOOR - 8)
    # Straight plank: shoulders drop, hips stay on the line from shoulder to heel.
    sho_high = hand[1] - 74
    sho_low = hand[1] - 34
    sy = lerp(sho_high, sho_low, d)
    shoulder = (hand[0] + 8, sy)
    ankle = (heel[0] - 8, heel[1] - 2)
    p = Pose(view="side")
    p.chest = shoulder
    p.neck = (shoulder[0] - 16, shoulder[1] - 8)
    p.head = (shoulder[0] - 34, shoulder[1] - 12)
    p.look = 0.15
    p.pelvis = mix(shoulder, ankle, 0.46)
    p.hip_n = (p.pelvis[0] + 2, p.pelvis[1] + 3)
    p.hip_f = (p.pelvis[0] - 6, p.pelvis[1] + 5)
    p.ankle_n = ankle
    p.knee_n = mix(p.hip_n, ankle, 0.55)
    set_foot(p, "n", ankle, FLOOR, planted=True)
    p.ankle_f = (ankle[0] - 8, ankle[1] + 2)
    p.knee_f = mix(p.hip_f, p.ankle_f, 0.55)
    set_foot(p, "f", p.ankle_f, FLOOR, planted=True)
    p.sho_n = (shoulder[0] + 4, shoulder[1] + 6)
    p.sho_f = (shoulder[0] - 8, shoulder[1] + 8)
    p.wri_n = hand
    p.wri_f = (hand[0] - 8, hand[1] + 2)
    p.elb_n = (lerp(hand[0] + 2, hand[0] + 28, d), lerp(shoulder[1] + 36, hand[1] - 16, d))
    p.elb_f = (p.elb_n[0] - 8, p.elb_n[1] + 3)
    p.muscles = ("chest", "triceps", "core")
    p.glow = 0.3 + 0.7 * d
    props = [lambda ctx: draw_box(ctx, 150, box_top, 96)] if incline else [lambda ctx: draw_mat(ctx, 150, FLOOR - 8, 390)]
    cue = "Hands high · Plank" if incline else "Straight line · Lower"
    return p, cue, props, [], None


def _walk_front(t: float, x: float = 320.0) -> Pose:
    """Upright front-view stride. Knees stay over the feet."""
    stride = walk_phase(t)
    p = standing_front(x)
    bob = 2.2 * abs(stride)
    p.pelvis = (x, p.pelvis[1] + bob)
    p.chest = (x, p.chest[1] + bob)
    place_head(p)
    p.hip_n = (x + 12, p.pelvis[1] + 5)
    p.hip_f = (x - 12, p.pelvis[1] + 5)
    # One foot stays planted; the other lifts a little and steps through.
    n_lift = 16 * max(stride, 0.0)
    f_lift = 16 * max(-stride, 0.0)
    n_step = 7 * stride
    f_step = -7 * stride
    solve_leg(p, "n", (x + 13 + n_step, FLOOR - 10 - n_lift), -1, plant=n_lift < 1.5)
    solve_leg(p, "f", (x - 13 + f_step, FLOOR - 10 - f_lift), 1, plant=f_lift < 1.5)
    # Force knees onto the hip-to-foot line so they cannot cave inward.
    p.knee_n = (p.ankle_n[0], mix(p.hip_n, p.ankle_n, 0.52)[1])
    p.knee_f = (p.ankle_f[0], mix(p.hip_f, p.ankle_f, 0.52)[1])
    p.sho_n = (x + 23, p.chest[1] + 9)
    p.sho_f = (x - 23, p.chest[1] + 9)
    return p


def clip_suitcase_carry(t: float):
    p = _walk_front(t)
    solve_arm(p, "n", (p.sho_n[0] + 3, p.sho_n[1] + ARM_REACH - 2), -1)
    solve_arm(p, "f", (p.sho_f[0] - 2, p.sho_f[1] + 64), 1)
    p.muscles = ("core", "hips")
    p.glow = 0.55 + 0.25 * hold_breath(t)
    return p, "Stay tall · Don't lean", [], [kb(p.wri_n)], None


def clip_farmer(t: float):
    p = _walk_front(t)
    solve_arm(p, "n", (p.sho_n[0] + 4, p.sho_n[1] + ARM_REACH - 2), -1)
    solve_arm(p, "f", (p.sho_f[0] - 4, p.sho_f[1] + ARM_REACH - 2), 1)
    p.muscles = ("core", "shoulders")
    p.glow = 0.45
    return p, "Tall walk · Soft steps", [], [db(p.wri_n, 1.57, 1.45), db(p.wri_f, 1.57, 1.45)], None


def clip_incline_push_up(t: float):
    return clip_push_up(t, incline=True)


def clip_lateral_lunge(t: float):
    d = rep_amount(t)
    p = standing_front(292)
    ankle_n = (292 + 86 * d, FLOOR - 10)
    ankle_f = (268.0, FLOOR - 10)
    p.pelvis = (292 + 40 * d, lerp(p.pelvis[1], FLOOR - 126, d))
    p.chest = (p.pelvis[0] - 2, p.pelvis[1] - 84)
    place_head(p)
    p.hip_n = (p.pelvis[0] + 12, p.pelvis[1] + 4)
    p.hip_f = (p.pelvis[0] - 12, p.pelvis[1] + 4)
    solve_leg(p, "n", ankle_n, -1)
    # Working knee tracks over the planted foot, not inward.
    p.knee_n = (ankle_n[0] - 2 * d, p.knee_n[1])
    straight_leg(p, "f", ankle_f, FLOOR, planted=True)
    p.sho_n = (p.chest[0] + 23, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 23, p.chest[1] + 8)
    solve_arm(p, "n", (p.sho_n[0] + 1, p.sho_n[1] + 70), -1)
    solve_arm(p, "f", (p.sho_f[0] - 1, p.sho_f[1] + 70), 1)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Sit into hip", [], [], None


def clip_oh_hold(t: float):
    breath = hold_breath(t)
    # Lower the stance so a locked overhead arm and the stacked bell stay in frame.
    floor = 352.0
    p = standing_side(318, floor)
    p.floor = floor
    # Ribs stacked over the pelvis. Arm locked straight beside the ear.
    p.chest = (p.pelvis[0] + 2, p.chest[1] + 1.2 * breath)
    place_head(p)
    p.sho_n = (p.head[0] + 12, p.chest[1] + 2)
    p.sho_f = (p.chest[0] - 8, p.chest[1] + 10)
    wrist = (p.sho_n[0], p.sho_n[1] - ARM_REACH)
    p.wri_n = wrist
    p.elb_n = mix(p.sho_n, wrist, 0.5)
    solve_arm(p, "f", (p.sho_f[0] + 1, p.sho_f[1] + ARM_REACH - 2), -1)
    p.muscles = ("shoulders", "core")
    p.glow = 0.45 + 0.3 * breath
    return p, "Wrist stacked · Brace", [], [kb_oh((wrist[0], wrist[1] - 1), 0.78)], None


def clip_balance_reach(t: float):
    d = rep_amount(t, ecc=0.40, pause_b=0.12, con=0.32)
    p = standing_front(328)
    p.hip_n = (340, p.pelvis[1] + 5)
    p.hip_f = (316, p.pelvis[1] + 5)
    solve_leg(p, "n", (342, FLOOR - 10), -1)
    p.knee_n = (342, p.knee_n[1])
    reach = (lerp(314, 248, d), lerp(FLOOR - 10, FLOOR - 28, d))
    solve_leg(p, "f", reach, 1, plant=d < 0.08)
    if d >= 0.08:
        set_foot(p, "f", p.ankle_f, FLOOR, planted=False)
    p.sho_n = (350, p.chest[1] + 8)
    p.sho_f = (306, p.chest[1] + 8)
    # Hands on hips, pelvis stays level.
    solve_arm(p, "n", (p.hip_n[0] + 8, p.hip_n[1] - 6), -1)
    solve_arm(p, "f", (p.hip_f[0] - 8, p.hip_f[1] - 6), 1)
    p.muscles = ("hips", "glutes")
    p.glow = 0.4 + 0.5 * d
    return p, "Level hips · Reach", [], [], None


def clip_skater(t: float):
    phase = math.sin(t * math.tau)
    side = 1 if phase >= 0 else -1
    u = abs(phase)
    x = 320 + 46 * phase
    p = standing_front(x)
    p.pelvis = (x, p.pelvis[1] + 12 * u)
    p.chest = (x, p.pelvis[1] - 84)
    place_head(p)
    land_x = x + 6 * side
    trail_x = x - 42 * side
    p.hip_n = (x + 12, p.pelvis[1] + 5)
    p.hip_f = (x - 12, p.pelvis[1] + 5)
    if side > 0:
        solve_leg(p, "n", (land_x, FLOOR - 10), -1)
        solve_leg(p, "f", (trail_x, FLOOR - 16 - 8 * u), 1, plant=u < 0.25)
        p.knee_n = (land_x, p.knee_n[1])
    else:
        solve_leg(p, "f", (land_x, FLOOR - 10), 1)
        solve_leg(p, "n", (trail_x, FLOOR - 16 - 8 * u), -1, plant=u < 0.25)
        p.knee_f = (land_x, p.knee_f[1])
    p.sho_n = (x + 23, p.chest[1] + 8)
    p.sho_f = (x - 23, p.chest[1] + 8)
    solve_arm(p, "n", (p.sho_n[0] + 16 * side, p.sho_n[1] + 28), -1)
    solve_arm(p, "f", (p.sho_f[0] - 10 * side, p.sho_f[1] + 46), 1)
    p.muscles = ("glutes", "quads")
    p.glow = 0.4 + 0.5 * u
    return p, "Stick the landing", [], [], None


def clip_hip_lift(t: float):
    d = rep_amount(t, ecc=0.36, pause_b=0.12, con=0.34)
    p = standing_front(292)
    wall_x = 424
    p.hip_n = (304, p.pelvis[1] + 5)
    p.hip_f = (280, p.pelvis[1] + 5)
    solve_leg(p, "f", (280, FLOOR - 10), 1)
    p.knee_f = (280, p.knee_f[1])
    # Straight free leg abducts out to the side. Pelvis stays level.
    ankle = (304 + 64 * d, FLOOR - 10 - 50 * d)
    straight_leg(p, "n", ankle, FLOOR, planted=d < 0.06)
    p.sho_n = (314, p.chest[1] + 8)
    p.sho_f = (270, p.chest[1] + 8)
    solve_arm(p, "n", (p.hip_n[0] + 10, p.hip_n[1] - 4), -1)
    solve_arm(p, "f", (p.sho_f[0] - 2, p.sho_f[1] + 68), 1)
    p.muscles = ("hips", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Level pelvis · Lift", [lambda ctx: draw_wall(ctx, wall_x)], [], None


def clip_woodchop(t: float):
    high = 0.5 + 0.5 * math.cos(t * math.tau)
    p = standing_front(320)
    twist = (1 - high) * 8
    p.chest = (320 - twist, p.chest[1] + 6 * (1 - high))
    place_head(p)
    p.sho_n = (p.chest[0] + 23, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 23, p.chest[1] + 8)
    high_hands = (378, p.sho_n[1] - 22)
    low_hands = (252, p.pelvis[1] + 28)
    hands = mix(high_hands, low_hands, 1 - high)
    solve_arm(p, "n", (hands[0] + 5, hands[1]), -1)
    solve_arm(p, "f", (hands[0] - 5, hands[1] + 2), 1)
    p.hip_n = (334, p.pelvis[1] + 5)
    p.hip_f = (306, p.pelvis[1] + 5)
    solve_leg(p, "n", (338, FLOOR - 10), -1)
    solve_leg(p, "f", (300, FLOOR - 10), 1)
    p.knee_n = (338, p.knee_n[1])
    p.knee_f = (300, p.knee_f[1])
    # Trail foot pivots: the rear heel turns as the torso rotates.
    p.toe_f = (p.toe_f[0] - 4 * (1 - high), p.toe_f[1])
    p.heel_f = (p.heel_f[0] + 3 * (1 - high), p.heel_f[1])
    p.muscles = ("core", "shoulders")
    p.glow = 0.35 + 0.55 * (1 - high)
    # Curved cue outside the body, never across the torso.
    arrow = [(404, 92), (430, 150), (408, 214)]
    return p, "Rotate · Pivot trail foot", [], [db(hands, 0.7, 1.25)], arrow


def clip_step_down(t: float):
    d = rep_amount(t, ecc=0.48, pause_b=0.08, con=0.28)
    box_x, top, box_w = 214.0, FLOOR - 28, 124.0
    # Box spans 214..338. Standing foot stays flat on the top.
    stand_x = 286.0
    p = standing_side(stand_x, floor=top)
    # Hips sit back as the free heel lowers. The standing shin stays quiet.
    p.pelvis = (stand_x - 16 * d, lerp(top - 160, top - 132, d))
    p.chest = (p.pelvis[0] + 6, p.pelvis[1] - TORSO + 2)
    place_head(p, lean=2)
    p.hip_n = (p.pelvis[0] + 4, p.pelvis[1] + 4)
    p.hip_f = (p.pelvis[0] - 7, p.pelvis[1] + 5)
    solve_leg(p, "n", (stand_x + 4, top - 10), -1, floor=top, plant=True)
    # Keep the standing knee over the planted foot, not jutting past the toes.
    p.knee_n = (stand_x + 8 + 6 * d, p.knee_n[1])
    # Free heel lowers just past the front edge and taps the floor.
    heel = (lerp(stand_x + 22, 352, d), lerp(top - 6, FLOOR - 10, d))
    solve_leg(p, "f", heel, -1, floor=FLOOR, plant=d > 0.92)
    if d <= 0.92:
        set_foot(p, "f", p.ankle_f, FLOOR, planted=False)
    p.sho_n = (p.chest[0] + 8, p.chest[1] + 9)
    p.sho_f = (p.chest[0] - 8, p.chest[1] + 11)
    solve_arm(p, "n", (p.sho_n[0] + 6, p.sho_n[1] + 52), -1)
    solve_arm(p, "f", (p.sho_f[0] + 4, p.sho_f[1] + 52), -1)
    p.muscles = ("quads", "glutes")
    p.glow = 0.3 + 0.7 * d
    return p, "Slow lower · Tap heel", [lambda ctx: draw_box(ctx, box_x, top, box_w)], [], None


def clip_suitcase_hold(t: float):
    breath = hold_breath(t)
    p = standing_front(320)
    p.chest = (p.chest[0], p.chest[1] + breath)
    place_head(p)
    p.sho_n = (343, p.chest[1] + 8)
    p.sho_f = (297, p.chest[1] + 8)
    solve_arm(p, "n", (348, p.sho_n[1] + ARM_REACH - 2), -1)
    solve_arm(p, "f", (292, p.sho_f[1] + 64), 1)
    p.muscles = ("core",)
    p.glow = 0.5 + 0.3 * breath
    return p, "Brace · Stay tall", [], [kb(p.wri_n)], None


def clip_wall_sit(t: float):
    breath = hold_breath(t)
    wall_x = 176
    # draw_wall paints a 36px slab. The right face is the contact plane.
    wall_face = wall_x + 36
    p = Pose(view="side")
    # Back and the back of the head stay flush to the wall face.
    # Thighs parallel, shins vertical.
    pelvis_y = FLOOR - 10 - SHIN - 2 + breath * 0.6
    p.pelvis = (wall_face + 13, pelvis_y)
    # Back of the skull and the traps sit on the wall face.
    p.chest = (wall_face + 16, p.pelvis[1] - 84)
    p.neck = (wall_face + 12, p.chest[1] - 14)
    p.head = (wall_face + 13, p.neck[1] - 18)
    p.look = 0.0
    hip_y = p.pelvis[1] + 2
    knee_x = p.pelvis[0] + THIGH - 4
    p.hip_n = (p.pelvis[0] + 4, hip_y)
    p.hip_f = (p.pelvis[0] - 2, hip_y + 2)
    p.knee_n = (knee_x, hip_y)
    p.ankle_n = (knee_x, FLOOR - 10)
    set_foot(p, "n", p.ankle_n, FLOOR, planted=True)
    p.knee_f = (knee_x - 8, hip_y + 2)
    p.ankle_f = (knee_x - 8, FLOOR - 10)
    set_foot(p, "f", p.ankle_f, FLOOR, planted=True)
    p.sho_n = (p.chest[0] + 6, p.chest[1] + 8)
    p.sho_f = (p.chest[0] - 4, p.chest[1] + 10)
    # Hands rest on the thighs. Elbows stay close, no chicken wings.
    solve_arm(p, "n", (p.knee_n[0] - 18, p.knee_n[1] - 8), -1)
    solve_arm(p, "f", (p.knee_f[0] - 16, p.knee_f[1] - 6), -1)
    p.muscles = ("quads",)
    p.glow = 0.5 + 0.35 * breath
    return p, "Thighs parallel · Hold", [lambda ctx: draw_wall(ctx, wall_x)], [], None


CLIPS = [
    ("bulgarian-split-squat", clip_bulgarian, REP_KEYS),
    ("step-up", clip_step_up, (0.08, 0.39, 0.62, 0.92)),
    ("dumbbell-romanian-deadlift", clip_rdl, REP_KEYS),
    ("side-plank", clip_side_plank, CYCLE_KEYS),
    ("chest-supported-row", clip_chest_row, REP_KEYS),
    ("standing-calf-raise", clip_calf_raise, REP_KEYS),
    ("one-arm-dumbbell-row", clip_db_row, REP_KEYS),
    ("half-kneeling-one-arm-overhead-press", clip_half_kneeling_press, (0.02, 0.18, 0.38, 0.70)),
    ("rear-delt-raise", clip_rear_delt, REP_KEYS),
    ("overhead-triceps-extension", clip_triceps, REP_KEYS),
    ("dead-bug", clip_dead_bug, REP_KEYS),
    ("kettlebell-swing", clip_swing, CYCLE_KEYS),
    ("single-leg-romanian-deadlift", clip_sl_rdl, REP_KEYS),
    ("reverse-lunge", clip_reverse_lunge, REP_KEYS),
    ("single-leg-hip-thrust", clip_sl_hip_thrust, REP_KEYS),
    ("push-up", clip_push_up, REP_KEYS),
    ("suitcase-carry", clip_suitcase_carry, CYCLE_KEYS),
    ("farmer-carry", clip_farmer, CYCLE_KEYS),
    ("incline-push-up", clip_incline_push_up, REP_KEYS),
    ("lateral-lunge", clip_lateral_lunge, REP_KEYS),
    ("one-arm-kettlebell-row", clip_kb_row, REP_KEYS),
    ("overhead-kettlebell-hold", clip_oh_hold, CYCLE_KEYS),
    ("single-leg-balance-reach", clip_balance_reach, REP_KEYS),
    ("skater-side-step", clip_skater, CYCLE_KEYS),
    ("standing-lateral-hip-lift", clip_hip_lift, REP_KEYS),
    ("standing-woodchop", clip_woodchop, CYCLE_KEYS),
    ("step-down", clip_step_down, REP_KEYS),
    ("suitcase-hold", clip_suitcase_hold, CYCLE_KEYS),
    ("wall-sit", clip_wall_sit, CYCLE_KEYS),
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


def _font(size: int):
    for path in (
        "/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_clip(slug: str, builder, keys, dest: Path, still_dir: Path | None = None) -> None:
    with tempfile.TemporaryDirectory(prefix=f"form-{slug}-") as tmp:
        folder = Path(tmp)
        frames = []
        for i in range(FRAMES):
            t = i / FRAMES
            pose, cue, before, after, arrow = builder(t)
            surf = render_frame(pose, cue, before, after, arrow)
            path = folder / f"f_{i:03d}.png"
            surface_to_png(surf, path)
            frames.append(path)
        if dest is not None:
            encode(folder, dest)
        if still_dir is not None:
            still_dir.mkdir(parents=True, exist_ok=True)
            sheet = Image.new("RGB", (W * 2, H * 2), (12, 13, 16))
            for n, key_t in enumerate(keys):
                idx = min(FRAMES - 1, max(0, int(round(key_t * FRAMES)) % FRAMES))
                im = Image.open(frames[idx]).convert("RGB")
                sheet.paste(im, ((n % 2) * W, (n // 2) * H))
            sheet.save(still_dir / f"{slug}.png")


def write_contact_sheets(sheet_dir: Path) -> list[Path]:
    """Three readable sheets, about ten exercises each. Never includes a sheet image."""
    slugs = [slug for slug, _, _ in CLIPS]
    groups = [slugs[0:10], slugs[10:20], slugs[20:]]
    written = []
    label_h = 28
    row_h = H + label_h
    for n, group in enumerate(groups, 1):
        sheet = Image.new("RGB", (W * 4, row_h * len(group)), (12, 13, 16))
        draw = ImageDraw.Draw(sheet)
        font = _font(18)
        for row, slug in enumerate(group):
            src = sheet_dir / f"{slug}.png"
            if not src.exists():
                continue
            im = Image.open(src).convert("RGB")
            # Per-clip sheet is a 2x2 of the four phases. Unpack into one row.
            y = row * row_h
            draw.text((12, y + 6), slug, fill=(242, 244, 247), font=font)
            for i in range(4):
                cell = im.crop(((i % 2) * W, (i // 2) * H, (i % 2) * W + W, (i // 2) * H + H))
                sheet.paste(cell, (i * W, y + label_h))
        dest = sheet_dir / f"sheet-{n}.png"
        sheet.save(dest)
        written.append(dest)
    return written


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append", default=[])
    parser.add_argument("--sheets", type=Path, default=None)
    parser.add_argument("--stills-only", action="store_true")
    args = parser.parse_args()
    if not args.stills_only and subprocess.call(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        raise SystemExit("ffmpeg is required to encode the form clips")
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set(args.only)
    sheet_dir = args.sheets
    for slug, builder, keys in CLIPS:
        if wanted and slug not in wanted:
            continue
        dest = OUT / f"{slug}.webm"
        if dest.name in WGER_KEEP:
            raise SystemExit(f"refusing to overwrite filmed clip {dest.name}")
        if args.stills_only and sheet_dir is not None:
            render_clip(slug, builder, keys, None, sheet_dir)
            print(f"{slug:48} stills")
        else:
            render_clip(slug, builder, keys, dest, sheet_dir)
            size = dest.stat().st_size if dest.exists() else 0
            print(f"{dest.name:48} {size:7d}")
    if sheet_dir is not None and not wanted:
        for path in write_contact_sheets(sheet_dir):
            print(path)


if __name__ == "__main__":
    main()
