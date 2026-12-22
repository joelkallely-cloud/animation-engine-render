"""One Desk, Forty Bots — full <50s Short with 4 long, wide, sweeping shots.

Shots (aligned to words.json, only 3 cuts across 45s):
  opc_hub      0.00-16.36  Long continuous shot (Beats 1-3): Lin walks in, 40 bots ignite,
                           wide crane-out to 40-desk holographic grid, sweep right to Ex-Boss
                           mocking beside the toaster & printer.
  night_shift 16.36-32.62  Long continuous tracking shot (Beats 4-6): wide boardroom pitch ->
                           glides left across glass partition to Lin's bots + Yiwu->global arc ->
                           sweeps back right as red memos & payroll discs bury the agency.
  chef        32.62-40.34  Wide dolly-orbit across the analogy kitchen (Beat 7): Chef Lin +
                           18 sizzling pans AND two cooks tugging one giant menu in wide view.
  callback    40.34-45.00  Wide dawn orbital crane (Beat 8): 40 golden order cubes stacked behind
                           Lin as she lifts her still-steaming coffee mug.
"""

from math import cos, pi, sin

import numpy as np

from engine.animation import gesture, walk
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, ease, lerp, roll, rot, tilt
from engine.scene import Scene


def _spec(name, style, body, clothes, hair="#1c1624", hat="#1b2640", expression="smile"):
    return CharacterSpec(
        name,
        style,
        skin="#ffd9b3",
        body=body,
        clothes=clothes,
        hair=hair,
        hat=hat,
        ratio=1.06,
        band=(1.01, 1.11),
        expression=expression,
    )


lin = _spec("Lin", "swept", "#1d6f72", "#f4efe6", expression="determined")
boss = _spec("Boss", "plain", "#595e6b", "#d9dfe8", hair="#525663", expression="squint")
zhou = _spec("Zhou", "swept", "#22345c", "#ffffff", hair="#1a1c28", expression="smile")
staff = [
    _spec(f"Staff{i + 1}", style, body, "#e3e8f0", hair=hair, expression="neutral")
    for i, (style, body, hair) in enumerate(
        [
            ("plain", "#344d79", "#241b24"),
            ("curl", "#425b78", "#2d1e26"),
            ("knit", "#2c466b", "#1e1a24"),
            ("swept", "#4f627d", "#33222b"),
        ]
    )
]
CAST = (lin, boss, zhou, *staff)

LIN_X, LIN_Z = -0.3, -0.2
BOSS_X, BOSS_Z = 2.65, -0.05
BOARD_X, BOARD_Z = 10.8, -0.2
STAFF_POS = [(-1.45, -1.35), (1.45, -1.35), (-1.55, 0.8), (1.55, 0.8)]
YIWU_X, YIWU_Z = 2.3, -1.2
GLOBE_POS = V(4.6, 2.95, -1.2)
CHEF_X, CHEF_Z = -11.5, -0.4


def _mug(m, pos, R, steam_t=None):
    """Draw a ceramic coffee mug and emit steam if steam_t is provided."""
    m.shape(pos, [0.11, 0.12, 0.12, 0.09], [0.0, 0.04, 0.22, 0.23], 31, 0, R, n=14)
    m.box(pos + R @ V(0.11, 0.12, 0), (0.06, 0.11, 0.03), 31, 0, R)
    m.ball(pos + R @ V(0, 0.21, 0), (0.09, 0.02, 0.09), 44, 0, R, n=10, m=6)
    if steam_t is not None:
        for j in range(3):
            age = (steam_t * 0.85 + j / 3) % 1.0
            p = pos + V(0.04 * sin(age * 6 + j), 0.24 + 0.55 * age, 0.03 * cos(age * 5))
            m.air.emit(p, 0.055 + 0.06 * age, 0.45 * (1 - age), 2, j * 0.31)


def _frame_box(m, center, w, h, d, k=49, r=0.022):
    """Draw a wireframe holographic desk box out of slim rods."""
    hw, hh, hd = w / 2, h / 2, d / 2
    for sx in (-hw, hw):
        for sz in (-hd, hd):
            m.rod(center + V(sx, -hh, sz), center + V(sx, hh, sz), r, k, n=6)
    for sy in (-hh, hh):
        for sz in (-hd, hd):
            m.rod(center + V(-hw, sy, sz), center + V(hw, sy, sz), r, k, n=6)
        for sx in (-hw, hw):
            m.rod(center + V(sx, sy, -hd), center + V(sx, sy, hd), r, k, n=6)


def _bot_orbs(m, center, t, count, wake, active_k=None, spread=1.0):
    """Draw up to 40 glowing AI agent orbs orbiting Lin's workstation."""
    for i in range(count):
        appear = ease(i * 0.045, i * 0.045 + 0.35, wake)
        if appear < 0.04:
            continue
        ring = i // 10
        idx = i % 10
        ang = idx * (2 * pi / 10) + t * (0.45 + 0.12 * ring) * (1 if ring % 2 == 0 else -1)
        rad = (1.15 + 0.46 * ring) * spread
        y = 1.65 + 0.42 * ring + 0.16 * sin(t * 2.5 + i * 0.7)
        pos = center + V(rad * cos(ang), y, rad * sin(ang) * 0.72)
        if active_k is not None:
            k = active_k[i % len(active_k)]
        else:
            k = 49 if i % 3 else 46
        m.ball(pos, 0.11 * appear, k, i % 2, n=10, m=6)
        m.ball(pos + V(0, 0.13 * appear, 0), 0.035 * appear, 46, n=6, m=4)


def _desk_unit(m, pos):
    """Lin's sleek Hangzhou terminal desk."""
    m.box(pos + V(0, 1.05, 0), (1.9, 0.09, 0.95), 44)
    for sx in (-0.82, 0.82):
        for sz in (-0.38, 0.38):
            m.rod(pos + V(sx, 0, sz), pos + V(sx, 1.02, sz), 0.045, 65)
    m.box(pos + V(0, 1.11, -0.05), (0.62, 0.04, 0.38), 65)
    m.box(pos + V(0, 1.42, -0.26), (0.72, 0.48, 0.04), 65, 0, tilt(-0.14))
    m.box(pos + V(0, 1.42, -0.23), (0.64, 0.40, 0.02), 49, 0, tilt(-0.14))
    m.ball(pos + V(0.72, 1.55, -0.2), 0.11, 46, n=8, m=6)


def _toaster_and_printer(m, pos):
    """Boxy grey printer and chrome-red toaster prop on a side cart for Beat 3."""
    m.box(pos + V(0, 0.52, 0), (1.35, 1.04, 0.72), 44)
    m.box(pos + V(-0.28, 1.24, 0), (0.56, 0.36, 0.42), 31)
    m.box(pos + V(-0.28, 1.44, -0.08), (0.38, 0.18, 0.04), 65)
    m.box(pos + V(-0.28, 1.18, 0.25), (0.36, 0.03, 0.18), 31)
    m.box(pos + V(0.36, 1.19, 0.02), (0.32, 0.26, 0.22), 65)
    for dx in (-0.06, 0.06):
        m.box(pos + V(0.36 + dx, 1.35, 0.02), (0.04, 0.12, 0.15), 47)


def _arc_point(p0, p1, apex_y, u):
    p = lerp(p0, p1, u)
    return V(p[0], p[1] + 4.0 * apex_y * u * (1 - u), p[2])


def world(m):
    # Continuous dark floor and back wall across all three stage zones.
    m.box(V(0, -0.12, 0.5), (42, 0.24, 18), 35)
    m.box(V(0, 4.8, -4.4), (42, 10.0, 0.4), 75)

    # Zone 1 (Center-Left): Lin's Hangzhou OPC workstation & wall signs.
    _desk_unit(m, V(LIN_X, 0, LIN_Z + 0.75))
    _toaster_and_printer(m, V(BOSS_X + 0.95, 0, BOSS_Z + 0.45))
    # k=37 reads UV along local Z, so rotate +90deg around Y to face +Z.
    m.box(V(LIN_X + 0.5, 4.45, -4.08), (0.12, 0.68, 4.8), 37, 0, rot(pi / 2))
    m.box(V(LIN_X - 0.9, 3.60, -4.08), (2.4, 0.56, 0.12), 50)
    m.box(V(LIN_X + 1.9, 3.60, -4.08), (2.4, 0.56, 0.12), 51)

    # Yiwu factory-gate silhouette & global shipping arch.
    gx, gz = YIWU_X, YIWU_Z
    for sx in (-0.75, 0.75):
        m.box(V(gx + sx, 1.3, gz), (0.32, 2.6, 0.5), 38)
    m.box(V(gx, 2.75, gz), (2.1, 0.42, 0.58), 38)
    m.box(V(gx, 3.10, gz), (1.6, 0.26, 0.42), 32)
    m.ball(GLOBE_POS, 0.68, 49, n=18, m=12)
    for k in range(3):
        R = rot(k * 0.9) @ tilt(0.35)
        for j in range(16):
            a = j * 2 * pi / 16
            m.ball(GLOBE_POS + R @ V(0.71 * cos(a), 0, 0.71 * sin(a)), 0.04, 46, n=6, m=4)
    prev = None
    for j in range(15):
        pt = _arc_point(V(gx, 2.35, gz), GLOBE_POS, 1.25, j / 14)
        if prev is not None:
            m.rod(prev, pt, 0.025, 49, n=6)
        prev = pt

    # Glass partition wall between Lin's OPC hub and the 20-person agency.
    px = 6.7
    m.box(V(px, 2.4, 0.0), (0.08, 4.8, 8.5), 49)
    for z in (-3.8, -1.2, 1.4, 4.0):
        m.rod(V(px, 0, z), V(px, 4.8, z), 0.055, 65)

    # Zone 2 (Right): 20-person agency boardroom.
    m.box(V(BOARD_X, 0.02, 0.2), (8.2, 0.06, 8.4), 31)
    m.box(V(BOARD_X, 1.05, BOARD_Z), (4.0, 0.12, 1.8), 44)
    for sx in (-1.7, 1.7):
        m.box(V(BOARD_X + sx, 0.5, BOARD_Z), (0.18, 1.0, 1.2), 65)
    m.box(V(BOARD_X, 3.3, -3.95), (4.6, 2.4, 0.12), 31)
    for i, h in enumerate((0.55, 0.85, 1.15, 1.55)):
        m.box(V(BOARD_X - 1.1 + i * 0.72, 2.4 + h / 2, -3.84), (0.42, h, 0.08), 49 if i < 3 else 46)

    # Zone 3 (Far Left): Analogy kitchen counter (Shot 3).
    m.box(V(CHEF_X, 0.55, CHEF_Z + 1.05), (3.8, 1.1, 1.2), 65)
    m.box(V(CHEF_X, 1.12, CHEF_Z + 1.05), (3.9, 0.08, 1.26), 31)
    for ix in range(6):
        for iz in range(3):
            px_pan = CHEF_X - 1.45 + ix * 0.58
            pz_pan = CHEF_Z + 0.70 + iz * 0.34
            m.shape(V(px_pan, 1.17, pz_pan), [0.16, 0.19, 0.01], [0.0, 0.06, 0.06], 65, n=12)
            m.ball(V(px_pan, 1.19, pz_pan), (0.12, 0.03, 0.12), 46, n=8, m=4)


def _chef_hat(m, head, H):
    """Tall pleated chef toque above Lin's head for Shot 3."""
    base = head + H @ V(0, 0.44, 0)
    m.shape(base, [0.34, 0.36, 0.42, 0.39, 0.01], [0.0, 0.25, 0.58, 0.74, 0.76], 31, 0, H, n=16)


def _pose_boardroom(m, t, panic=0.0):
    """Pose Director Zhou and the 4 agency staffers in the boardroom."""
    for i, (sp, (dx, dz)) in enumerate(zip(staff, STAFF_POS)):
        wave_y = 1.38 + (0.55 * abs(sin(t * 9 + i)) if panic > 0.1 else 0.06 * sin(t * 3 + i))
        pose(
            m,
            t,
            sp,
            V(BOARD_X + dx, 0, BOARD_Z + dz),
            yaw=0.25 * (-1 if dx > 0 else 1),
            turn=0.35 * sin(t * (6 if panic > 0.1 else 1.2) + i),
            nod=0.08 * sin(t * 4 + i),
            hands=[
                V(BOARD_X + dx - 0.36, wave_y, BOARD_Z + dz + 0.25),
                V(BOARD_X + dx + 0.36, wave_y, BOARD_Z + dz + 0.25),
            ],
            id=f"staff{i}",
            expression="surprised" if panic > 0.5 else "smile",
        )
    expr = "surprised" if panic > 0.4 else "smile"
    zhou_hand_r = (
        V(BOARD_X + 0.55, 1.85 + 0.2 * sin(t * 11), BOARD_Z - 1.45)
        if panic > 0.2
        else V(BOARD_X + 0.75, 2.35 + 0.15 * sin(t * 3), BOARD_Z - 2.35)
    )
    pose(
        m,
        t,
        zhou,
        V(BOARD_X, 0, BOARD_Z - 1.95),
        turn=0.18 * sin(t * (5 if panic > 0.2 else 1.3)),
        hands=[V(BOARD_X - 0.45, 1.65, BOARD_Z - 1.55), zhou_hand_r],
        id="zhou",
        expression=expr,
    )


def animate(m, t):
    if t < 16.36:
        # --- Shot 1 (opc_hub, 0..16.36s): Beats 1-3 in ONE continuous sweeping shot ---
        if t < 2.1:
            walk_start = V(LIN_X - 2.1 * 2.0 * 0.40, 0, LIN_Z)
            head, H = walk(m, t, lin, walk_start, yaw=pi / 2, stride=0.40, cadence=2.0, id="lin")
            _mug(m, head + H @ V(-0.46, -0.58, 0.35), H, steam_t=t)
        else:
            tap = gesture(t, 2.25, 2.95)
            look_boss = ease(11.4, 12.6, t)
            head, H = pose(
                m,
                t,
                lin,
                V(LIN_X, 0, LIN_Z),
                yaw=0.0,
                turn=0.12 * sin(t * 2.0) * (1 - look_boss) + 0.45 * look_boss,
                nod=-0.12 * tap,
                hands=[
                    V(LIN_X - 0.44, 1.38, LIN_Z + 0.32),
                    lerp(V(LIN_X + 0.42, 1.32, LIN_Z + 0.28), V(LIN_X + 0.12, 1.18, LIN_Z + 0.65), tap),
                ],
                id="lin",
                expression="smile" if 3.1 < t < 11.4 else "determined",
            )
            _mug(m, V(LIN_X - 0.44, 1.36, LIN_Z + 0.34), rot(0.1), steam_t=t)

        if t > 2.45:
            _bot_orbs(m, V(LIN_X, 0.2, LIN_Z + 0.3), t, 40, t - 2.45)

        # Holographic 40-desk grid blooms during Beat 2 and stays hovering above.
        if t > 5.8:
            grid_on = ease(6.0, 9.6, t)
            for ix in range(4):
                for iy in range(3):
                    u = ease(ix * 0.14 + iy * 0.11, ix * 0.14 + iy * 0.11 + 0.35, grid_on)
                    if u > 0.05:
                        _frame_box(
                            m,
                            V(LIN_X - 2.0 + ix * 1.45, 2.0 + iy * 1.05, -2.55),
                            1.05 * u,
                            0.68 * u,
                            0.65 * u,
                            k=49 if (ix + iy) % 2 == 0 else 46,
                        )

        # Ex-Boss is continuously present at the toaster/printer cart; animates into Beat 3.
        point = gesture(t, 13.6, 15.7)
        boss_laugh = ease(11.6, 12.6, t)
        pose(
            m,
            t,
            boss,
            V(BOSS_X, 0, BOSS_Z),
            yaw=-0.35,
            turn=-0.15 + 0.22 * sin(t * 2.8) * boss_laugh,
            nod=0.14 * sin(t * 6.0) * boss_laugh,
            hands=[
                V(BOSS_X - 0.38, 1.42, BOSS_Z + 0.32),
                lerp(
                    V(BOSS_X + 0.38, 1.40, BOSS_Z + 0.32),
                    V(BOSS_X + 0.88, 1.46, BOSS_Z + 0.32),
                    point,
                ),
            ],
            id="boss",
            expression="squint",
        )

    elif t < 32.62:
        # --- Shot 2 (night_shift, 16.36..32.62s): Beats 4-6 ONE continuous sweep across the glass ---
        # Lin & her 40 bots + Yiwu parcels are active continuously on the left side.
        pose(
            m,
            t,
            lin,
            V(LIN_X, 0, LIN_Z),
            turn=0.28 * ease(24.0, 26.2, t),
            hands=[V(LIN_X - 0.42, 1.38, LIN_Z + 0.35), V(LIN_X + 0.48, 1.52 + 0.08 * sin(t * 4), LIN_Z + 0.42)],
            id="lin",
            expression="determined",
        )
        palette_seq = [49]
        if t > 23.4:
            palette_seq.append(46)
        if t > 24.1:
            palette_seq.append(32)
        _bot_orbs(m, V(LIN_X, 0.2, LIN_Z + 0.3), t, 40, max(0.0, t - 20.5), active_k=palette_seq, spread=1.08)

        if t > 23.6:
            for p_idx in range(10):
                phase = ((t - 23.6) * 0.68 - p_idx * 0.13) % 1.0
                if (t - 23.6) * 0.68 >= p_idx * 0.13:
                    p_pos = _arc_point(V(YIWU_X, 2.35, YIWU_Z), GLOBE_POS, 1.25, phase)
                    m.box(
                        p_pos,
                        (0.32, 0.26, 0.32),
                        46 if p_idx % 2 == 0 else 44,
                        p_idx % 2,
                        rot(phase * 4 + p_idx),
                    )

        # Boardroom (Zhou + 4 staff) continuously live on the right; memos rain in Beat 6.
        buried = ease(28.2, 31.8, t)
        _pose_boardroom(m, t, panic=buried)
        if t > 27.6:
            for j in range(28):
                drop = ease(27.9 + j * 0.11, 28.45 + j * 0.11, t)
                if drop <= 0.01:
                    continue
                bx = BOARD_X + (j % 7 - 3) * 0.54 + 0.09 * sin(j * 2.1)
                bz = BOARD_Z + ((j // 7) - 1.5) * 0.45
                by = lerp(4.8, 1.18 + (j // 7) * 0.14, drop)
                m.box(V(bx, by, bz), (0.48, 0.08, 0.34), 32, j % 2, roll(0.15 * sin(j)))
            for k in range(14):
                drop = ease(29.6 + k * 0.12, 30.05 + k * 0.12, t)
                if drop > 0.02:
                    cx = BOARD_X + (k % 5 - 2) * 0.58
                    cy = lerp(4.9, 1.25 + (k // 5) * 0.12, drop)
                    m.ball(V(cx, cy, BOARD_Z + 0.45), (0.22, 0.05, 0.22), 48, n=10, m=5)

    elif t < 40.34:
        # --- Shot 3 (chef, 32.62..40.34s): Wide sweeping kitchen analogy ---
        stir = sin(t * 6.0)
        head, H = pose(
            m,
            t,
            lin,
            V(CHEF_X, 0, CHEF_Z),
            turn=0.18 * stir,
            hands=[
                V(CHEF_X - 0.55 + 0.15 * stir, 1.45, CHEF_Z + 0.65),
                V(CHEF_X + 0.55 + 0.15 * cos(t * 6.0), 1.45, CHEF_Z + 0.65),
            ],
            id="lin",
            expression="smile",
        )
        _chef_hat(m, head, H)
        for ix in range(6):
            age = (t * 1.4 + ix * 0.23) % 1.0
            m.air.emit(
                V(CHEF_X - 1.45 + ix * 0.58, 1.28 + age * 0.9, CHEF_Z + 0.85),
                0.08 + 0.09 * age,
                0.5 * (1 - age),
                2,
                ix * 0.17,
            )
        tug = 0.22 * sin(t * 8.0)
        menu_c = V(CHEF_X + 3.4 + tug, 1.65, CHEF_Z + 0.5)
        m.box(menu_c, (1.35, 0.95, 0.07), 31, 0, roll(0.08 * sin(t * 7.0)))
        for idx, (sp, dx, yaw_s) in enumerate([(zhou, -0.95, 1.2), (staff[0], 0.95, -1.2)]):
            side_sign = -1 if dx < 0 else 1
            pose(
                m,
                t,
                sp,
                V(CHEF_X + 3.4 + dx, 0, CHEF_Z + 0.45),
                yaw=yaw_s,
                lean=0.14 * sin(t * 8.0) * side_sign,
                hands=[menu_c + V(0.3 * side_sign, -0.1, 0.1), menu_c + V(0.3 * side_sign, 0.2, 0.1)],
                id=f"tug{idx}",
                expression="surprised",
            )

    else:
        # --- Shot 4 (callback, 40.34..45.00s): Wide dawn orbital crane + 40 golden cubes ---
        lift = ease(41.2, 43.3, t)
        pose(
            m,
            t,
            lin,
            V(LIN_X, 0, LIN_Z),
            turn=0.08 * sin(t * 1.5),
            nod=0.05 * lift,
            hands=[
                lerp(V(LIN_X - 0.44, 1.38, LIN_Z + 0.34), V(LIN_X - 0.32, 1.72, LIN_Z + 0.48), lift),
                V(LIN_X + 0.46, 1.44, LIN_Z + 0.35),
            ],
            id="lin",
            expression="smile",
        )
        mug_p = lerp(V(LIN_X - 0.44, 1.36, LIN_Z + 0.36), V(LIN_X - 0.32, 1.70, LIN_Z + 0.50), lift)
        _mug(m, mug_p, rot(0.1), steam_t=t)
        for i in range(40):
            col_i = i % 8
            row_i = i // 8
            u = ease(40.4 + i * 0.03, 40.7 + i * 0.03, t)
            if u > 0.02:
                m.box(
                    V(LIN_X - 1.9 + col_i * 0.54, 0.24 + row_i * 0.46, -2.35),
                    (0.42 * u, 0.38 * u, 0.42 * u),
                    46 if (col_i + row_i) % 2 == 0 else 48,
                )


def _shot(name, start, keys, light="dusk", shadow_center=(0, 0, -0.5), shadow_scale=16, rim=1.15, sd=0.45):
    return Shot(name, start, keys, light=light, shadow=(shadow_center, shadow_scale), sd=sd, rim=rim)


scene = Scene(
    length=45.0,
    fps=30,
    signs=("HANGZHOU OPC", "1 FOUNDER", "40 BOTS"),
    shots=[
        _shot(
            "opc_hub",
            0.0,
            [
                (0.0, (-1.8, 2.4, 8.2), (-0.8, 1.9, -0.2), 58, -1.2),
                (2.8, (-0.8, 2.55, 7.6), (-0.2, 1.95, -0.3), 56, 0.5),
                (6.0, (0.3, 3.25, 10.6), (0.0, 2.25, -1.1), 58, 1.4),
                (10.8, (2.2, 3.85, 12.6), (0.4, 2.45, -1.7), 60, 0.8),
                (13.2, (2.2, 2.55, 9.4), (1.55, 1.88, -0.1), 58, -0.8),
                (16.36, (1.9, 2.45, 8.8), (1.5, 1.85, -0.05), 57, 0.0),
            ],
            light="dusk",
            shadow_center=(1.0, 0, -0.5),
            shadow_scale=18,
            sd=0.52,
        ),
        _shot(
            "night_shift",
            16.36,
            [
                (16.36, (9.4, 2.8, 9.8), (10.7, 2.05, -0.8), 58, 1.0),
                (20.6, (11.8, 2.75, 9.4), (10.6, 2.05, -0.9), 58, -1.2),
                (22.4, (4.2, 3.0, 11.4), (1.4, 2.1, -0.8), 58, -2.0),
                (25.2, (1.2, 2.95, 12.2), (1.9, 2.15, -0.9), 60, 0.0),
                (27.6, (3.2, 3.1, 12.8), (2.5, 2.2, -1.0), 60, 1.6),
                (29.6, (9.2, 2.9, 10.6), (10.7, 2.0, -0.8), 58, 1.2),
                (32.62, (11.4, 2.55, 8.8), (10.8, 1.95, -0.8), 56, -0.6),
            ],
            light="dusk",
            shadow_center=(5.5, 0, -0.8),
            shadow_scale=20,
            rim=1.25,
            sd=0.55,
        ),
        _shot(
            "chef",
            32.62,
            [
                (32.62, (CHEF_X - 1.2, 2.75, 8.8), (CHEF_X + 0.3, 1.9, 0.2), 58, -1.2),
                (36.5, (CHEF_X + 1.6, 3.15, 10.2), (CHEF_X + 1.6, 1.95, 0.2), 58, 0.0),
                (40.34, (CHEF_X + 4.0, 2.65, 8.6), (CHEF_X + 3.1, 1.85, 0.3), 56, 1.2),
            ],
            light="noon",
            shadow_center=(CHEF_X + 1.6, 0, 0),
            sd=0.50,
        ),
        _shot(
            "callback",
            40.34,
            [
                (40.34, (-2.1, 2.75, 9.2), (-0.3, 2.05, -0.9), 58, -1.4),
                (42.65, (-0.3, 2.35, 8.0), (-0.3, 2.0, -0.75), 56, 0.0),
                (45.0, (1.4, 2.55, 7.6), (-0.3, 1.95, -0.6), 54, 1.2),
            ],
            light="dawn",
            sd=0.22,
        ),
    ],
    world=world,
    animate=animate,
    cast=CAST,
    cues=[
        (2.53, "click"),
        (3.04, "chime"),
        (6.0, "pass"),
        (14.71, "click"),
        (16.36, "chime"),
        (21.41, "rumble"),
        (23.02, "click"),
        (23.50, "click"),
        (24.14, "chime"),
        (25.07, "pass"),
        (28.45, "thump"),
        (30.51, "thump"),
        (32.62, "click"),
        (40.34, "chime"),
    ],
)
