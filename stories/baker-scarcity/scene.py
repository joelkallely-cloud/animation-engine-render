"""The Baker Who Threw Half His Flour in the Trash Every Morning (50.8s Short).

Shots (4 long continuous sweeping shots, 3 cuts total):
  noon_dump         0.00-15.45  Beats 1-3: Baker dumps golden loaves into trash with flour cloud ->
                                pulls wide to Hero Bakery Shelf + Analytics Wall -> Accountant scoffs.
  rival_vs_scarcity 15.45-35.35 Beats 4-6: Lateral pendulum across glass wall: Rival piles 50% OFF trays
                                high for bargain crowd -> sweeps back to Hero Shelf emptying out +
                                shopper exiting empty-handed -> sweeps right as Rival mountain rots into red waste.
  analogy_crossover 35.35-45.55 Beat 7: Scarcity Analogy Corner (spotlighted Craft Stage vs Bargain Bin) ->
                                sweeps right onto Analytics Wall as Crowd Queue Bar grows tall & green Profit
                                Line crosses decisively above plunging red Waste Line.
  dawn_queue        45.55-50.80 Beat 8: Warm dawn 8 AM queue outside Hero Bakery: 5 shoppers lined up beside
                                full queue bar and elevated green Profit Line while Baker holds golden loaf.
"""

from math import cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture, walk
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, ease, eye3, lerp, roll, rot, tilt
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


baker = _spec("Baker", "baker", "#8d5b4c", "#fff8eb", hair="#3b261d", hat="#fffaf0", expression="determined")
accountant = _spec("Accountant", "flat", "#364156", "#e8edf2", hair="#4a403a", hat="#2b3445", expression="surprised")
rival = _spec("Rival", "bowler", "#9e2a2b", "#fff3e0", hair="#2a1d1f", hat="#540b0e", expression="smile")
shopper = _spec("Shopper", "knit", "#2a6f97", "#fdf0d5", hair="#2f243a", hat="#e07a5f", expression="neutral")
CAST = (baker, accountant, rival, shopper)

SIGNS = ("ARTISAN", "PROFIT x2", "50% OFF")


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


def _loaf(m, pos, scale=1.0, k=85, R=eye3):
    """Draw a plump artisan bread loaf."""
    m.ball(pos, (0.24 * scale, 0.13 * scale, 0.15 * scale), k, R=R, n=12, m=8)


def _hero_shelf_and_counter(m, t):
    """Hero Bakery Animated Display Shelf (x=-2.65, z=-1.55) + Baker Counter (x=-2.15, z=+0.45)."""
    sx, sz = -2.65, -1.55
    # Warm wooden 3-tier bakery display rack (shelves at y=2.05, 2.85, 3.65 above caption band).
    m.box(V(sx, 2.25, sz - 0.24), (2.35, 3.90, 0.12), 44)
    for px in (-1.12, 1.12):
        m.box(V(sx + px, 2.25, sz + 0.02), (0.12, 3.90, 0.56), 44)
    for sy in (2.05, 2.85, 3.65):
        m.box(V(sx, sy, sz + 0.04), (2.22, 0.09, 0.54), 44)
    # "ARTISAN" sign (k=37 rotated rot(pi/2) so text reads along +Z).
    m.box(V(sx, 4.65, sz + 0.06), (0.14, 0.56, 2.45), 37, 0, rot(pi / 2))

    # Animated shelf emptying out: 12 loaves initially, empties sequentially to 0 across 22.8..28.6s!
    if t < 22.8:
        loaves_left = 12
    elif t < 35.5:
        frac_empty = ease(23.0, 28.6, t)
        loaves_left = max(0, int(round(lerp(12, 0, frac_empty))))
    else:
        loaves_left = max(1, int(round(lerp(4, 1, ease(45.5, 49.5, t)))))

    idx = 0
    for sy in (3.65, 2.85, 2.05):
        for col_i in range(4):
            lx = sx - 0.72 + col_i * 0.48
            ly = sy + 0.16
            lz = sz + 0.08
            if idx < loaves_left:
                _loaf(m, V(lx, ly, lz), scale=0.82, k=85, R=rot(0.18 * (col_i - 1.5)))
            else:
                m.box(V(lx, sy + 0.06, lz), (0.28, 0.03, 0.18), 83)
            idx += 1

    # "SOLD OUT" glowing emerald badge pops onto the top shelf once emptied (t > 26.5s).
    sold_badge = ease(26.2, 27.0, t) if t < 36.0 else 1.0 if t > 46.5 else 0.0
    if sold_badge > 0.05:
        m.box(V(sx, 3.92, sz + 0.28), (1.35 * sold_badge, 0.34 * sold_badge, 0.08), 80)

    # Hero Bakery wooden front counter (x=-2.15, z=+0.45) + flour sack.
    m.box(V(-2.15, 0.52, 0.45), (1.95, 1.04, 0.78), 44)
    m.box(V(-2.15, 1.06, 0.45), (2.06, 0.08, 0.86), 31)
    m.ball(V(-2.85, 1.28, 0.45), (0.24, 0.22, 0.20), 31, n=10, m=8)


def _trash_bin_dump(m, t):
    """Beat 1-3 (t < 15.5s): Open Trash Bin at (-0.65, 0, 0.55) with golden loaves arcing in + flour puff."""
    bx, bz = -0.65, 0.55
    m.box(V(bx, 0.55, bz), (0.86, 1.10, 0.86), 65)
    m.box(V(bx, 1.11, bz), (0.94, 0.08, 0.94), 82)
    m.box(V(bx, 1.06, bz), (0.72, 0.10, 0.72), 83)

    if t < 6.4:
        for j in range(6):
            age = (t * 1.15 + j * 0.166) % 1.0
            px = lerp(-1.35, bx + 0.08 * sin(j * 2.1), age)
            py = 1.65 + 0.65 * sin(age * pi) - 0.65 * age**2
            pz = bz + 0.10 * cos(j * 1.7)
            _loaf(m, V(px, py, pz), scale=0.76, k=85, R=rot(age * 4.5 + j) @ tilt(age * 3.0))
        m.air.powder(V(bx - 0.25, 1.45, bz), (t * 0.45) % 0.99, size=1.05)
        for p_i in range(4):
            a_p = (t * 1.2 + p_i * 0.25) % 1.0
            m.air.emit(
                V(bx - 0.15 + 0.25 * sin(p_i * 2.0), 1.35 + 0.95 * a_p, bz + 0.1),
                0.22 + 0.28 * a_p,
                0.42 * (1.0 - a_p),
                1,
                0.15 * p_i,
            )


def _analytics_wall(m, t):
    """Giant Hero Bakery Analytics Wall (x=+1.75, z=-2.35): Crowd Queue Bar + Profit/Waste Crossing Chart."""
    wx, wz = 1.75, -2.35
    m.box(V(wx, 3.55, wz), (4.65, 3.15, 0.16), 45)
    m.box(V(wx, 5.15, wz + 0.05), (4.75, 0.12, 0.22), 65)
    m.box(V(wx, 1.95, wz + 0.05), (4.75, 0.12, 0.22), 65)
    m.box(V(wx - 2.32, 3.55, wz + 0.05), (0.12, 3.25, 0.22), 65)
    m.box(V(wx + 2.32, 3.55, wz + 0.05), (0.12, 3.25, 0.22), 65)
    m.box(V(wx, 5.55, wz + 0.04), (2.40, 0.56, 0.16), 50)

    # 1. CROWD QUEUE BAR (left column of wall, x = -0.05): grows longer from 1 bar -> 10 bars!
    qx = wx - 1.80
    if t < 24.0:
        q_prog = 0.12
    elif t < 39.5:
        q_prog = lerp(0.12, 0.28, ease(24.0, 39.5, t))
    else:
        q_prog = lerp(0.28, 1.0, ease(39.6, 46.8, t))

    lit_bars = max(1, int(round(q_prog * 10)))
    m.box(V(qx, 3.50, wz + 0.10), (0.64, 2.55, 0.06), 35)
    for b in range(10):
        by = 2.38 + b * 0.24
        lit = b < lit_bars
        k_seg = (84 if b >= 7 else 81) if lit else 83
        m.box(V(qx, by, wz + 0.16), (0.50, 0.17, 0.10), k_seg)

    # 2. PROFIT LINE vs. WASTE LINE (x = +0.65..+3.75, y = 2.25..4.85).
    if t < 15.5:
        prog = lerp(0.28, 0.42, ease(0.0, 10.5, t))
    elif t < 39.5:
        prog = lerp(0.42, 0.56, ease(22.8, 29.4, t))
    else:
        prog = lerp(0.56, 1.0, ease(39.6, 45.3, t))

    xs = np.linspace(wx - 1.10, wx + 1.95, 9)
    waste_ys = [4.42, 4.48, 4.45, 4.38, 4.22, 3.72, 3.15, 2.68, 2.48]
    profit_ys = [2.54, 2.48, 2.52, 2.60, 2.78, 3.55, 4.25, 4.55, 4.68]

    n_vis = max(2, int(round(prog * 8)) + 1)
    chart_z = wz + 0.18
    for i in range(n_vis - 1):
        p0_w = V(xs[i], waste_ys[i], chart_z)
        p1_w = V(xs[i + 1], waste_ys[i + 1], chart_z)
        p0_p = V(xs[i], profit_ys[i], chart_z + 0.04)
        p1_p = V(xs[i + 1], profit_ys[i + 1], chart_z + 0.04)
        m.rod(p0_w, p1_w, 0.068, 82, n=8)
        m.rod(p0_p, p1_p, 0.078, 80, n=8)

    tip_i = min(8, n_vis - 1)
    m.ball(V(xs[tip_i], waste_ys[tip_i], chart_z), 0.14, 82, n=10, m=8)
    m.ball(V(xs[tip_i], profit_ys[tip_i], chart_z + 0.04), 0.17, 80, n=10, m=8)
    if prog > 0.72:
        pulse = 0.85 + 0.25 * sin(t * 9.0)
        m.ball(V(lerp(xs[5], xs[6], 0.35), 3.58, chart_z + 0.06), 0.20 * pulse, 84, n=10, m=8)


def _rival_bakery(m, t):
    """Zone 3 (x=+12.0): Rival Discount Bakery ('50% OFF'), towering cheap trays & visible rotting waste pile."""
    rx, rz = 12.0, -1.65
    # "50% OFF" sign (k=51) above racks.
    m.box(V(rx, 5.25, rz - 0.35), (2.75, 0.64, 0.18), 51)
    # Tall 4-tier discount display rack.
    m.box(V(rx - 0.35, 2.55, rz - 0.25), (3.10, 4.30, 0.14), 35)
    for sy in (1.75, 2.50, 3.25, 4.00):
        m.box(V(rx - 0.35, sy, rz + 0.08), (2.95, 0.09, 0.62), 44)
        for j in range(5):
            lx = rx - 1.45 + j * 0.55
            _loaf(m, V(lx, sy + 0.15, rz + 0.14), scale=0.80, k=86)

    # Clear unobstructed front discount counter on center-right (x=12.4, z=+0.35) so waste pile pops!
    m.box(V(12.35, 0.52, 0.35), (2.35, 1.04, 0.85), 35)
    m.box(V(12.35, 1.06, 0.35), (2.48, 0.08, 0.94), 31)

    # Beat 6 (t > 29.6s): Unsold mountain rots into a towering blazing red waste pile right on the open counter!
    rot_grow = ease(29.8, 34.2, t)
    if rot_grow > 0.02:
        pile_c = V(12.55, 1.14, 0.38)
        for k_i in range(14):
            layer = k_i // 5
            col_i = k_i % 5
            dx = (col_i - 2.0) * 0.36 * (1.0 - 0.18 * layer)
            dy = layer * 0.32 * rot_grow
            dz = ((k_i % 3) - 1) * 0.16
            _loaf(
                m,
                pile_c + V(dx, dy, dz),
                scale=1.02 * rot_grow,
                k=82 if k_i % 2 == 0 else 86,
                R=rot(k_i * 0.7) @ tilt(0.35 * sin(k_i)),
            )

    # Rival Margin vs Waste side-gauge on wall (x = 13.85).
    gx = 13.85
    m.box(V(gx, 3.35, rz - 0.05), (0.88, 2.55, 0.12), 45)
    margin_h = lerp(1.95, 0.25, rot_grow)
    waste_h = lerp(0.55, 2.25, rot_grow)
    m.box(V(gx - 0.19, 2.20 + margin_h * 0.5, rz + 0.06), (0.24, margin_h, 0.10), 80 if rot_grow < 0.3 else 84)
    m.box(V(gx + 0.19, 2.20 + waste_h * 0.5, rz + 0.06), (0.24, waste_h, 0.10), 82)


def _analogy_corner(m, t):
    """Zone 1 (x=-12.0): Empty Concert Stage (velvet ropes + single glowing craft loaf) vs Bargain Bin."""
    sx, sz = -13.35, -0.35
    m.box(V(sx, 0.32, sz), (2.25, 0.64, 1.75), 35)
    m.box(V(sx, 0.66, sz), (2.05, 0.06, 1.55), 32)
    m.box(V(sx, 1.35, sz), (0.72, 1.38, 0.72), 32)
    m.box(V(sx, 2.06, sz), (0.82, 0.06, 0.82), 48)
    _loaf(m, V(sx, 2.24 + 0.05 * sin(t * 2.5), sz), scale=1.18, k=85, R=rot(t * 0.8))
    m.ball(V(sx, 2.24, sz), (0.34, 0.05, 0.34), 84, n=12, m=6)
    posts = [V(sx - 1.02, 0, sz + 0.90), V(sx, 0, sz + 1.00), V(sx + 1.02, 0, sz + 0.90)]
    for p in posts:
        m.rod(p, p + V(0, 1.15, 0), 0.045, 48, n=8)
        m.ball(p + V(0, 1.18, 0), 0.09, 48, n=8, m=6)
    m.rod(posts[0] + V(0, 0.96, 0), posts[1] + V(0, 0.92, 0), 0.04, 32, n=8)
    m.rod(posts[1] + V(0, 0.92, 0), posts[2] + V(0, 0.96, 0), 0.04, 32, n=8)

    bx, bz = -10.35, -0.35
    m.box(V(bx, 0.58, bz), (1.65, 1.16, 1.20), 44)
    m.box(V(bx, 1.18, bz), (1.75, 0.08, 1.30), 82)
    for i in range(10):
        ox = ((i % 4) - 1.5) * 0.32
        oy = 1.28 + (i // 4) * 0.18
        oz = ((i % 3) - 1) * 0.24
        _loaf(m, V(bx + ox, oy, bz + oz), scale=0.72, k=86, R=rot(i * 1.1) @ tilt(0.4))


def world(m):
    m.box(V(0.0, -0.15, 0.0), (13.4, 0.30, 22.0), 31)
    m.box(V(12.2, -0.15, 0.0), (11.6, 0.30, 22.0), 31)
    m.box(V(-12.0, -0.15, 0.0), (11.2, 0.30, 22.0), 31)

    m.box(V(0.0, 3.6, -4.5), (13.4, 7.6, 0.35), 35)
    m.box(V(12.2, 3.6, -4.5), (11.6, 7.6, 0.35), 35)
    m.box(V(-12.0, 3.6, -4.5), (11.2, 7.6, 0.35), 35)

    px = 6.5
    m.box(V(px, 2.5, 0.0), (0.08, 5.0, 10.0), 49)
    for z in (-4.4, -1.5, 1.5, 4.4):
        m.rod(V(px, 0.0, z), V(px, 5.0, z), 0.06, 65, n=8)
    m.rod(V(px, 4.95, -4.4), V(px, 4.95, 4.4), 0.06, 65, n=8)


def animate(m, t):
    _hero_shelf_and_counter(m, t)
    _analytics_wall(m, t)
    _rival_bakery(m, t)

    if t < 15.45:
        # Shot 1 (noon_dump): Baker dumps golden loaves into trash -> wide Analytics -> Accountant scoffs.
        _trash_bin_dump(m, t)
        dump_act = gesture(t, 0.1, 5.8)
        m.uniforms["flash"] = 0.0

        pose(
            m, t, baker, V(-1.60, 0, 0.55), yaw=0.38,
            turn=0.18 * dump_act + 0.08 * sin(t * 1.5),
            nod=-0.16 * dump_act + 0.06 * sin(t * 2.8),
            lean=0.14 * dump_act,
            hands=[
                V(-1.30, 1.48 + 0.32 * dump_act, 0.72),
                V(-0.98, 1.58 + 0.35 * sin(t * 5.0) * dump_act, 0.68),
            ],
            id="baker_s1", expression=_blink(t, "determined"),
        )
        if t < 6.2:
            m.box(V(-1.12, 1.62 + 0.15 * dump_act, 0.68), (0.68, 0.05, 0.44), 48, 0, roll(-0.55 * dump_act))

        scoff = gesture(t, 10.4, 15.3)
        pose(
            m, t, accountant, V(0.75, 0, 0.85), yaw=-0.35,
            turn=-0.16 * sin(t * 2.8) * scoff,
            nod=0.14 * sin(t * 6.5) * scoff,
            lean=-0.10 * dump_act,
            hands=[
                V(0.32, 1.48 + 0.34 * abs(sin(t * 4.5)) * scoff, 1.02),
                V(1.12, 1.52 + 0.30 * dump_act, 0.96),
            ],
            id="acct_s1", expression=_blink(t, "surprised"),
        )
        m.box(V(0.32, 1.45 + 0.20 * scoff, 1.18), (0.48, 0.62, 0.06), 81, 0, rot(-0.25))

    elif t < 35.35:
        # Shot 2 (rival_vs_scarcity): Rival crowds -> Hero Shelf empties out -> Rival mountain rots.
        m.uniforms["flash"] = 0.0

        # Rival stands clearly to the left of the open waste-pile counter (x=10.85, z=+0.55), unobstructed!
        rot_shock = ease(30.4, 34.4, t)
        h_riv, H_riv = pose(
            m, t, rival, V(10.85, 0, 0.55), yaw=0.22,
            turn=0.16 * sin(t * 2.2),
            nod=-0.14 * rot_shock + 0.08 * sin(t * 3.5) * (1.0 - rot_shock),
            hands=[
                V(10.42, 1.52 + 0.35 * gesture(t, 16.0, 21.5), 0.72),
                V(11.32, 1.48 + 0.32 * rot_shock * abs(sin(t * 6.0)), 0.75),
            ],
            id="rival_s2", expression=_blink(t, "surprised" if t > 30.8 else "smile"),
        )
        _sweat_drops(m, h_riv, H_riv, t, rot_shock)

        # 3 Bargain Shoppers framed cleanly on the sides (x=9.65, 13.75, 14.35) leaving center counter & waste pile open!
        for idx, (sx, sz, syaw) in enumerate([(9.65, 1.45, 0.55), (13.75, 1.55, -0.52), (14.40, 0.95, -0.68)]):
            cheer = gesture(t, 16.5, 22.2)
            pose(
                m, t, shopper, V(sx, 0, sz), yaw=syaw,
                turn=0.12 * sin(t * 2.5 + idx),
                nod=0.10 * cheer,
                hands=[
                    V(sx - 0.30, 1.42 + 0.28 * cheer, sz - 0.15),
                    V(sx + 0.30, 1.42 + 0.28 * cheer, sz - 0.15),
                ],
                id=f"rshop_{idx}", expression=_blink(t, "smile" if t < 29.8 else "sad"),
            )

        # Hero Baker standing firm beside the emptying shelf (x=-0.75, z=+0.75), refusing 5 PM markdown!
        refuse = gesture(t, 24.5, 28.5)
        pose(
            m, t, baker, V(-0.75, 0, 0.75), yaw=-0.12,
            turn=0.22 * sin(t * 6.5) * refuse,
            nod=0.06 * sin(t * 2.0),
            hands=[
                V(-1.15, 1.46, 0.92),
                V(-0.28, 1.62 + 0.26 * refuse, 0.98),
            ],
            id="baker_s2", expression=_blink(t, "determined"),
        )
        if 23.0 < t < 29.5:
            m.box(V(-0.22, 1.68 + 0.26 * refuse, 1.12), (0.44, 0.26, 0.05), 82, 0, roll(0.35 * sin(t * 5.0)))

        # Late Shopper walking out empty-handed across Hero Bakery (kept cleanly inside left frame).
        if t < 29.8:
            walk(
                m, max(0.0, t - 22.8), shopper, V(-0.45, 0, 1.65), yaw=-1.45,
                stride=0.32, cadence=1.15, wave=0.0,
                id="hero_exit_s2", expression=_blink(t, "sad"),
            )

    elif t < 45.55:
        # Shot 3 (analogy_crossover): Scarcity Analogy Corner -> Profit crosses Waste on Analytics Wall!
        _analogy_corner(m, t)
        m.uniforms["flash"] = 0.0

        pt = gesture(t, 35.8, 39.4)
        pose(
            m, t, baker, V(-11.85, 0, 1.15), yaw=-0.12,
            turn=-0.18 * pt,
            nod=0.10 * sin(t * 3.0),
            hands=[
                V(-12.38, 1.56 + 0.36 * pt, 0.95),
                V(-11.38, 1.44, 1.15),
            ],
            id="baker_analogy", expression=_blink(t, "smile"),
        )

        wow = ease(42.0, 45.2, t)
        pose(
            m, t, accountant, V(-0.75, 0, 1.05), yaw=0.25,
            turn=0.14 * sin(t * 2.0),
            nod=0.12 * wow,
            hands=[
                V(-1.15, 1.46, 1.18),
                V(-0.32, 1.60 + 0.42 * wow, 1.10),
            ],
            id="acct_cross", expression=_blink(t, "surprised"),
        )

    else:
        # Shot 4 (dawn_queue): Warm 8 AM dawn queue outside Hero Bakery!
        m.uniforms["flash"] = 0.0
        for idx in range(5):
            qx = -2.85 + idx * 0.85
            qz = 1.78 + 0.14 * (idx % 2)
            bob_hand = 0.16 * abs(sin(t * 3.5 + idx * 0.7))
            pose(
                m, t, shopper, V(qx, 0, qz), yaw=0.68,
                turn=0.10 * sin(t * 2.2 + idx),
                nod=0.08 * sin(t * 4.0 + idx),
                hands=[
                    V(qx + 0.24, 1.44 + bob_hand, qz + 0.22),
                    V(qx + 0.38, 1.48 + bob_hand, qz - 0.15),
                ],
                id=f"qshop_{idx}", expression=_blink(t, "smile"),
            )

        pose(
            m, t, baker, V(1.85, 0, 1.15), yaw=-0.35,
            turn=0.10 * sin(t * 1.8),
            nod=0.08 * gesture(t, 46.2, 50.2),
            hands=[
                V(1.42, 1.46, 1.25),
                V(2.25, 1.85 + 0.14 * sin(t * 3.0), 1.22),
            ],
            id="baker_dawn", expression=_blink(t, "smile"),
        )
        _loaf(m, V(2.25, 2.02 + 0.14 * sin(t * 3.0), 1.24), scale=1.05, k=85, R=rot(0.3))


# --- 4 Long Continuous Sweeping Shots (only 3 cuts across 50.80 s) ---
shot1 = Shot(
    "noon_dump",
    0.0,
    [
        (-2.0, (-0.75, 2.55, 9.8), (-0.65, 2.15, -0.4), 58, -0.8),
        (3.5, (-0.25, 2.75, 10.6), (-0.25, 2.30, -0.8), 58, 0.4),
        (8.2, (0.20, 3.05, 11.8), (0.05, 2.55, -1.2), 59, 0.9),
        (13.0, (0.65, 2.75, 10.8), (0.35, 2.35, -0.8), 58, -0.5),
        (17.0, (0.85, 2.70, 10.5), (0.45, 2.30, -0.7), 58, -0.9),
    ],
    light="noon",
    shadow=((0, 2, 0), 22),
    sd=0.48,
    rim=1.22,
)

shot2 = Shot(
    "rival_vs_scarcity",
    15.45,
    [
        (14.2, (11.5, 2.85, 11.4), (11.9, 2.40, -0.5), 59, -0.8),
        (18.5, (12.0, 2.95, 11.0), (11.9, 2.40, -0.5), 59, 0.8),
        (22.1, (12.2, 2.90, 10.8), (12.0, 2.40, -0.5), 59, 1.0),
        (24.8, (-1.65, 2.85, 11.6), (-1.75, 2.40, -0.7), 59, -1.0),
        (29.0, (-1.85, 2.95, 11.8), (-1.85, 2.40, -0.7), 59, 0.6),
        (31.5, (11.8, 2.85, 11.2), (12.0, 2.40, -0.5), 59, 1.2),
        (36.6, (12.3, 2.80, 10.8), (12.1, 2.40, -0.5), 59, -0.6),
    ],
    light="noon",
    shadow=((6, 2, 0), 24),
    sd=0.38,
    fast=((22.4, 24.9), (29.2, 31.6)),
    rim=1.22,
)

shot3 = Shot(
    "analogy_crossover",
    35.35,
    [
        (34.0, (-12.0, 2.80, 11.2), (-11.85, 2.20, -0.3), 59, -0.8),
        (38.8, (-11.4, 2.85, 11.2), (-11.65, 2.25, -0.3), 59, 0.8),
        (41.6, (0.80, 3.10, 11.8), (1.00, 2.70, -1.2), 59, -0.6),
        (44.4, (1.05, 3.05, 11.8), (1.15, 2.75, -1.2), 59, 1.0),
        (46.8, (1.25, 3.00, 11.6), (1.25, 2.75, -1.2), 59, 1.2),
    ],
    light="noon",
    shadow=((-5, 2, 0), 24),
    sd=0.40,
    fast=((39.1, 41.6),),
    rim=1.22,
)

shot4 = Shot(
    "dawn_queue",
    45.55,
    [
        (44.2, (-0.35, 3.00, 12.6), (-0.15, 2.50, -0.6), 59, -0.8),
        (48.2, (-0.10, 3.05, 12.5), (0.05, 2.55, -0.7), 59, 0.6),
        (52.2, (0.20, 3.00, 12.2), (0.20, 2.55, -0.7), 59, 1.0),
    ],
    light="dawn",
    shadow=((0, 2, 0), 22),
    sd=0.48,
    rim=1.22,
)

CUES = (
    [(0.4, "thump"), (1.1, "click"), (1.9, "thump"), (2.6, "wind"), (7.2, "click"), (11.2, "click")]
    + [(15.5, "pass"), (18.5, "click"), (22.8, "pass"), (23.8, "click"), (24.8, "click"), (26.0, "click"), (27.2, "chime"), (29.6, "pass"), (31.8, "rumble"), (33.4, "thump")]
    + [(35.4, "pass"), (39.6, "pass"), (41.2, "click"), (42.2, "click"), (43.8, "chime"), (44.8, "chime")]
    + [(45.6, "pass"), (47.5, "chime"), (49.2, "chime")]
)

scene = Scene(
    length=50.8,
    fps=30,
    shots=[shot1, shot2, shot3, shot4],
    world=world,
    animate=animate,
    cast=CAST,
    cues=CUES,
    signs=SIGNS,
    shader=SHADER,
)
