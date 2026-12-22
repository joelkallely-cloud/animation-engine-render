"""The Midnight Steel Fix — Citicorp Center's Quartering Wind Flaw (61.8s Short).

Shots (4 long continuous sweeping shots, 3 cuts total):
  midnight_tower  0.00-18.40  Beats 1-2: Midnight welding sparks on the exposed steel plate above
                              the 4 midpoint pillars -> crane up the 59-story slanted-roof prism ->
                              pull wide to blueprint grid & spinning offshore hurricane.
  office_secret  18.40-37.30  Beats 3-5: Bright inspection office (Official + Contractor + PASSED
                              sign & bolt mockup) -> glide left across glass partition into midnight
                              plaza as red evacuation rings pulse & welders armor-plate the frame.
  wind_analogy   37.30-53.80  Beats 6-7: Wind-tunnel blueprint prism slammed on 45-deg corners by
                              red 3D vector arrows -> sweep left to cereal box on 4 midpoint pencils
                              pushed diagonally until it twists and topples.
  dawn_save      53.80-61.80  Beat 8: Dawn orbital sweep from 200 welded steel plates down to the
                              four giant midpoint pillars standing rock-solid over Midtown.
"""

from math import cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture, turn
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, align, ease, eye3, lerp, roll, rot, sat, tilt, unit
from engine.scene import Scene

SHADER = (Path(__file__).parent / "blueprint.glsl").read_text(encoding="utf-8")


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


lemessurier = _spec("LeMessurier", "swept", "#243b55", "#eef2f7", hair="#7b8594", expression="determined")
welder = _spec("Welder", "knit", "#3b424d", "#f28c28", hair="#261d1c", hat="#d9a426", expression="squint")
official = _spec("Official", "flat", "#4f5666", "#dfe5ee", hair="#3b2f2f", expression="smile")
contractor = _spec("Contractor", "bowler", "#632626", "#f5efe6", hat="#2b2129", expression="smile")
CAST = (lemessurier, welder, official, contractor)

SIGNS = ("CITICORP", "PASSED", "2X LOAD")


def _blink(t, base_expr, period=3.4):
    """Add natural periodic blinks on top of the active facial expression."""
    phase = t % period
    if 0.08 < phase < 0.21:
        return "blink"
    return base_expr


def _sweat_drops(m, head, H, t, active):
    """Pop animated 3D glossy cyan sweat drops off a worried character's brow."""
    if active <= 0.05:
        return
    for j in range(2):
        age = (t * 1.45 + j * 0.5) % 1.0
        drop_pos = head + H @ V(0.54 + 0.14 * age + 0.06 * j, 0.34 - 0.28 * age**2, 0.22)
        s = (1.0 - age) * active
        if s > 0.1:
            m.ball(drop_pos, (0.048 * s, 0.075 * s, 0.048 * s), 49, n=8, m=6)


def _arrow_3d(m, start, end, radius=0.065, head_r=0.19, head_len=0.44, k=32, v=0):
    """Draw a sharp glowing 3D force vector arrow from start to end."""
    delta = end - start
    length = np.linalg.norm(delta)
    if length < 0.05:
        return
    d = delta / length
    shaft_end = end - d * min(head_len, length * 0.45)
    m.rod(start, shaft_end, radius, k, v, n=10)
    R = align(d)
    m.shape(shaft_end, [0.001, head_r, 0.001], [0.0, 0.01, min(head_len, length * 0.45)], k, v, R, n=12)


def _welding_sparks(m, origin, t, intensity=1.0, seed_offset=0):
    """Emit ballistic glowing orange/white welding sparks and arc flash."""
    if intensity <= 0.05:
        return
    arc_pulse = 0.72 + 0.28 * sin(t * 37.0 + seed_offset) * cos(t * 23.0)
    m.ball(origin, 0.11 * intensity * arc_pulse, 72, 1, n=8, m=6)
    m.ball(origin, 0.17 * intensity * arc_pulse, 52, 1, n=8, m=6)
    for i in range(22):
        age = (t * 2.1 + i * 0.137 + seed_offset * 0.19) % 1.0
        ang = i * 2.39996 + seed_offset
        vx = (0.9 + 1.5 * ((i * 7) % 5) / 4.0) * cos(ang)
        vz = 0.8 + 1.2 * abs(sin(ang))
        vy = 1.7 - 0.8 * ((i * 3) % 4) / 3.0
        p = origin + V(vx * age, vy * age - 4.2 * age**2, vz * age)
        if p[1] < 0.04:
            p = V(p[0], 0.04 + abs(p[1] - 0.04) * 0.35, p[2])
        s = (1.0 - age) * intensity
        if s > 0.08:
            tail = origin + V(vx * max(0.0, age - 0.08), vy * max(0.0, age - 0.08) - 4.2 * max(0.0, age - 0.08) ** 2, vz * max(0.0, age - 0.08))
            if tail[1] < 0.04:
                tail = V(tail[0], 0.04, tail[2])
            m.rod(tail, p, 0.026 * s, 52 if i % 3 else 72, 1, n=6)


def _chevron_rods(m, center, half_w, y0, y1, R=eye3):
    """Draw static diagonal chevron wind-braces on all 4 faces of a skyscraper prism."""
    tiers = 4
    dy = (y1 - y0) / tiers
    for tier in range(tiers):
        yb = y0 + tier * dy
        yt = yb + dy
        for face in range(4):
            ang = face * pi / 2
            Rf = R @ rot(ang)
            p_bl = center + Rf @ V(-half_w, yb, half_w)
            p_br = center + Rf @ V(half_w, yb, half_w)
            p_tm = center + Rf @ V(0.0, yt, half_w)
            m.rod(p_bl, p_tm, 0.065, 65, n=8)
            m.rod(p_br, p_tm, 0.065, 65, n=8)


def _chevron_plates(m, center, half_w, y0, y1, plates, glow_plates=0.0):
    """Draw dynamic welded steel plates over the chevron joints."""
    if plates <= 0.05:
        return
    tiers = 4
    dy = (y1 - y0) / tiers
    for tier in range(tiers):
        yt = y0 + (tier + 1) * dy
        for face in range(4):
            Rf = rot(face * pi / 2)
            p_tm = center + Rf @ V(0.0, yt, half_w)
            k_plate = 52 if glow_plates > 0.4 and (tier == 0 and face == 0) else 48 if glow_plates > 0.2 else 65
            m.box(p_tm - Rf @ V(0, 0.06, -0.04), (0.52 * plates, 0.34 * plates, 0.14), k_plate, 0, Rf)
            if tier == 0 and face == 0:
                for bx in (-0.16, 0.16):
                    m.ball(p_tm + Rf @ V(bx, -0.06, 0.12), 0.045, 48, n=6, m=4)


def _hero_citicorp_static(m):
    """Build static 59-story Citicorp Center shell, 4 giant MIDPOINT pillars & St. Peter's Church."""
    base_h = 3.85
    for px, pz in [(0.0, 2.02), (0.0, -2.02), (2.02, 0.0), (-2.02, 0.0)]:
        m.box(V(px, base_h / 2, pz), (0.78, base_h, 0.78), 31)
        m.box(V(px, 0.16, pz), (0.96, 0.32, 0.96), 58)

    m.box(V(-1.35, 0.95, 1.35), (1.35, 1.9, 1.35), 25)
    m.box(V(-1.35, 2.05, 1.35), (1.42, 0.38, 1.42), 38, 0, tilt(0.32))

    m.box(V(0, 9.45, 0), (4.05, 11.2, 4.05), 70)
    m.box(V(0, 15.65, -0.35), (4.08, 1.55, 3.65), 70, 0, tilt(-0.55))
    m.box(V(0, 3.85, 0), (4.25, 0.44, 4.25), 65)
    _chevron_rods(m, V(0, 0, 0), 2.06, 3.95, 14.8)

    joint = V(0.0, 2.65, 2.42)
    m.rod(V(-0.95, 1.55, 2.42), joint, 0.07, 65, n=8)
    m.rod(V(0.95, 1.55, 2.42), joint, 0.07, 65, n=8)
    m.box(joint, (0.72, 0.48, 0.14), 65)
    for bx in (-0.22, 0.22):
        for by in (-0.12, 0.12):
            m.ball(joint + V(bx, by, 0.08), 0.042, 48, n=6, m=4)


def _hero_citicorp_dynamic(m, plate_progress=0.0, glow_plates=0.0):
    """Draw only the animated welded plates on Citicorp Center."""
    _chevron_plates(m, V(0, 0, 0), 2.06, 3.95, 14.8, plate_progress, glow_plates)
    if plate_progress > 0.05:
        joint = V(0.0, 2.65, 2.42)
        m.box(joint + V(0, 0, 0.09), (0.64 * plate_progress, 0.42 * plate_progress, 0.10), 52 if glow_plates > 0.4 else 65)


def _wind_tunnel_prism(m, t, wind_power=0.0):
    """Build the scale 3D Citicorp prism in the Wind-Tunnel Blueprint Zone (x=-11.5)."""
    cx, cz = -11.5, -0.3
    # Prism twists and leans under diagonal quartering wind!
    twist_a = 0.18 * wind_power * (0.85 + 0.15 * sin(t * 14.0))
    lean_a = 0.14 * wind_power * (0.85 + 0.15 * cos(t * 12.0))
    R = rot(twist_a) @ roll(-lean_a) @ tilt(0.08 * wind_power)

    # 4 midpoint pillars under the scale prism.
    for px, pz in [(0, 0.88), (0, -0.88), (0.88, 0), (-0.88, 0)]:
        p = V(cx, 0.12, cz) + R @ V(px, 0.52, pz)
        m.box(p, (0.28, 1.04, 0.28), 31, 0, R)

    # Scale 59-story wireframe blueprint prism + slanted crown.
    m.box(V(cx, 0.12, cz) + R @ V(0, 2.75, 0), (1.76, 3.45, 1.76), 70, 0, R)
    m.box(V(cx, 0.12, cz) + R @ V(0, 4.68, -0.14), (1.78, 0.55, 1.55), 70, 0, R @ tilt(-0.55))
    _chevron_rods(m, V(cx, 0.12, cz), 0.90, 1.05, 4.45, R=R)

    # Spinning industrial wind-tunnel turbine fan angled at 45 degrees!
    fan_pos = V(cx - 2.95, 2.45, cz - 1.95)
    fan_dir = unit(V(1.0, 0.0, 0.75))
    Rf = align(fan_dir)
    m.shape(fan_pos, [0.95, 1.05, 1.05, 0.92], [0.0, 0.25, 0.75, 0.9], 65, 0, Rf, n=18)
    for b in range(5):
        ang = t * 9.5 + b * (2 * pi / 5)
        blade_dir = Rf @ V(cos(ang), 0.15, sin(ang))
        m.rod(fan_pos + fan_dir * 0.45, fan_pos + fan_dir * 0.45 + blade_dir * 0.82, 0.075, 48, n=6)

    # Large glowing RED 3D quartering wind vector arrows slamming the 45-degree corners!
    if wind_power > 0.02:
        for idx, h_y in enumerate((1.75, 2.80, 3.85)):
            cycle = (t * 1.65 + idx * 0.31) % 1.0
            travel = ease(0.0, 0.78, cycle)
            tail = V(cx - 2.95 + 1.05 * travel, h_y, cz - 1.65 + 0.80 * travel)
            tip = tail + V(1.45, -0.05, 1.10)
            _arrow_3d(m, tail, tip, radius=0.088, head_r=0.24, head_len=0.52, k=32, v=0)
            m.air.emit(tail + V(0.2, 0, 0.2), 0.11, 0.55 * (1 - cycle), 2, idx * 0.27)
        pulse = 0.65 + 0.35 * sin(t * 16.0)
        corner = V(cx, 0.12, cz) + R @ V(-0.92, 1.65, 0.92)
        m.ball(corner, 0.24 * wind_power * pulse, 32, 0, n=10, m=6)


def _analogy_cereal_box(m, t):
    """Build the cereal box on 4 midpoint pencils being toppled by a diagonal corner arrow (x=-21.5)."""
    tx, tz = -21.5, -0.3
    table_y = 0.82
    pencil_offsets = [(0.0, 0.48), (0.0, -0.48), (0.72, 0.0), (-0.72, 0.0)]
    topple = ease(50.25, 53.15, t)
    pencil_tilt = ease(50.45, 52.4, t)

    for idx, (px, pz) in enumerate(pencil_offsets):
        p_base = V(tx + px, table_y, tz + pz)
        Rp = rot(idx * 1.1) @ tilt(0.65 * pencil_tilt * (1 if idx % 2 == 0 else -1))
        m.rod(p_base, p_base + Rp @ V(0, 0.82, 0), 0.055, 46, n=8)
        m.rod(p_base + Rp @ V(0, 0.82, 0), p_base + Rp @ V(0, 0.90, 0), 0.058, 65, n=8)
        m.ball(p_base + Rp @ V(0, 0.94, 0), 0.056, 30, n=8, m=6)

    pivot = V(tx + 0.55, table_y + 0.95, tz + 0.35)
    box_center_rel = V(-0.55, 1.05, -0.35)
    Rb = rot(-0.72 * topple) @ roll(-1.38 * topple**1.4) @ tilt(0.42 * topple)
    drop_y = -0.78 * ease(51.4, 53.15, t)
    box_pos = pivot + V(0, drop_y, 0) + Rb @ box_center_rel
    m.box(box_pos, (1.50, 2.08, 0.96), 59, 0, Rb)

    push_in = ease(49.55, 50.65, t)
    if push_in > 0.02:
        arrow_start = V(tx - 2.35 + 1.05 * push_in, table_y + 2.35, tz - 1.55 + 0.85 * push_in)
        arrow_end = arrow_start + V(1.35, -0.10, 0.95)
        _arrow_3d(m, arrow_start, arrow_end, radius=0.088, head_r=0.24, head_len=0.52, k=32, v=0)


def _hurricane_vortex(m, t, appear):
    """Spinning 3D hurricane storm vortex offshore beside the Citicorp crown (Beat 2)."""
    if appear <= 0.02:
        return
    center = V(4.6, 12.6, -2.8)
    for r_idx in range(4):
        rad = 1.05 + r_idx * 0.72
        y_off = (r_idx - 1.5) * 0.45
        for j in range(10):
            a = j * (2 * pi / 10) + t * (2.6 - 0.35 * r_idx)
            p = center + V(rad * cos(a), y_off + 0.15 * sin(a * 2 + t), rad * sin(a) * 0.65)
            m.ball(p, (0.28 + 0.08 * r_idx) * appear, 60 if r_idx % 2 else 49, n=8, m=6)
    for k in range(3):
        a = t * 2.2 + k * (2 * pi / 3)
        p0 = center + V(2.7 * cos(a), -0.4 + 0.4 * k, 1.8 * sin(a))
        p1 = center + V(2.7 * cos(a + 0.7), -0.2 + 0.4 * k, 1.8 * sin(a + 0.7))
        _arrow_3d(m, p0, p1, radius=0.075 * appear, head_r=0.19 * appear, head_len=0.40 * appear, k=32, v=0)


def world(m):
    # Continuous stage floor: Blueprint deck (x <= 6.4) + Office checkered tile floor (x > 6.4).
    m.box(V(-9.5, -0.15, 0.0), (34.0, 0.30, 22.0), 41)
    m.box(V(11.8, -0.15, 0.0), (11.0, 0.30, 16.0), 31)

    # Static 59-story Citicorp Center & 4 midpoint pillars.
    _hero_citicorp_static(m)

    # Background Midtown Manhattan skyline silhouettes behind Citicorp Plaza (also blocks noon sky in Shot 2).
    for bx, bh, bw, bz in [
        (-5.2, 10.5, 2.6, -7.8),
        (-2.2, 8.8, 2.4, -8.5),
        (2.8, 9.6, 2.5, -8.2),
        (5.4, 11.2, 2.4, -7.8),
        (0.2, 13.0, 8.6, -11.5),
    ]:
        m.box(V(bx, bh / 2, bz), (bw, bh, 2.2), 25)

    # Industrial hazard curbs framing Citicorp Plaza & Wind-Tunnel zone.
    m.box(V(0.0, 0.06, 3.65), (6.8, 0.12, 0.36), 58)
    m.box(V(-11.5, 0.06, 2.55), (5.8, 0.12, 0.34), 58)

    # Glass partition wall between Citicorp Plaza (x=0) and Inspection Office (x=+11.5).
    px = 6.35
    m.box(V(px, 2.5, 0.0), (0.08, 5.0, 9.2), 49)
    for z in (-4.4, -1.5, 1.4, 4.4):
        m.rod(V(px, 0.0, z), V(px, 5.0, z), 0.06, 65, n=8)
    m.rod(V(px, 4.95, -4.4), V(px, 4.95, 4.4), 0.06, 65, n=8)

    # Inspection Office back wall, signs ("CITICORP" / "PASSED"), desk, and bolted-joint mockup.
    m.box(V(11.6, 2.8, -3.8), (10.4, 5.6, 0.35), 35)
    # k=37 reads along local Z -> rot(pi/2) faces +Z cleanly.
    m.box(V(11.3, 4.45, -3.55), (0.14, 0.68, 4.4), 37, 0, rot(pi / 2))
    m.box(V(11.4, 3.65, -3.55), (2.4, 0.60, 0.14), 50)
    # Telemetry monitor on office wall.
    m.box(V(11.4, 2.55, -3.55), (2.2, 1.15, 0.12), 45)

    # Inspection desk + oversized bolted joint mockup.
    m.box(V(11.4, 0.56, -0.55), (3.4, 1.12, 1.35), 44)
    m.box(V(11.4, 1.16, -0.55), (3.55, 0.08, 1.48), 65)
    m.box(V(11.4, 1.36, -0.55), (0.95, 0.24, 0.62), 65)
    for bx in (-0.28, 0.28):
        m.rod(V(11.4 + bx, 1.25, -0.55), V(11.4 + bx, 1.72, -0.55), 0.09, 48, n=8)
        m.box(V(11.4 + bx, 1.74, -0.55), (0.24, 0.12, 0.24), 48)

    # Wind-Tunnel Telemetry Screen & back backdrop at x=-11.5.
    m.box(V(-11.5, 2.9, -4.2), (16.0, 6.2, 0.35), 35)
    m.box(V(-9.5, 3.65, -3.85), (2.6, 1.55, 0.14), 45)

    # Analogy Workbench (x=-21.5) with hazard trim.
    m.box(V(-21.5, 0.41, -0.3), (4.6, 0.82, 2.8), 44)
    m.box(V(-21.5, 0.83, -0.3), (4.72, 0.08, 2.92), 58)


def animate(m, t):
    # --- Shared Hero Citicorp Tower dynamic plates at (0,0,0) ---
    if t < 18.40:
        plate_prog = ease(1.2, 5.2, t) * 0.65
        glow_p = 1.0 if t < 6.0 else 0.0
    elif t < 37.30:
        plate_prog = ease(33.2, 36.8, t)
        glow_p = 1.0 if t > 33.4 else 0.0
    elif t < 53.80:
        plate_prog = 0.2
        glow_p = 0.0
    else:
        plate_prog = 1.0
        glow_p = 0.35 * (1.0 - ease(54.0, 58.0, t))

    _hero_citicorp_dynamic(m, plate_progress=plate_prog, glow_plates=glow_p)

    # --- Shot-by-Shot Character Acting, Sparks, Hurricanes, Vectors & Props ---
    if t < 18.40:
        # Shot 1 (midnight_tower): LeMessurier & Welder at Citicorp base.
        point_up = gesture(t, 0.6, 6.5) + 0.5 * gesture(t, 9.0, 14.5)
        lem_expr = _blink(t, "surprised" if 14.0 < t < 18.4 else "determined")
        h_lem, H_lem = pose(
            m, t, lemessurier, V(-1.75, 0, 2.35), yaw=0.36,
            turn=0.14 * sin(t * 1.8) - 0.18 * gesture(t, 9.2, 13.8),
            nod=0.10 * gesture(t, 0.8, 5.5) - 0.18 * gesture(t, 13.0, 17.5),
            hands=[
                V(-1.45, 1.48 + 0.12 * sin(t * 3), 2.55),
                V(-0.98 + 0.25 * point_up, 1.65 + 0.72 * point_up, 2.48),
            ],
            id="lem_s1", expression=lem_expr,
        )
        m.rod(V(-1.45, 1.48 + 0.12 * sin(t * 3), 2.55), V(-1.15, 1.85 + 0.12 * sin(t * 3), 2.80), 0.055, 49, n=8)
        _sweat_drops(m, h_lem, H_lem, t, ease(14.5, 16.5, t))

        weld_on = 1.0 if t < 6.4 else 0.35
        torch_tip = V(0.28, 2.48, 2.46)
        pose(
            m, t, welder, V(1.38, 0, 2.35), yaw=-0.42,
            turn=-0.10 * sin(t * 2.2),
            nod=-0.12 * weld_on,
            hands=[
                V(1.02, 1.55, 2.42),
                V(0.68, 2.05 + 0.06 * sin(t * 14), 2.45),
            ],
            id="weld_s1", expression=_blink(t, "squint"),
        )
        m.rod(V(0.68, 2.05 + 0.06 * sin(t * 14), 2.45), torch_tip, 0.032, 65, n=6)
        if t < 6.8:
            _welding_sparks(m, torch_tip, t, intensity=1.0, seed_offset=1)
            m.uniforms["flash"] = 0.28 * (0.5 + 0.5 * sin(t * 31.0))
            m.uniforms["burst"] = torch_tip
        else:
            m.uniforms["flash"] = 0.0

        _hurricane_vortex(m, t, ease(13.2, 16.5, t))
        if t > 14.2:
            s_wind = ease(14.2, 15.8, t)
            for k in range(2):
                p0 = V(-4.2 + 0.6 * sin(t * 4 + k), 7.0 + 3.2 * k, -1.8)
                _arrow_3d(m, p0, p0 + V(2.4 * s_wind, -0.2, 1.8 * s_wind), radius=0.09, head_r=0.24, head_len=0.5, k=32, v=0)

    elif t < 37.30:
        # Shot 2 (office_secret): Official + Contractor in office AND LeMessurier + Welder across glass.
        laugh = gesture(t, 19.2, 24.5)
        brag = gesture(t, 25.3, 30.8)
        off_expr = _blink(t, "smile" if t < 30.5 else "surprised")
        con_expr = _blink(t, "smile" if t < 30.5 else "surprised")

        pose(
            m, t, official, V(9.95, 0, 0.35), yaw=0.22,
            turn=0.18 * sin(t * 2.5),
            nod=0.14 * sin(t * 10) * laugh,
            lean=-0.10 * laugh,
            hands=[
                V(9.55, 1.42 + 0.25 * laugh, 0.55),
                V(10.45, 1.55 + 0.35 * sin(t * 6) * laugh, 0.40),
            ],
            id="off_s2", expression=off_expr,
        )
        h_con, H_con = pose(
            m, t, contractor, V(12.65, 0, 0.20), yaw=-0.28,
            turn=-0.15 * sin(t * 2.1),
            nod=0.08 * sin(t * 5) * brag,
            hands=[
                V(12.05, 1.55 + 0.35 * brag, 0.10),
                V(13.05, 1.45, 0.45),
            ],
            id="con_s2", expression=con_expr,
        )
        if t > 28.0:
            crack_p = 0.5 + 0.5 * sin(t * 15.0)
            m.ball(V(11.4, 1.58, -0.55), 0.18 * crack_p, 32, 0, n=8, m=6)
            _sweat_drops(m, h_con, H_con, t, ease(29.0, 30.8, t))

        draft_g = gesture(t, 31.8, 36.8)
        pose(
            m, t, lemessurier, V(-1.75, 0, 2.35), yaw=0.36,
            turn=0.18 * sin(t * 2.4) * draft_g,
            nod=-0.12 * draft_g,
            hands=[
                V(-1.45, 1.45, 2.55),
                V(-0.92, 1.58 + 0.45 * draft_g, 2.48),
            ],
            id="lem_s2", expression=_blink(t, "determined"),
        )
        torch_tip2 = V(0.28, 2.48, 2.46)
        pose(
            m, t, welder, V(1.38, 0, 2.35), yaw=-0.42,
            turn=-0.08 * sin(t * 2.0),
            nod=-0.12,
            hands=[
                V(1.02, 1.55, 2.42),
                V(0.68, 2.05 + 0.06 * sin(t * 15), 2.45),
            ],
            id="weld_s2", expression=_blink(t, "squint"),
        )
        m.rod(V(0.68, 2.05 + 0.06 * sin(t * 15), 2.45), torch_tip2, 0.032, 65, n=6)
        if t > 33.0:
            _welding_sparks(m, torch_tip2, t, intensity=ease(33.0, 34.0, t), seed_offset=3)
            m.uniforms["flash"] = 0.28 * ease(33.0, 34.0, t) * (0.5 + 0.5 * sin(t * 29.0))
            m.uniforms["burst"] = torch_tip2
        else:
            m.uniforms["flash"] = 0.0

    elif t < 53.80:
        # Shot 3 (wind_analogy): Wind-Tunnel Prism (x=-11.5) + Analogy Cereal Box (x=-21.5).
        wind_pwr = ease(39.2, 43.2, t) * (1.0 - 0.5 * ease(45.5, 47.0, t))
        _wind_tunnel_prism(m, t, wind_power=wind_pwr)
        _analogy_cereal_box(m, t)

        lem_wt_expr = _blink(t, "surprised" if 40.5 < t < 45.2 else "determined")
        h_wt, H_wt = pose(
            m, t, lemessurier, V(-9.05, 0, 0.35), yaw=-0.42,
            turn=0.14 * sin(t * 2.1),
            nod=0.12 * gesture(t, 40.8, 44.5),
            hands=[
                V(-9.65, 1.65 + 0.35 * gesture(t, 38.2, 44.5), 0.10),
                V(-8.70, 1.42, 0.55),
            ],
            id="lem_s3", expression=lem_wt_expr,
        )
        _sweat_drops(m, h_wt, H_wt, t, ease(40.8, 43.8, t))

        lem_an_expr = _blink(t, "surprised" if t > 51.2 else "determined")
        h_an, H_an = pose(
            m, t, lemessurier, V(-19.15, 0, -0.55), yaw=-0.38,
            turn=-0.10 * sin(t * 1.9),
            nod=0.16 * gesture(t, 50.8, 53.4),
            hands=[
                V(-19.75, 1.68 + 0.38 * gesture(t, 47.0, 52.5), -0.35),
                V(-18.75, 1.44, -0.35),
            ],
            id="lem_s3b", expression=lem_an_expr,
        )
        _sweat_drops(m, h_an, H_an, t, ease(51.0, 53.2, t))
        m.uniforms["flash"] = 0.0

    else:
        # Shot 4 (dawn_save): Dawn breaks over reinforced Midtown tower.
        _wind_tunnel_prism(m, t, wind_power=0.0)
        pose(
            m, t, lemessurier, V(-1.75, 0, 2.35), yaw=0.30,
            turn=0.10 * sin(t * 1.6),
            nod=0.08 * gesture(t, 56.0, 60.0),
            hands=[
                V(-1.45, 1.42, 2.55),
                V(-1.05, 1.65 + 0.35 * gesture(t, 55.0, 60.5), 2.48),
            ],
            id="lem_s4", expression=_blink(t, "smile"),
        )
        pose(
            m, t, welder, V(1.38, 0, 2.35), yaw=-0.35,
            turn=-0.10 * sin(t * 1.5),
            nod=0.06 * sin(t * 2.5),
            hands=[
                V(1.02, 1.42, 2.50),
                V(1.68, 1.72 + 0.42 * gesture(t, 56.5, 61.0), 2.45),
            ],
            id="weld_s4", expression=_blink(t, "smile"),
        )
        m.uniforms["flash"] = 0.0

    if t < 18.4 or (37.3 <= t < 53.8):
        m.air.snow(m.eye, t, count=180, span=14)


# --- 4 Long Continuous Sweeping Shots (only 3 cuts across 61.8 s) ---
shot1 = Shot(
    "midnight_tower",
    0.0,
    [
        (-2.2, (-0.5, 2.9, 11.4), (-0.1, 2.6, 1.2), 58, -1.0),
        (1.8, (0.2, 3.05, 10.6), (-0.1, 2.7, 1.3), 57, 0.2),
        (6.8, (-2.6, 5.2, 13.8), (0.3, 6.0, 0.2), 59, 1.2),
        (12.2, (-5.4, 7.2, 17.8), (0.9, 7.6, -0.6), 60, 1.0),
        (16.6, (-4.8, 7.0, 18.0), (1.1, 7.3, -0.8), 60, -0.5),
        (20.8, (-3.4, 6.4, 17.2), (1.3, 6.6, -0.8), 59, -1.0),
    ],
    light="night",
    shadow=((0, 2, 0), 22),
    sd=0.52,
    fast=((5.4, 8.2),),
    rim=1.25,
)

shot2 = Shot(
    "office_secret",
    18.40,
    [
        (17.2, (11.2, 2.45, 9.8), (11.3, 2.05, -0.4), 58, -0.8),
        (21.8, (10.7, 2.35, 9.2), (11.1, 2.05, -0.5), 57, 0.8),
        (27.5, (11.9, 2.45, 9.4), (11.4, 2.05, -0.4), 57, 1.2),
        (31.2, (7.6, 2.60, 10.4), (6.0, 2.15, 0.2), 58, -1.2),
        (34.2, (0.4, 2.75, 11.2), (-0.1, 2.40, 1.2), 58, -0.8),
        (38.6, (-1.2, 2.90, 10.8), (-0.2, 2.45, 1.3), 57, 0.4),
    ],
    light="noon",
    shadow=((6, 1, 0), 24),
    sd=0.50,
    fast=((31.2, 33.8),),
    rim=1.05,
)

shot3 = Shot(
    "wind_analogy",
    37.30,
    [
        (36.0, (-10.4, 3.35, 11.2), (-10.6, 2.45, -0.2), 59, -1.0),
        (40.8, (-9.8, 3.45, 10.4), (-10.6, 2.50, -0.2), 58, 1.5),
        (44.2, (-10.8, 3.15, 11.0), (-10.7, 2.40, -0.2), 59, -1.8),
        (46.8, (-20.0, 2.95, 10.4), (-20.5, 2.15, -0.3), 58, 1.0),
        (50.2, (-20.7, 2.85, 9.8), (-20.6, 2.10, -0.3), 57, 1.6),
        (54.8, (-20.2, 2.70, 9.3), (-20.5, 2.00, -0.3), 57, 2.2),
    ],
    light="night",
    shadow=((-16, 2, 0), 24),
    sd=0.46,
    fast=((44.8, 47.2),),
    rim=1.25,
)

shot4 = Shot(
    "dawn_save",
    53.80,
    [
        (51.8, (4.0, 6.2, 13.8), (0.0, 4.8, 0.2), 59, 1.2),
        (55.4, (1.8, 4.3, 12.6), (-0.1, 3.8, 0.7), 58, 0.5),
        (58.8, (-0.2, 3.4, 12.0), (-0.1, 3.4, 1.1), 58, -0.3),
        (63.6, (-2.6, 3.2, 11.8), (-0.2, 3.2, 1.2), 58, -1.0),
    ],
    light="dawn",
    shadow=((0, 2, 0), 22),
    sd=0.52,
    rim=1.15,
)

CUES = (
    [(0.3, "crack"), (1.2, "click"), (2.1, "crack"), (3.1, "thump"), (4.2, "crack"), (5.3, "click")]
    + [(6.0, "pass"), (13.6, "wind"), (15.5, "rumble"), (18.4, "pass")]
    + [(20.6, "click"), (28.1, "chime"), (31.4, "pass"), (33.5, "crack"), (34.7, "crack"), (35.8, "thump")]
    + [(37.3, "pass"), (38.3, "wind"), (40.4, "rumble"), (42.8, "thump"), (45.3, "pass"), (50.3, "wind"), (52.9, "thump")]
    + [(53.8, "pass"), (55.6, "thump"), (59.5, "chime")]
)

scene = Scene(
    length=61.8,
    fps=30,
    shots=[shot1, shot2, shot3, shot4],
    world=world,
    animate=animate,
    cast=CAST,
    cues=CUES,
    signs=SIGNS,
    shader=SHADER,
)
