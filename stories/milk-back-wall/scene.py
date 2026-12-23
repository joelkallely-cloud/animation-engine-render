"""The Store Owner Who Moved the Milk to the Back Wall (54.40 s Short) — Unique Neighborhood Market Edition.

Unique Environment:
  - Hero Market (x = -6.0..4.9): Sunlit cream terrazzo floor (organic stone flecks, no checkerboard),
    warm plaster back wall with honey cedar wainscot, forest-green & cream striped dairy awning,
    outdoor grassy yard with pine trees behind low windows, wooden produce crates, and a giant
    growing thermal paper receipt scroll on a brass-and-oak checkout easel (+38% / $25 payoff).
  - Asphalt Crosswalk Street (x = 4.9..7.8): Real asphalt road with yellow center dashes,
    white crosswalk stripes, stone curb, and street lamp (replaces the old bare glass divider).
  - Rival Red-Brick QuickMart (x = 7.8..14.5): Warm red brick masonry facade (k=38), crimson-and-cream
    striped awning, poured concrete sidewalk apron, front-door milk cooler, and a stubby red receipt.
"""

from math import cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture, walk
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, ease, eye3, lerp, roll, rot, tilt
from engine.environments import pine
from engine.scene import Scene

SHADER = (Path(__file__).parent / "shader.glsl").read_text(encoding="utf-8")


def _spec(name, style, body, clothes, hair="#2a1d1f", hat="#fffaf0", expression="smile"):
    return CharacterSpec(
        name,
        style,
        skin="#ffe0c2",
        body=body,
        clothes=clothes,
        hair=hair,
        hat=hat,
        ratio=1.06,
        band=(1.01, 1.11),
        expression=expression,
    )


owner = _spec("Owner", "owner", "#2a6f4e", "#fff8eb", hair="#3d2817", hat="#1b4332", expression="determined")
shopper = _spec("Shopper", "knit", "#2a6f97", "#fdf0d5", hair="#2f243a", hat="#e07a5f", expression="surprised")
rival = _spec("Rival", "bowler", "#9e2a2b", "#fff3e0", hair="#2a1d1f", hat="#540b0e", expression="smile")
buyer = _spec("Buyer", "flat", "#4a5759", "#e8edf2", hair="#4a403a", hat="#2b3445", expression="neutral")
CAST = (owner, shopper, rival, buyer)

SIGNS = ("BACK-WALL MILK", "+$6", "+$15")


def _blink(t, base_expr, period=3.3):
    phase = t % period
    return "blink" if 0.08 < phase < 0.20 else base_expr


def _sweat_drops(m, head, H, t, active):
    if active <= 0.05:
        return
    for j in range(2):
        age = (t * 1.55 + j * 0.5) % 1.0
        drop_pos = head + H @ V(0.54 + 0.14 * age + 0.06 * j, 0.34 - 0.26 * age**2, 0.22)
        s = (1.0 - age) * active
        if s > 0.1:
            m.ball(drop_pos, (0.048 * s, 0.075 * s, 0.048 * s), 49, n=8, m=6)


def _milk_carton(m, pos, scale=1.0, R=eye3):
    m.box(pos, (0.22 * scale, 0.34 * scale, 0.22 * scale), 85, 0, R)
    m.box(pos + V(0, 0.19 * scale, 0), (0.14 * scale, 0.08 * scale, 0.14 * scale), 81, 0, R)


def _milk_cooler(m, pos, scale=1.0, glowing=True):
    cx, cy, cz = pos
    m.box(V(cx, cy + 1.05 * scale, cz - 0.18 * scale), (2.05 * scale, 2.10 * scale, 0.82 * scale), 44)
    m.box(V(cx, cy + 2.18 * scale, cz - 0.04 * scale), (2.15 * scale, 0.22 * scale, 1.05 * scale), 81 if glowing else 83)
    m.box(V(cx, cy + 1.05 * scale, cz + 0.08 * scale), (1.82 * scale, 1.82 * scale, 0.10 * scale), 85 if glowing else 83)
    for sy in (0.62, 1.24):
        m.box(V(cx, cy + sy * scale, cz + 0.24 * scale), (1.80 * scale, 0.07 * scale, 0.36 * scale), 31)
        for j in range(5):
            mx = cx + (-0.64 + j * 0.32) * scale
            _milk_carton(m, V(mx, cy + (sy + 0.20) * scale, cz + 0.28 * scale), scale=0.88 * scale)


def _aisle_gondola(m, cx, cz, prod_k, lit=False):
    """Warm honey-wood neighborhood grocery shelf unit."""
    m.box(V(cx, 0.44, cz), (1.36, 0.88, 0.72), 92)
    m.box(V(cx, 0.90, cz), (1.42, 0.06, 0.78), 84 if lit else 44)
    for j in (-0.42, 0.0, 0.42):
        h = 0.24 + 0.06 * ((int(cx * 3 + j * 5)) % 2)
        m.box(V(cx + j, 0.93 + h * 0.5, cz), (0.30, h, 0.44), prod_k)


def _price_tag_sign(m, pos, kind_k, accent_k, topdown_blend=0.0):
    """Glowing impulse price tag mounted on a slender brass post (+$4, +$6, +$15)."""
    sx, sy, sz = pos
    m.rod(V(sx, 0.0, sz), V(sx, sy - 0.15, sz), 0.05, 48, n=8)
    m.ball(V(sx, 0.05, sz), (0.32, 0.04, 0.32), accent_k, n=12, m=6)
    pitch = -0.45 if kind_k == 89 else lerp(-0.18, -0.92, topdown_blend)
    R_tilt = tilt(pitch)
    m.box(V(sx, sy, sz) + R_tilt @ V(0, 0, -0.05), (1.58, 0.78, 0.08), accent_k, 0, R_tilt)
    m.box(V(sx, sy, sz) + R_tilt @ V(0, 0, 0.02), (1.44, 0.64, 0.10), kind_k, 0, R_tilt)


def _growing_receipt_easel(m, t):
    """Story-native Hero payoff prop: Giant thermal paper receipt scroll that unrolls from $5 -> $25 (+38%)!"""
    rx, rz = 4.05, 2.75
    # Warm oak easel frame + brass header bar
    m.box(V(rx - 0.72, 2.05, rz - 0.08), (0.12, 4.10, 0.16), 92)
    m.box(V(rx + 0.72, 2.05, rz - 0.08), (0.12, 4.10, 0.16), 92)
    m.box(V(rx, 4.05, rz - 0.04), (1.62, 0.18, 0.24), 48)
    m.box(V(rx, 0.14, rz), (1.58, 0.28, 0.36), 92)

    # Receipt length unrolls downward as basket size surges during Shot 4!
    if t < 24.0:
        r_prog = 0.22
    elif t < 46.8:
        r_prog = lerp(0.22, 0.48, ease(24.0, 45.0, t))
    else:
        r_prog = lerp(0.48, 1.0, ease(46.9, 51.4, t))

    rec_h = lerp(0.95, 3.55, r_prog)
    top_y = 3.92
    # White thermal paper sheet (k=93) with dark ink lines
    m.box(V(rx, top_y - rec_h * 0.5, rz + 0.04), (1.30, rec_h, 0.08), 93)
    # Bottom rolled paper cylinder
    m.rod(V(rx - 0.68, top_y - rec_h, rz + 0.08), V(rx + 0.68, top_y - rec_h, rz + 0.08), 0.11, 93, n=10)
    # Glowing emerald TOTAL band (+38% / $25) stamped near the bottom when surging, crimson when small
    total_k = 82 if r_prog < 0.32 else (80 if r_prog > 0.65 else 84)
    m.box(V(rx, top_y - rec_h + 0.32, rz + 0.09), (1.16, 0.32, 0.06), total_k)
    # Crisp printed item highlight bars (representing +$4 snacks, +$6 bakery, +$15 drinks!)
    if r_prog > 0.45:
        m.box(V(rx - 0.24, top_y - 0.72, rz + 0.09), (0.62, 0.14, 0.05), 84)
    if r_prog > 0.62:
        m.box(V(rx - 0.20, top_y - 1.32, rz + 0.09), (0.70, 0.14, 0.05), 87)
    if r_prog > 0.78:
        m.box(V(rx - 0.16, top_y - 1.98, rz + 0.09), (0.78, 0.14, 0.05), 88)


def _hero_store_layout(m, t):
    """12-aisle Hero Neighborhood Market + back-wall Milk Cooler + growing paper receipt easel."""
    lit_snacks = ease(26.5, 29.0, t) > 0.2 or t >= 37.0
    # Row A (z=+1.9): Snacks
    for x in (-4.1, -2.05, 0.0, 2.05):
        _aisle_gondola(m, x, 1.9, 84 if lit_snacks else 87, lit=lit_snacks)
    # Row B (z=-1.5): Bakery
    for x in (-3.3, -1.25, 0.8, 2.85):
        _aisle_gondola(m, x, -1.5, 86, lit=lit_snacks)
    # Row C (z=-4.9): Sweet Drinks & Treats
    for x in (-4.1, -2.2, -0.3, 1.6):
        _aisle_gondola(m, x, -4.9, 88 if int(abs(x * 2)) % 2 == 0 else 87, lit=lit_snacks)

    # Back-Wall Milk Cooler in farthest back-right corner (x=+3.4, z=-5.55)
    _milk_cooler(m, V(3.4, 0.0, -5.55), scale=0.95, glowing=True)
    # Striped forest-green & cream market awning above back dairy cooler
    m.box(V(3.4, 2.95, -5.05), (2.75, 0.16, 1.15), 90, 0, tilt(0.32))
    # Crisp wide "BACK-WALL MILK" banner (k=37 rotated rot(pi/2) reads along +Z)
    m.box(V(3.4, 2.48, -5.28), (0.12, 0.42, 2.45), 37, 0, rot(pi / 2))

    # Three glowing price tags along the meandering footpath
    td = ease(36.8, 38.2, t) * (1.0 - ease(46.2, 47.4, t))
    _price_tag_sign(m, V(-1.2, 1.85, 3.05), 89, 84, topdown_blend=td)
    _price_tag_sign(m, V(-0.6, 1.75 + 0.35 * td, 0.05), 50, 87, topdown_blend=td)
    _price_tag_sign(m, V( 0.2, 1.75 + 0.35 * td,-3.35), 51, 80, topdown_blend=td)

    # Giant growing paper receipt easel (replaces old OLED bar tower!)
    _growing_receipt_easel(m, t)


def _rival_quickmart(m, t):
    """Zone 2 (x=+7.8..+14.5): Red-Brick Rival QuickMart with crimson awning & stubby red receipt."""
    # Front-door Milk Cooler right beside concrete entrance
    _milk_cooler(m, V(9.6, 0.0, 1.2), scale=0.98, glowing=True)
    # Crimson & cream striped shop awning above the cooler
    m.box(V(10.8, 3.05, -0.15), (5.4, 0.18, 1.45), 91, 0, tilt(0.34))

    # Wooden checkout counter + tiny stubby red-stamped receipt (contrasts with Hero's giant $25 scroll!)
    cx, cz = 12.25, 0.45
    m.box(V(cx, 0.56, cz), (1.75, 1.12, 0.78), 92)
    m.box(V(cx, 1.15, cz), (1.84, 0.08, 0.86), 31)
    # Stubby receipt easel hanging on brick wall
    gx, gz = 12.35, -1.65
    m.box(V(gx, 2.55, gz), (1.28, 0.14, 0.18), 48)
    struggle = ease(32.5, 36.2, t)
    stub_h = lerp(1.05, 0.45, struggle)
    m.box(V(gx, 2.45 - stub_h * 0.5, gz + 0.06), (1.05, stub_h, 0.08), 93)
    m.box(V(gx, 2.45 - stub_h + 0.18, gz + 0.11), (0.90, 0.24, 0.05), 82)


def world(m):
    # Continuous ground slab spanning Hero terrazzo, Asphalt Crosswalk Street, Rival concrete, and outdoor yard
    m.box(V(4.0, -0.15, 3.0), (40.0, 0.30, 38.0), 31)

    # Hero Market architecture: warm cream plaster back wall + honey cedar wainscot + sunlit low sky opening!
    m.box(V(-0.6, 0.85, -6.35), (11.2, 1.70, 0.30), 92)      # wood wainscot base
    m.box(V(-0.6, 2.35, -6.35), (11.2, 1.40, 0.28), 45)      # cream plaster mid-wall
    # Wooden window mullions across upper back wall (framing sky & outdoor pines!)
    for wx in (-5.6, -2.8, 0.0, 2.8, 4.8):
        m.box(V(wx, 3.65, -6.35), (0.24, 1.40, 0.30), 92)
    m.box(V(-0.6, 4.30, -6.35), (11.2, 0.26, 0.34), 92)      # warm timber header beam
    # Left cedar wood plank wall
    m.box(V(-6.1, 1.55, -0.4), (0.28, 3.10, 12.2), 92)
    # Charming wooden produce crates stacked near the left front entry
    m.box(V(-5.35, 0.35, 3.2), (0.85, 0.70, 0.75), 92)
    m.ball(V(-5.35, 0.82, 3.1), (0.20, 0.16, 0.20), 86, n=10, m=8)
    m.ball(V(-5.15, 0.82, 3.35), (0.18, 0.15, 0.18), 87, n=10, m=8)

    # Outdoor pine trees visible beyond the back windows & along the street horizon
    for tx, tz, h in [(-4.2, -9.2, 6.2), (-0.8, -10.5, 7.0), (2.5, -9.0, 5.8), (6.3, -10.0, 6.6)]:
        pine(m, V(tx, 0.0, tz), h, phase=tx)

    # Classic street lamp post on the curb between Hero Market & the asphalt street
    m.rod(V(4.95, 0.0, 5.05), V(4.95, 3.45, 5.05), 0.06, 65, n=8)
    m.ball(V(4.95, 3.55, 5.05), (0.20, 0.24, 0.20), 84, n=10, m=8)

    # Rival Red-Brick QuickMart facade (k=38 real brick masonry!)
    m.box(V(11.3, 2.25, -2.05), (7.2, 4.50, 0.34), 38)
    m.box(V(11.3, 4.58, -2.02), (7.4, 0.24, 0.42), 31)
    # Side brick return wall along x = 7.9 (no glass divider!)
    m.box(V(7.95, 1.55, -0.6), (0.28, 3.10, 3.2), 38)


def animate(m, t):
    _hero_store_layout(m, t)
    _rival_quickmart(m, t)
    m.uniforms["flash"] = 0.0

    if t < 16.65:
        rip = ease(0.2, 5.4, t)
        cooler_x = lerp(-3.35, -0.95, rip)
        cooler_z = lerp(4.15, 2.75, rip)
        if t < 11.8:
            _milk_cooler(m, V(cooler_x, 0.0, cooler_z), scale=0.78, glowing=True)

        push_act = gesture(t, 0.0, 6.2)
        pose(
            m, t, owner, V(-4.25, 0, 4.35), yaw=0.75,
            turn=0.14 * sin(t * 2.0),
            nod=-0.10 * push_act + 0.06 * sin(t * 2.6),
            lean=0.14 * push_act,
            hands=[
                V(-3.78 + 0.25 * push_act, 1.48, 4.22),
                V(-3.55 + 0.30 * push_act, 1.56 + 0.14 * sin(t * 4.5) * push_act, 3.95),
            ],
            id="owner_s1", expression=_blink(t, "determined"),
        )

        rant = gesture(t, 11.8, 16.3)
        h_sh, H_sh = pose(
            m, t, shopper, V(-2.45, 0, 5.05), yaw=-0.52,
            turn=-0.18 * sin(t * 3.4) * rant,
            nod=0.16 * sin(t * 6.0) * rant,
            lean=-0.08 * gesture(t, 0.5, 4.5),
            hands=[
                V(-2.88, 1.48 + 0.38 * abs(sin(t * 4.8)) * rant, 4.88),
                V(-2.02, 1.52 + 0.35 * gesture(t, 0.6, 5.5) + 0.30 * rant, 4.85),
            ],
            id="shopper_s1", expression=_blink(t, "surprised"),
        )
        _sweat_drops(m, h_sh, H_sh, t, rant * 0.7)

    elif t < 37.00:
        struggle = ease(32.5, 36.2, t)
        h_riv, H_riv = pose(
            m, t, rival, V(11.15, 0, 1.85), yaw=-0.25,
            turn=0.14 * sin(t * 2.1),
            nod=-0.14 * struggle + 0.08 * sin(t * 3.0) * (1.0 - struggle),
            hands=[
                V(10.70, 1.52 + 0.25 * gesture(t, 17.0, 22.8), 1.98),
                V(11.58, 1.48 + 0.22 * struggle * abs(sin(t * 5.0)), 1.95),
            ],
            id="rival_s2", expression=_blink(t, "surprised" if t > 32.8 else "smile"),
        )
        _sweat_drops(m, h_riv, H_riv, t, struggle)

        walk_t = max(0.0, t - 16.65)
        if t < 24.4:
            walk(
                m, walk_t, buyer, V(9.6, 0, 4.2), yaw=-pi,
                stride=0.38, cadence=1.55, wave=0.0,
                id="buyer_s2", expression=_blink(t, "neutral"),
            )
            if 18.8 < t < 24.4:
                _milk_carton(m, V(9.92, 1.38, 4.2 - 0.38 * 1.55 * walk_t * 0.5), scale=0.85)
        else:
            pose(
                m, t, buyer, V(9.05, 0, 3.85), yaw=0.35,
                turn=0.08 * sin(t * 1.8),
                id="buyer_idle_s2", expression=_blink(t, "neutral"),
            )

        pose(
            m, t, owner, V(1.65, 0, 3.35), yaw=0.22,
            turn=0.14 * sin(t * 2.0),
            nod=0.08 * gesture(t, 24.8, 31.8),
            hands=[
                V(1.22, 1.48 + 0.24 * gesture(t, 25.0, 31.5), 3.22),
                V(2.08, 1.52 + 0.26 * gesture(t, 26.5, 31.5), 3.20),
            ],
            id="owner_s2", expression=_blink(t, "smile"),
        )

    elif t < 46.80:
        pose(
            m, t, owner, V(3.4, 0, -4.15), yaw=-0.4,
            turn=0.12 * sin(t * 2.0),
            hands=[V(3.0, 1.52, -4.05), V(3.8, 1.58, -4.05)],
            id="owner_s3", expression=_blink(t, "smile"),
        )
        walk_s3 = t - 37.0
        walk(
            m, walk_s3, shopper, V(-4.2, 0, 3.65), yaw=pi / 2,
            stride=0.42, cadence=1.18, wave=0.0,
            id="shopper_s3", expression=_blink(t, "smile"),
        )
        sx = -4.2 + 0.42 * 1.18 * walk_s3 * 0.5
        m.box(V(sx + 0.38, 1.18, 3.85), (0.48, 0.34, 0.36), 84)
        if t > 40.8:
            m.box(V(sx + 0.38, 1.42, 3.85), (0.20, 0.20, 0.20), 87)
        if t > 42.0:
            m.box(V(sx + 0.50, 1.42, 3.82), (0.18, 0.24, 0.18), 86)

    else:
        cheer = ease(47.2, 51.2, t)
        pose(
            m, t, owner, V(1.95, 0, 3.55), yaw=0.35,
            turn=0.10 * sin(t * 1.8),
            nod=0.10 * cheer,
            hands=[
                V(1.55, 1.50, 3.45),
                V(2.38, 1.72 + 0.26 * cheer, 3.42),
            ],
            id="owner_s4", expression=_blink(t, "smile"),
        )
        pose(
            m, t, shopper, V(3.05, 0, 4.15), yaw=-0.38,
            turn=0.08 * sin(t * 2.2),
            nod=0.12 * sin(t * 4.0) * cheer,
            hands=[
                V(2.66, 1.42, 4.00),
                V(3.44, 1.46 + 0.18 * cheer, 3.98),
            ],
            id="shopper_s4", expression=_blink(t, "smile"),
        )
        # Overflowing woven shopping basket filled with milk, bakery, snacks & drinks
        bx, bz = 3.05, 3.65
        m.box(V(bx, 1.24, bz), (0.76, 0.42, 0.48), 92)
        _milk_carton(m, V(bx - 0.18, 1.58, bz), scale=0.82)
        m.box(V(bx + 0.14, 1.56, bz - 0.06), (0.24, 0.28, 0.22), 87)
        m.box(V(bx + 0.08, 1.58, bz + 0.12), (0.26, 0.22, 0.20), 86)
        m.box(V(bx + 0.24, 1.62, bz + 0.02), (0.16, 0.34, 0.16), 88)


shot1 = Shot(
    "front_ripout",
    0.0,
    [
        (-1.8, (-3.1, 2.75, 11.4), (-2.9, 1.85, 3.2), 58, -0.8),
        (3.8, (-2.6, 3.15, 12.2), (-2.4, 1.95, 2.8), 58, 0.4),
        (8.6, (-1.9, 5.45, 14.4), (-1.7, 1.40, 1.2), 60, 0.9),
        (13.2, (-2.6, 2.90, 12.0), (-2.7, 1.85, 3.4), 58, -0.5),
        (18.0, (-2.7, 2.85, 11.8), (-2.8, 1.85, 3.4), 58, -0.8),
    ],
    light="noon",
    shadow=((-1, 1, 1), 22),
    sd=0.48,
    rim=1.24,
)

shot2 = Shot(
    "rival_vs_back",
    16.65,
    [
        (15.2, (10.5, 2.95, 11.8), (10.6, 1.95, 1.2), 58, -0.8),
        (20.0, (10.7, 2.90, 11.6), (10.7, 1.95, 1.2), 58, 0.6),
        (23.5, (10.7, 2.90, 11.6), (10.7, 1.95, 1.2), 58, 0.9),
        (26.2, (1.2, 3.65, 11.8), (1.1, 1.75, -0.8), 59, -0.9),
        (31.2, (0.8, 3.85, 12.0), (0.8, 1.75, -1.2), 59, 0.6),
        (33.8, (10.4, 3.05, 12.8), (10.5, 1.90, 0.9), 59, 1.0),
        (38.4, (10.5, 3.00, 12.6), (10.6, 1.90, 0.9), 59, -0.5),
    ],
    light="noon",
    shadow=((5, 1, 0), 24),
    sd=0.38,
    fast=((23.6, 26.2), (31.4, 33.8)),
    rim=1.24,
)

shot3 = Shot(
    "topdown_plan",
    37.00,
    [
        (35.6, (-0.7, 22.8, 9.2), (-0.7, 0.1, -0.3), 60, -0.7),
        (40.5, (-0.6, 21.8, 8.6), (-0.6, 0.1, -0.4), 60, 0.2),
        (43.8, (-0.3, 20.2, 7.8), (-0.3, 0.1, -0.8), 59, 0.8),
        (48.2, (0.1, 18.6, 7.0), (0.0, 0.1, -1.3), 58, 1.1),
    ],
    light="noon",
    shadow=((-0.5, 0, -1), 22),
    sd=0.48,
    rim=1.24,
)

shot4 = Shot(
    "basket_payoff",
    46.80,
    [
        (45.4, (2.4, 3.05, 11.8), (2.9, 2.15, 2.4), 58, -0.7),
        (50.6, (2.7, 3.10, 11.4), (3.1, 2.20, 2.4), 58, 0.5),
        (55.8, (3.0, 3.00, 11.0), (3.3, 2.25, 2.4), 58, 0.9),
    ],
    light="dawn",
    shadow=((3, 1, 2), 20),
    sd=0.48,
    rim=1.24,
)

CUES = (
    [(0.4, "thump"), (1.8, "click"), (4.4, "wind"), (8.2, "click"), (12.8, "thump")]
    + [(16.7, "pass"), (19.6, "click"), (23.8, "pass"), (26.2, "chime"), (28.9, "click"), (30.4, "click"), (31.8, "pass"), (34.4, "rumble")]
    + [(37.1, "pass"), (40.8, "chime"), (41.8, "chime"), (42.7, "chime"), (45.7, "click")]
    + [(46.9, "pass"), (48.9, "chime"), (51.2, "chime"), (52.4, "chime")]
)

scene = Scene(
    length=54.40,
    fps=30,
    shots=[shot1, shot2, shot3, shot4],
    world=world,
    animate=animate,
    cast=CAST,
    cues=CUES,
    signs=SIGNS,
    shader=SHADER,
)
