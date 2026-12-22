"""The Programmer Who Deleted 90% of a Bank's Code (61.3s Short).

Shots (4 long continuous sweeping shots, 3 cuts total):
  friday_split         0.00-17.50  Beats 1-2: Dev slams DELETE console (-40,000 code blocks shatter) ->
                                   pulls wide to Split-Screen (messy 3D spaghetti node-graph vs.
                                   single clean cyan/green line + flat file check).
  boardroom_panic     17.50-29.20  Beats 3-4: Bright glass Bank Boardroom: Manager panics beside
                                   oversized calculator prop -> glides to Architect pitching complex
                                   3D microservice cluster while staff nod.
  monday_cost_deadlock 29.20-44.40 Beats 5-6: Sweeps left across glass onto Ticking Server-Cost Meter
                                   dropping 80% into emerald green & latency halving -> tracks onto
                                   left Split-Screen spaghetti choking in red deadlock retry loops.
  doorway_callback    44.40-61.30  Beats 7-8: Dawn doorway jam (waiters colliding & dropping trays vs.
                                   Dev gliding calmly down clean checklist lane) -> sweeps right back
                                   to Split-Screen & green Cost Meter callback.
"""

from math import cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture, turn, walk
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, align, ease, eye3, lerp, roll, rot, sat, tilt, unit
from engine.scene import Scene

SHADER = (Path(__file__).parent / "shader.glsl").read_text(encoding="utf-8")


def _spec(name, style, body, clothes, hair="#1c1624", hat="#1b2640", expression="smile"):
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


dev = _spec("Dev", "knit", "#1f5e5b", "#d8f3dc", hair="#231c2b", hat="#2d6a4f", expression="determined")
manager = _spec("Manager", "flat", "#495057", "#e9ecef", hair="#5c5346", expression="surprised")
architect = _spec("Architect", "bowler", "#222b45", "#f8f9fa", hat="#161b33", expression="smile")
CAST = (dev, manager, architect)

SIGNS = ("LEGACY BANK", "40 LINES?", "CLOUD BILL")


def _blink(t, base_expr, period=3.4):
    phase = t % period
    if 0.08 < phase < 0.20:
        return "blink"
    return base_expr


def _sweat_drops(m, head, H, t, active):
    if active <= 0.05:
        return
    for j in range(2):
        age = (t * 1.45 + j * 0.5) % 1.0
        drop_pos = head + H @ V(0.54 + 0.14 * age + 0.06 * j, 0.34 - 0.28 * age**2, 0.22)
        s = (1.0 - age) * active
        if s > 0.1:
            m.ball(drop_pos, (0.048 * s, 0.075 * s, 0.048 * s), 49, n=8, m=6)


def _arrow_3d(m, start, end, radius=0.055, head_r=0.15, head_len=0.34, k=82, v=0):
    delta = end - start
    length = np.linalg.norm(delta)
    if length < 0.05:
        return
    d = delta / length
    shaft_end = end - d * min(head_len, length * 0.45)
    m.rod(start, shaft_end, radius, k, v, n=8)
    R = align(d)
    m.shape(shaft_end, [0.001, head_r, 0.001], [0.0, 0.01, min(head_len, length * 0.45)], k, v, R, n=10)


# Precomputed chaotic 3D spaghetti node coordinates on the LEFT split-screen (x in -3.55..-0.55, y in 2.35..5.15).
_NODES = [
    V(-3.35, 4.95, -2.15),
    V(-2.25, 5.10, -1.75),
    V(-1.05, 4.85, -2.25),
    V(-3.45, 4.10, -1.65),
    V(-2.45, 4.25, -2.20),
    V(-1.45, 4.15, -1.70),
    V(-0.65, 4.40, -2.10),
    V(-3.10, 3.25, -2.15),
    V(-2.05, 3.45, -1.55),
    V(-1.10, 3.30, -2.10),
    V(-2.85, 2.55, -1.70),
    V(-1.75, 2.65, -2.20),
    V(-0.75, 2.75, -1.65),
]
_EDGES = [
    (0, 1), (1, 2), (0, 3), (0, 4), (1, 4), (1, 5), (2, 5), (2, 6),
    (3, 4), (4, 5), (5, 6), (3, 7), (4, 7), (4, 8), (5, 8), (5, 9),
    (6, 9), (7, 8), (8, 9), (7, 10), (8, 10), (8, 11), (9, 11), (9, 12),
    (10, 11), (11, 12), (0, 8), (2, 8), (3, 11), (6, 10), (1, 9),
]


def _split_screen_wall(m, t, delete_fade=0.0, deadlock_power=0.0):
    """Draw the giant Split-Screen Wall (x=-4.0..+4.0): Left spaghetti node-graph vs. Right single clean line."""
    # Back split-screen glass/monitor slab (k=45 painted by shader.glsl).
    m.box(V(0.0, 3.85, -2.75), (8.2, 4.5, 0.16), 45)
    # Metallic bezel + glowing center vertical divider.
    m.box(V(0.0, 3.85, -2.62), (0.14, 4.55, 0.18), 65)
    m.box(V(0.0, 3.85, -2.52), (0.07, 4.45, 0.08), 81)
    m.rod(V(-4.12, 1.55, -2.68), V(-4.12, 6.12, -2.68), 0.09, 65, n=8)
    m.rod(V(4.12, 1.55, -2.68), V(4.12, 6.12, -2.68), 0.09, 65, n=8)
    m.rod(V(-4.12, 6.12, -2.68), V(4.12, 6.12, -2.68), 0.09, 65, n=8)

    # LEFT HALF (x < 0): Messy Spaghetti Node-Graph!
    graph_vis = 1.0 - 0.65 * delete_fade
    if graph_vis > 0.05:
        for idx, (a, b) in enumerate(_EDGES):
            p0, p1 = _NODES[a], _NODES[b]
            jitter = 0.04 * sin(t * (6.0 + deadlock_power * 10.0) + idx) * (0.3 + deadlock_power)
            mid = (p0 + p1) * 0.5 + V(jitter, 0.05 * cos(t * 7.0 + idx), 0.08)
            k_pipe = 82 if (deadlock_power > 0.2 and idx % 2 == 0) else 84 if idx % 3 == 0 else 32
            m.rod(p0, mid, 0.036, k_pipe, n=6)
            m.rod(mid, p1, 0.036, k_pipe, n=6)
        for idx, np_pos in enumerate(_NODES):
            pulse = 1.0 + 0.28 * sin(t * (8.0 + deadlock_power * 12.0) + idx * 1.3)
            k_node = 82 if deadlock_power > 0.25 else (84 if idx % 2 else 32)
            m.ball(np_pos, 0.145 * pulse * graph_vis, k_node, n=8, m=6)

    # Violent red deadlock collision bursts + looping retry arrows during Beat 6 (deadlock_power > 0.1).
    if deadlock_power > 0.1:
        for idx, center in enumerate([V(-2.45, 4.25, -1.55), V(-2.05, 3.45, -1.45), V(-1.45, 4.15, -1.50)]):
            c_pulse = 0.65 + 0.35 * sin(t * 18.0 + idx * 2.1)
            m.ball(center, 0.28 * deadlock_power * c_pulse, 82, n=10, m=6)
            ang = t * 5.2 + idx * 2.09
            p_a = center + V(0.55 * cos(ang), 0.42 * sin(ang), 0.12)
            p_b = center + V(0.55 * cos(ang + 1.4), 0.42 * sin(ang + 1.4), 0.12)
            _arrow_3d(m, p_a, p_b, radius=0.055, head_r=0.14, head_len=0.28, k=82)
            # Sparks popping from colliding deadlock nodes.
            for s_i in range(4):
                age = (t * 2.4 + s_i * 0.25 + idx * 0.3) % 1.0
                sp = center + V(0.65 * age * cos(ang + s_i * 1.57), 0.55 * age * sin(ang + s_i * 1.57), 0.15)
                m.ball(sp, 0.055 * (1.0 - age) * deadlock_power, 52, 1, n=6, m=4)

    # RIGHT HALF (x > 0): Single Razor-Clean Cyan/Green Line ("40-line cron -> flat file").
    clean_appear = ease(3.0, 7.5, t) if t < 17.6 else 1.0
    if clean_appear > 0.02:
        n_cron = V(0.75, 3.65, -2.15)
        n_file = V(3.35, 3.65, -2.15)
        n_cur = lerp(n_cron, n_file, clean_appear)
        m.ball(n_cron, 0.24 * clean_appear, 81, n=10, m=8)
        m.rod(n_cron, n_cur, 0.075, 80, n=10)
        if clean_appear > 0.85:
            m.ball(n_file, 0.26, 80, n=10, m=8)
            # Single clean glowing packet gliding smoothly left-to-right with zero collisions!
            pkt = lerp(n_cron, n_file, (t * 0.65) % 1.0)
            m.ball(pkt, 0.15, 52, 1, n=8, m=6)
        # Sleek flat-file clipboard slab on the right panel.
        m.box(V(3.35, 2.55, -2.25), (0.95, 0.62, 0.08), 81)
        m.box(V(3.35, 2.55, -2.19), (0.76, 0.10, 0.04), 80)


def _delete_explosion(m, t):
    """Beat 1 (0..5.5s): Red -40,000 legacy code blocks shattering off the left wall when Dev hits DELETE."""
    impact = ease(0.4, 1.3, t)
    if t > 5.8:
        return
    for i in range(18):
        row = i // 6
        col = i % 6
        base = V(-3.2 + col * 0.56, 2.6 + row * 0.72, -2.05)
        age = max(0.0, t - 0.55 - (i % 5) * 0.12)
        if age <= 0.0:
            m.box(base, (0.44, 0.32, 0.14), 82)
        elif age < 2.2:
            vx = -1.2 + 0.45 * (col - 2.5)
            vy = 1.6 - 4.6 * age**2
            vz = 1.4 + 0.4 * (i % 3)
            p = base + V(vx * age, vy * age, vz * age)
            if p[1] > 0.12:
                s = max(0.0, 1.0 - age / 2.2)
                R = rot(age * 4.0 + i) @ tilt(age * 3.0)
                m.box(p, (0.40 * s, 0.28 * s, 0.12 * s), 82 if i % 2 else 52, 0, R)


def _server_cost_meter(m, t):
    """Build the giant Ticking Server-Cost Meter at x=+4.65, z=-1.55 (elevated cleanly above caption band)."""
    cx, cz = 4.65, -1.55
    # Pedestal base + elevated meter housing (LEDs at y=1.75..4.10, well above 0.58H caption band).
    m.box(V(cx, 0.85, cz - 0.15), (1.35, 1.70, 0.40), 65)
    m.box(V(cx, 3.25, cz - 0.15), (1.85, 3.70, 0.42), 65)
    m.box(V(cx, 3.25, cz + 0.07), (1.60, 3.40, 0.08), 35)
    # "CLOUD BILL" sign (k=51) right atop the meter.
    m.box(V(cx, 5.42, cz), (2.05, 0.62, 0.18), 51)

    # Drop factor: 0.0 before Monday (t < 30.2), plunges 0.0 -> 1.0 across 30.2..34.0s!
    drop = ease(30.2, 34.0, t)
    active_bars = int(round(lerp(10, 2, drop)))

    # 10-segment vertical LED cost bars (y = 1.82 .. 3.98).
    for b in range(10):
        by = 1.82 + b * 0.24
        lit = b < active_bars
        if not lit:
            k_bar = 83
        elif drop > 0.72:
            k_bar = 80  # Emerald green!
        elif drop > 0.30:
            k_bar = 84  # Amber transition!
        else:
            k_bar = 82  # Blazing red!
        m.box(V(cx - 0.24, by, cz + 0.15), (0.82, 0.17, 0.10), k_bar)

    # Analog sweeping gauge dial above the LED bars (y = 4.62).
    dial_c = V(cx, 4.62, cz + 0.15)
    m.ball(dial_c, (0.46, 0.46, 0.10), 35, n=14, m=8)
    jitter = 0.06 * sin(t * 28.0) * (1.0 - drop)
    ang = lerp(1.15, -1.10, drop) + jitter
    needle_tip = dial_c + V(0.40 * sin(ang), 0.40 * cos(ang), 0.08)
    m.rod(dial_c + V(0, 0, 0.07), needle_tip, 0.042, 80 if drop > 0.72 else 82, n=8)
    m.ball(dial_c + V(0, 0, 0.08), 0.07, 48, n=8, m=6)

    # Latency reduction sub-bar on the right edge of the meter (halves on Monday!).
    lat_frac = lerp(1.0, 0.48, ease(33.5, 36.2, t))
    lat_h = 2.15 * lat_frac
    m.box(V(cx + 0.46, 1.74 + lat_h * 0.5, cz + 0.15), (0.26, lat_h, 0.10), 81 if lat_frac < 0.6 else 84)


def _boardroom_props(m, t):
    """Zone 2 (x=+12.0): Oversized calculator prop + spinning 3D microservice cluster hologram."""
    calc_pos = V(10.85, 1.32, -0.35)
    Rc = rot(0.28) @ tilt(-0.35)
    m.box(calc_pos, (0.68, 0.96, 0.14), 65, 0, Rc)
    m.box(calc_pos + Rc @ V(0, 0.28, 0.08), (0.54, 0.24, 0.04), 81, 0, Rc)
    for r in range(3):
        for c in range(3):
            m.box(calc_pos + Rc @ V(-0.16 + c * 0.16, -0.02 - r * 0.15, 0.08), (0.11, 0.10, 0.04), 31, 0, Rc)

    holo_c = V(12.55, 2.25, -0.45)
    ring_pts = []
    for i in range(6):
        ang = t * 1.35 + i * (pi / 3)
        p = holo_c + V(0.75 * cos(ang), 0.25 * sin(t * 2.2 + i), 0.45 * sin(ang))
        ring_pts.append(p)
        m.ball(p, 0.12, 81 if i % 2 else 84, n=8, m=6)
    for i in range(6):
        m.rod(ring_pts[i], ring_pts[(i + 1) % 6], 0.026, 81, n=6)
        m.rod(ring_pts[i], holo_c, 0.024, 84, n=6)
    m.ball(holo_c, 0.18, 52, 1, n=10, m=6)


def _doorway_analogy(m, t):
    """Zone 3 (x=-12.2): Narrow jammed bank doorway with colliding suited waiters & dropping trays."""
    dx, dz = -12.35, -0.35
    # Narrow doorway arch (open inner gap 1.55) with glowing interior floor/back to make arch unmistakable.
    m.box(V(dx - 1.65, 1.8, dz), (1.75, 3.6, 0.35), 38)
    m.box(V(dx + 1.65, 1.8, dz), (1.75, 3.6, 0.35), 38)
    m.box(V(dx, 3.25, dz), (1.85, 0.9, 0.38), 38)
    m.box(V(dx, 1.45, dz - 0.85), (1.55, 2.75, 0.10), 46)
    # Brass doorway frame.
    m.rod(V(dx - 0.78, 0.0, dz + 0.18), V(dx - 0.78, 2.80, dz + 0.18), 0.075, 48, n=8)
    m.rod(V(dx + 0.78, 0.0, dz + 0.18), V(dx + 0.78, 2.80, dz + 0.18), 0.075, 48, n=8)
    m.rod(V(dx - 0.82, 2.80, dz + 0.18), V(dx + 0.82, 2.80, dz + 0.18), 0.075, 48, n=8)

    # 4 suited waiters staggered cleanly so faces don't clip while colliding in the jam.
    slam = abs(sin((t - 44.4) * 3.8))
    waiters = [
        ("w1", V(dx - 0.45, 0, dz + 0.25), 0.65, 0.28 * slam),
        ("w2", V(dx + 0.45, 0, dz + 0.25), -0.65, -0.28 * slam),
        ("w3", V(dx - 1.10, 0, dz + 0.95), 0.45, -0.22 * slam),
        ("w4", V(dx + 1.05, 0, dz + 0.95), -0.45, 0.22 * slam),
    ]
    for wid, wpos, wyaw, lean_v in waiters:
        pose(
            m, t, architect, wpos, yaw=wyaw,
            turn=0.16 * sin(t * 7.0 + wyaw * 4.0),
            lean=lean_v,
            nod=-0.18 * slam,
            hands=[
                wpos + V(-0.32, 1.35 + 0.25 * slam, 0.35),
                wpos + V(0.32, 1.45 + 0.25 * slam, 0.35),
            ],
            id=wid, expression="surprised",
        )
    # Dropping/clattering golden serving trays in the doorway jam!
    for j in range(4):
        age = ((t - 44.4) * 1.45 + j * 0.25) % 1.0
        tx = dx + 0.45 * sin(j * 2.1 + age * 4.0)
        ty = max(0.12, 1.85 - 2.4 * age**2)
        tz = dz + 0.55 + 0.25 * cos(j * 1.7)
        m.box(V(tx, ty, tz), (0.52, 0.06, 0.38), 48, 0, rot(age * 5.0 + j) @ tilt(age * 4.0))


def world(m):
    # Continuous stage floor: Command floor (x=-6.5..+6.5, k=41) + Boardroom & Analogy floors (k=31).
    m.box(V(0.0, -0.15, 0.0), (13.2, 0.30, 22.0), 41)
    m.box(V(12.2, -0.15, 0.0), (11.5, 0.30, 20.0), 31)
    m.box(V(-11.8, -0.15, 0.0), (10.6, 0.30, 20.0), 31)

    # Dark back wall behind Command Room & Doorway Set (blocks distant sky in night/dawn).
    m.box(V(0.0, 3.8, -4.6), (13.4, 8.2, 0.35), 35)
    m.box(V(-11.8, 3.8, -4.6), (10.8, 8.2, 0.35), 35)

    # Glass partition wall between Command Room (x=0..5.5) and Bank Boardroom (x=+12).
    px = 6.75
    m.box(V(px, 2.5, 0.0), (0.08, 5.0, 10.0), 49)
    for z in (-4.4, -1.5, 1.5, 4.4):
        m.rod(V(px, 0.0, z), V(px, 5.0, z), 0.06, 65, n=8)
    m.rod(V(px, 4.95, -4.4), V(px, 4.95, 4.4), 0.06, 65, n=8)

    # Boardroom back wall, elevated signs ("LEGACY BANK" k=37, "40 LINES?" k=50 above heads), monitor & conference table.
    m.box(V(12.0, 3.0, -3.6), (11.0, 6.2, 0.35), 35)
    m.box(V(11.9, 4.92, -3.35), (0.14, 0.68, 4.6), 37, 0, rot(pi / 2))
    m.box(V(11.4, 4.02, -3.35), (2.4, 0.62, 0.14), 50)
    m.box(V(13.3, 3.55, -3.35), (2.0, 1.15, 0.14), 45)
    # Conference table.
    m.box(V(11.9, 0.56, -0.45), (3.8, 1.12, 1.45), 44)
    m.box(V(11.9, 1.16, -0.45), (3.95, 0.08, 1.58), 65)

    # DELETE Command Console at (0.0, 0, 0.95) in Command Room.
    m.box(V(0.0, 0.52, 0.95), (1.75, 1.04, 0.85), 65)
    m.box(V(0.0, 1.06, 0.95), (1.85, 0.08, 0.92), 35)


def animate(m, t):
    # Shared Split-Screen Wall & Server-Cost Meter (always visible across zones).
    if t < 17.50:
        del_fade = gesture(t, 0.6, 4.8) * 0.45
        deadlock_pwr = 0.15
    elif t < 29.20:
        del_fade = 0.0
        deadlock_pwr = 0.25
    elif t < 44.40:
        del_fade = 0.0
        deadlock_pwr = ease(36.8, 40.5, t)
    else:
        del_fade = 0.0
        deadlock_pwr = 0.85

    _split_screen_wall(m, t, delete_fade=del_fade, deadlock_power=deadlock_pwr)
    _server_cost_meter(m, t)

    if t < 17.50:
        # Shot 1 (friday_split): Dev slams glowing DELETE button -> reveals Split-Screen & flat file check.
        slam_env = gesture(t, 0.2, 1.6)
        btn_y = 1.16 - 0.07 * slam_env
        m.box(V(0.0, btn_y, 0.95), (0.48, 0.14, 0.34), 82)
        _delete_explosion(m, t)

        if t < 3.6:
            m.uniforms["flash"] = 0.35 * slam_env
            m.uniforms["burst"] = V(0.0, 1.4, 0.95)
        else:
            m.uniforms["flash"] = 0.0

        hold_file = ease(13.8, 15.2, t)
        dev_expr = _blink(t, "determined" if t < 13.0 else "smile")
        pose(
            m, t, dev, V(-0.15, 0, 1.95), yaw=0.18,
            turn=0.15 * sin(t * 1.4) - 0.22 * hold_file,
            nod=-0.16 * slam_env + 0.10 * sin(t * 3.0),
            hands=[
                V(-0.48, 1.38 + 0.42 * slam_env, 1.75),
                V(0.35, 1.45 + 0.48 * hold_file, 1.85),
            ],
            id="dev_s1", expression=dev_expr,
        )
        if hold_file > 0.05:
            m.box(V(0.45, 1.55 + 0.48 * hold_file, 2.02), (0.46 * hold_file, 0.62 * hold_file, 0.06), 81)

    elif t < 29.20:
        # Shot 2 (boardroom_panic): Manager panics + Architect pitches complex node cluster.
        _boardroom_props(m, t)
        m.uniforms["flash"] = 0.0

        panic = gesture(t, 17.8, 23.4)
        h_mgr, H_mgr = pose(
            m, t, manager, V(10.35, 0, 0.85), yaw=0.25,
            turn=0.18 * sin(t * 3.6) * panic,
            nod=0.14 * sin(t * 9.0) * panic,
            lean=-0.10 * panic,
            hands=[
                V(9.95, 1.48 + 0.45 * abs(sin(t * 6.0)) * panic, 1.05),
                V(10.78, 1.52 + 0.45 * abs(cos(t * 6.0)) * panic, 1.00),
            ],
            id="mgr_s2", expression=_blink(t, "surprised"),
        )
        _sweat_drops(m, h_mgr, H_mgr, t, panic)

        pitch = gesture(t, 23.6, 28.9)
        pose(
            m, t, architect, V(12.25, 0, 0.75), yaw=-0.22,
            turn=-0.14 * sin(t * 2.0),
            nod=0.10 * sin(t * 4.5) * pitch,
            hands=[
                V(11.75, 1.52 + 0.42 * pitch, 0.65),
                V(12.68, 1.42, 0.92),
            ],
            id="arch_s2", expression=_blink(t, "smile"),
        )
        pose(
            m, t, manager, V(13.45, 0, 0.35), yaw=-0.42,
            nod=0.16 * sin(t * 4.2) * pitch,
            hands=[V(13.10, 1.38, 0.55), V(13.75, 1.38, 0.55)],
            id="staff_s2", expression=_blink(t, "smile"),
        )

    elif t < 44.40:
        # Shot 3 (monday_cost_deadlock): Manager stunned by 80% cost drop + Architect sweating beside red deadlock split-screen.
        m.uniforms["flash"] = 0.0
        drop_shock = ease(31.5, 35.0, t)
        pose(
            m, t, manager, V(3.20, 0, 0.85), yaw=-0.22,
            turn=0.12 * sin(t * 2.2),
            nod=0.12 * gesture(t, 31.8, 35.5),
            hands=[
                V(2.80, 1.45, 1.05),
                V(3.62, 1.58 + 0.42 * drop_shock, 0.95),
            ],
            id="mgr_s3", expression=_blink(t, "surprised"),
        )
        arch_sweat = ease(38.5, 42.5, t)
        h_arch, H_arch = pose(
            m, t, architect, V(-2.45, 0, 1.05), yaw=0.22,
            turn=0.16 * sin(t * 2.6),
            nod=-0.12 * arch_sweat,
            hands=[
                V(-2.85, 1.50 + 0.32 * sin(t * 5.0) * arch_sweat, 1.20),
                V(-2.02, 1.46, 1.25),
            ],
            id="arch_s3", expression=_blink(t, "surprised" if t > 38.8 else "determined"),
        )
        _sweat_drops(m, h_arch, H_arch, t, arch_sweat)

    else:
        # Shot 4 (doorway_callback): Doorway jam analogy (x=-12.35) vs Dev walking clean lane (x=-9.35) -> callback at x=0.
        m.uniforms["flash"] = 0.0
        _doorway_analogy(m, t)

        if t < 54.0:
            walk(
                m, t - 44.4, dev, V(-9.35, 0, -2.0), yaw=0.0,
                stride=0.35, cadence=1.15, wave=0.0,
                id="dev_walk_s4", expression=_blink(t, "smile"),
            )
        pose(
            m, t, dev, V(0.35, 0, 1.45), yaw=0.12,
            turn=0.10 * sin(t * 1.6),
            nod=0.08 * gesture(t, 56.0, 60.5),
            hands=[
                V(-0.02, 1.46, 1.65),
                V(0.75, 1.62 + 0.38 * gesture(t, 55.5, 60.5), 1.58),
            ],
            id="dev_end_s4", expression=_blink(t, "smile"),
        )
        m.box(V(0.82, 1.72 + 0.38 * gesture(t, 55.5, 60.5), 1.74), (0.44, 0.58, 0.06), 81)


# --- 4 Long Continuous Sweeping Shots (only 3 cuts across 61.3 s) ---
shot1 = Shot(
    "friday_split",
    0.0,
    [
        (-2.2, (-0.3, 2.35, 9.2), (0.0, 2.15, -0.4), 58, -0.8),
        (2.4, (-0.1, 2.55, 9.8), (0.0, 2.30, -0.8), 58, 0.4),
        (7.5, (0.0, 2.85, 11.2), (0.0, 2.50, -1.2), 58, 0.8),
        (13.0, (0.1, 3.05, 12.2), (0.0, 2.60, -1.4), 58, -0.3),
        (19.0, (0.1, 3.15, 12.6), (0.0, 2.65, -1.5), 58, -1.0),
    ],
    light="night",
    shadow=((0, 2, 0), 20),
    sd=0.55,
    fast=((3.2, 6.0),),
    rim=1.25,
)

shot2 = Shot(
    "boardroom_panic",
    17.50,
    [
        (16.2, (11.2, 2.50, 10.6), (11.6, 2.25, -0.4), 59, -0.8),
        (20.6, (11.4, 2.55, 10.3), (11.7, 2.25, -0.4), 59, 0.8),
        (25.2, (12.1, 2.65, 10.2), (12.1, 2.25, -0.4), 59, 1.0),
        (30.4, (11.8, 2.60, 10.4), (11.9, 2.25, -0.4), 59, -0.6),
    ],
    light="noon",
    shadow=((11, 2, 0), 20),
    sd=0.48,
    rim=1.15,
)

shot3 = Shot(
    "monday_cost_deadlock",
    29.20,
    [
        (28.0, (5.5, 2.95, 10.4), (4.4, 2.75, -1.0), 59, -1.0),
        (32.0, (4.0, 3.10, 10.2), (4.1, 2.80, -1.2), 59, 1.0),
        (35.8, (3.2, 3.05, 10.4), (2.9, 2.75, -1.2), 59, 0.6),
        (39.4, (-0.7, 3.05, 11.2), (-0.7, 2.65, -1.3), 59, -1.2),
        (45.5, (-1.1, 2.95, 10.8), (-0.9, 2.55, -1.3), 59, 1.2),
    ],
    light="night",
    shadow=((1, 2, 0), 22),
    sd=0.48,
    fast=((29.2, 31.6), (36.8, 39.2)),
    rim=1.25,
)

shot4 = Shot(
    "doorway_callback",
    44.40,
    [
        (43.2, (-11.3, 2.70, 10.4), (-11.3, 2.00, -0.2), 59, -0.8),
        (47.8, (-11.0, 2.80, 10.0), (-11.1, 2.00, -0.2), 58, 0.8),
        (52.2, (-10.2, 2.75, 10.2), (-10.5, 2.00, -0.2), 59, 1.2),
        (56.0, (0.5, 3.15, 12.2), (0.8, 2.65, -1.3), 59, -0.6),
        (62.4, (1.1, 3.10, 12.4), (1.0, 2.65, -1.3), 59, 0.4),
    ],
    light="dawn",
    shadow=((-5, 2, 0), 24),
    sd=0.48,
    fast=((53.0, 56.2),),
    rim=1.18,
)

CUES = (
    [(0.6, "thump"), (1.1, "crack"), (1.8, "crack"), (4.5, "pass"), (14.4, "chime")]
    + [(17.7, "pass"), (20.2, "click"), (23.7, "chime")]
    + [(29.4, "pass"), (30.6, "click"), (31.2, "click"), (31.8, "click"), (32.4, "click"), (33.0, "click"), (33.6, "chime")]
    + [(37.1, "pass"), (39.0, "rumble"), (40.9, "thump"), (42.5, "crack")]
    + [(44.6, "pass"), (47.2, "thump"), (49.1, "thump"), (51.0, "thump"), (53.5, "pass"), (58.7, "chime")]
)

scene = Scene(
    length=61.3,
    fps=30,
    shots=[shot1, shot2, shot3, shot4],
    world=world,
    animate=animate,
    cast=CAST,
    cues=CUES,
    signs=SIGNS,
    shader=SHADER,
)
