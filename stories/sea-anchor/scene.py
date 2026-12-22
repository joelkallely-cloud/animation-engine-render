"""The Captain Who Intentionally Sank His Own Ship's Anchor (56.6s Short).

Shots (4 long continuous sweeping shots, 3 cuts total):
  rogue_swell        0.00-19.90  Beats 1-3: Rogue sine crest slams Hero Cargo Ship -> Captain cuts thrust ->
                                 wide side-profile physics diagram with red bow-burying vectors -> Mate umbrella joke.
  speed_vs_anchor   19.90-40.30  Beats 4-6: Rival Fast Vessel guns engines -> fast lateral cutaway sweep left to
                                 Hero Ship sinking orange parachute sea anchor + green slope vectors -> sweep right
                                 as Rival plows into trough and red shear vectors snap the hull in two.
  wave_tank_analogy 40.30-49.10  Beat 7: Captain on stationary catwalk beside transparent Wave Tank comparing
                                 pushed nose-diving toy boat vs. trailing-thread boat riding the sine slope.
  dawn_physics      49.10-56.60  Beat 8: Warm dawn orbital sweep over Hero Ship riding smooth sine crests above
                                 its submerged sea anchor with balanced green vectors.
"""

from math import atan, cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture, turn
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, align, ease, eye3, lerp, roll, rot, sat, tilt, unit
from engine.scene import Scene

SHADER = (Path(__file__).parent / "ocean_physics.glsl").read_text(encoding="utf-8")


def _spec(name, style, body, clothes, hair="#1c1624", hat="#101d33", expression="smile"):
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


captain = _spec("Captain", "flat", "#162844", "#f2f4f8", hair="#6e7785", hat="#101d33", expression="determined")
mate = _spec("Mate", "knit", "#3d4959", "#e06d2b", hair="#2a2120", hat="#d95f28", expression="squint")
crew = _spec("Crew", "plain", "#35465c", "#eab82e", hair="#261d1c", expression="surprised")
rival = _spec("Rival", "bowler", "#7a1f28", "#f5efe6", hat="#2b1e24", expression="smile")
CAST = (captain, mate, crew, rival)

SIGNS = ("SEA ANCHOR", "CUT THRUST", "SHEAR LOAD")


def _blink(t, base_expr, period=3.4):
    phase = t % period
    return "blink" if 0.08 < phase < 0.20 else base_expr


def _sweat_drops(m, head, H, t, active):
    if active <= 0.05:
        return
    for j in range(2):
        age = (t * 1.5 + j * 0.5) % 1.0
        drop_pos = head + H @ V(0.52 + 0.14 * age + 0.06 * j, 0.34 - 0.26 * age**2, 0.22)
        s = (1.0 - age) * active
        if s > 0.1:
            m.ball(drop_pos, (0.048 * s, 0.075 * s, 0.048 * s), 49, n=8, m=6)


def _arrow_3d(m, start, end, radius=0.075, head_r=0.22, head_len=0.46, k=32, v=0):
    delta = end - start
    length = float(np.linalg.norm(delta))
    if length < 0.06:
        return
    d = delta / length
    hl = min(head_len, length * 0.45)
    shaft_end = end - d * hl
    m.rod(start, shaft_end, radius, k, v, n=10)
    m.shape(shaft_end, [0.001, head_r, 0.001], [0.0, 0.01, hl], k, v, align(d), n=12)


def _wave_params(t):
    calm = ease(48.8, 52.0, t)
    amp = lerp(0.95, 0.52, calm)
    kw = 0.52
    spd = lerp(1.55, 0.95, calm)
    return amp, kw, spd


def _wave_y(x, t):
    amp, kw, spd = _wave_params(t)
    ph = kw * x + spd * t
    y = 1.55 + amp * np.sin(ph) + 0.14 * amp * np.sin(2.0 * ph)
    # Towering rogue wave slamming the Hero Ship foredeck at the start (0-6s).
    rogue_fade = 1.0 - ease(3.8, 7.6, t)
    if rogue_fade > 0.005:
        xc = 1.75 - 0.65 * t
        y = y + 1.05 * rogue_fade * np.exp(-((x - xc) / 2.2) ** 2)
    return y


def _wave_slope(x, t):
    eps = 0.08
    return atan(float(_wave_y(x + eps, t) - _wave_y(x - eps, t)) / (2.0 * eps))


def _ocean_cutaway(m, t):
    """Build dynamic 3D sine-wave ocean cutaway + glowing cyan side-profile crest curve."""
    xs = np.linspace(-20.0, 24.0, 80)
    ys = _wave_y(xs, t)
    # Cutaway cross-section slice right behind hull center (exposes underwater keel, sea anchor & vectors).
    z_front = -0.25
    y_bot = np.full_like(xs, -3.80)
    grid_front = np.stack(
        [
            np.stack([xs, y_bot, np.full_like(xs, z_front)], axis=1),
            np.stack([xs, ys, np.full_like(xs, z_front)], axis=1),
        ],
        axis=0,
    )
    n_front = np.zeros_like(grid_front)
    n_front[:, :, 2] = 1.0
    m.add(grid_front, 49, n=n_front, closed=False)

    # Top 3D ocean surface from z = -2.8 to -0.25.
    zs = np.linspace(-2.8, z_front, 5)
    X, Z = np.meshgrid(xs, zs)
    Y = _wave_y(X, t) + 0.07 * np.sin(Z * 1.4 - t * 2.0)
    Y[-1, :] = ys
    m.add(np.stack([X, Y, Z], axis=2), 49, closed=False)

    # Glowing electric-cyan sine-wave profile ribbon in foreground physics diagram plane.
    z_rib = 0.96
    ribbon = np.stack(
        [
            np.stack([xs, ys - 0.06, np.full_like(xs, z_rib)], axis=1),
            np.stack([xs, ys + 0.06, np.full_like(xs, z_rib)], axis=1),
        ],
        axis=0,
    )
    n_rib = np.zeros_like(ribbon)
    n_rib[:, :, 2] = 1.0
    m.add(ribbon, 55, n=n_rib, closed=False)

    # Horizontal waterline datum axis on the cutaway slice.
    m.rod(V(-20.0, 1.55, z_front + 0.03), V(24.0, 1.55, z_front + 0.03), 0.025, 55, n=6)


def _deck_pose(m, t, spec, origin, R_ship, local_pos, yaw=0.0, **kwargs):
    """Pose a character on a moving ship deck without false world-static foot slip."""
    world_o = origin + R_ship @ local_pos
    A_char = R_ship @ rot(yaw)
    feet = [(world_o + A_char @ V(0.194 * d, 0, 0.056 * d), None, A_char) for d in (-1, 1)]
    # Transform optional world hands if not already passed
    return pose(m, t, spec, world_o, yaw=yaw, feet=feet, **kwargs)


def _hero_ship(m, t, anchor_deploy, green_vectors, red_bow_warn):
    """Hero Cargo Ship at x=0.0 with bridge, containers, telegraph, and submerged sea anchor."""
    xc = 0.0
    yc = float(_wave_y(xc, t)) - 0.22
    slope = _wave_slope(xc, t)
    # Smoothly tracks the wave slope when engines are cut; gentle roll wobble on rogue hit.
    roll_ang = 0.78 * slope + 0.09 * sin(t * 2.8) * (1.0 - ease(5.0, 9.0, t))
    origin = V(xc, yc, 0.0)
    Rs = roll(roll_ang)

    def box(lp, size, k, c=0, lr=eye3):
        m.box(origin + Rs @ lp, size, k, c, Rs @ lr)

    # Keel + Lower red anti-fouling hull + Steel main hull + Bow prow.
    box(V(0.0, -0.05, 0.0), (5.5, 0.65, 1.85), 32)
    box(V(0.0, 0.50, 0.0), (5.8, 0.62, 1.95), 70)
    box(V(0.0, 0.84, 0.0), (5.95, 0.14, 2.02), 58)
    # Angled bow prow facing +X
    box(V(2.85, 0.45, 0.0), (1.15, 0.88, 1.55), 70, 0, roll(0.42))
    box(V(2.75, -0.05, 0.0), (0.95, 0.55, 1.45), 32, 0, roll(0.35))

    # Cargo containers on foredeck
    box(V(0.55, 1.24, 0.0), (1.25, 0.66, 1.45), 59)
    box(V(1.88, 1.22, 0.0), (1.15, 0.62, 1.38), 47)
    box(V(1.22, 1.88, 0.0), (1.18, 0.58, 1.32), 35)

    # Aft Wheelhouse Bridge (deck floor at y_local = 0.92; upper bridge roof at 2.35)
    box(V(-1.75, 1.45, 0.0), (1.85, 1.10, 1.65), 70)
    box(V(-1.75, 2.02, 0.0), (2.05, 0.14, 1.80), 31)
    # Bridge roof awning behind characters (open front toward +Z so Captain & Mate are clearly lit)
    box(V(-1.75, 2.15, -0.72), (1.80, 1.35, 0.22), 35)
    box(V(-1.75, 3.35, -0.15), (1.95, 0.16, 1.45), 31)
    # Mast & radar bar
    m.rod(origin + Rs @ V(-1.75, 3.40, -0.2), origin + Rs @ V(-1.75, 4.35, -0.2), 0.045, 65, n=8)
    m.box(origin + Rs @ V(-1.75, 4.25, -0.2), (0.75, 0.08, 0.14), 48, 0, Rs @ rot(t * 2.5))

    # Engine Telegraph console on bridge deck (cuts from full ahead to zero in 1.2..2.8s)
    tele_base = origin + Rs @ V(-0.95, 2.10, 0.45)
    m.rod(tele_base, tele_base + Rs @ V(0, 0.58, 0), 0.04, 48, n=8)
    lever_ang = lerp(-0.55, 0.05, ease(1.2, 2.8, t))
    m.rod(tele_base + Rs @ V(0, 0.58, 0), tele_base + Rs @ (V(0, 0.58, 0) + roll(lever_ang) @ V(0, 0.36, 0)), 0.025, 32, n=6)

    # In-world telemetry screen mounted on bridge side
    box(V(-1.75, 1.45, 0.86), (1.25, 0.68, 0.08), 45)

    # Rogue wave spray bursting over foredeck in Beat 1
    if t < 6.5:
        for j in range(10):
            age = (t * 1.4 + j * 0.11) % 1.0
            sp = origin + Rs @ V(1.8 - 1.6 * age, 1.1 + 1.5 * age - 2.8 * age**2, 0.6 * cos(j * 1.7))
            m.air.emit(sp, 0.14 * (1 - 0.5 * age), 0.55 * (1 - age), 1, j * 0.17)

    # Submerged Parachute Sea Anchor / Drogue visible inside the ocean cutaway!
    if anchor_deploy > 0.02:
        stern = origin + Rs @ V(-2.55, 0.25, 0.65)
        anchor_target = V(-3.35, 0.30 + 0.14 * sin(t * 1.6), 0.72)
        anchor_pos = lerp(stern + V(0, 0.3, 0), anchor_target, anchor_deploy)
        m.rod(stern, anchor_pos, 0.036, 65, n=8)
        R_chute = align(unit(stern - anchor_pos))
        chute_s = anchor_deploy
        m.shape(
            anchor_pos,
            [0.01, 0.58 * chute_s, 0.85 * chute_s, 0.92 * chute_s],
            [0.0, 0.26, 0.65, 0.90],
            59,
            0,
            R_chute,
            n=16,
        )
        for ang_i in range(4):
            a = ang_i * (pi / 2)
            rim_pt = anchor_pos + R_chute @ V(0.78 * chute_s * cos(a), 0.86, 0.78 * chute_s * sin(a))
            m.rod(anchor_pos + unit(stern - anchor_pos) * 1.40, rim_pt, 0.018, 48, n=6)

    # Animated RED warning vectors (Beat 2: plunging into steep swell if powered forward)
    if red_bow_warn > 0.02:
        for idx, dx in enumerate((1.55, 2.75)):
            cyc = (t * 1.5 + idx * 0.45) % 1.0
            p0 = origin + Rs @ V(dx + 0.4 * cyc, 2.85 - 0.5 * cyc, 1.05)
            p1 = p0 + V(1.15, -1.85, 0.0) * red_bow_warn
            _arrow_3d(m, p0, p1, radius=0.105, head_r=0.28, head_len=0.56, k=32)

    # Animated GREEN physics vectors (Beat 5 & Beat 8: Buoyancy Lift + Sea-Anchor Drag Equilibrium)
    if green_vectors > 0.02:
        pulse = 0.88 + 0.12 * sin(t * 6.0)
        for bx in (-1.1, 1.4):
            p0 = origin + Rs @ V(bx, -0.55, 1.05)
            p1 = p0 + (Rs @ V(0.0, 2.15 * green_vectors * pulse, 0.0))
            _arrow_3d(m, p0, p1, radius=0.105, head_r=0.28, head_len=0.56, k=56)
        if anchor_deploy > 0.4:
            drag_start = V(-3.1, 0.30, 1.05)
            drag_end = drag_start + V(-1.85 * green_vectors * pulse, 0.0, 0.0)
            _arrow_3d(m, drag_start, drag_end, radius=0.105, head_r=0.28, head_len=0.56, k=56)

    return origin, Rs


def _rival_ship(m, t, plunge, snap):
    """Rival Fast Vessel at x=+15.0: sleek hull that charges into trough and snaps in half."""
    xr = 15.0
    yr = float(_wave_y(xr, t)) + 0.10 - 0.80 * plunge - 0.38 * snap
    slope = _wave_slope(xr, t)
    base_pitch = lerp(0.55 * slope + 0.08 * sin(t * 4.5), -0.45, plunge)
    origin = V(xr, yr, 0.0)

    # Two articulated hull halves meeting at x_local = 0
    for side, sgn in (("aft", -1), ("fwd", 1)):
        extra_ang = (0.38 * snap) if sgn < 0 else (-0.56 * snap)
        R_half = roll(base_pitch + extra_ang)
        gap = 0.28 * snap * sgn
        pivot = origin + V(gap, -0.16 * snap, 0.0)
        cx = 1.45 * sgn
        m.box(pivot + R_half @ V(cx, 0.15, 0.0), (2.75, 0.85, 1.65), 71, 0, R_half)
        m.box(pivot + R_half @ V(cx, 0.64, 0.0), (2.82, 0.14, 1.72), 58, 0, R_half)
        if sgn > 0:
            m.box(pivot + R_half @ V(2.75, 0.22, 0.0), (1.05, 0.72, 1.25), 71, 0, R_half @ roll(0.45))
        else:
            m.box(pivot + R_half @ V(-1.45, 1.15, 0.0), (1.55, 0.95, 1.45), 71, 0, R_half)
            m.box(pivot + R_half @ V(-1.45, 1.66, 0.0), (1.75, 0.12, 1.55), 31, 0, R_half)
            m.box(pivot + R_half @ V(-1.45, 1.15, 0.76), (1.10, 0.56, 0.08), 45, 0, R_half)

    R_aft = roll(base_pitch + 0.38 * snap)
    if snap < 0.4:
        for j in range(8):
            age = (t * 2.2 + j * 0.12) % 1.0
            wp = origin + R_aft @ V(-2.95 - 1.4 * age, 0.25 + 0.6 * age, 0.35 * sin(j * 2.1))
            m.air.emit(wp, 0.14 * (1 - 0.5 * age), 0.55 * (1 - age), 1, j * 0.21)

    # Massive RED slamming & shear vectors snapping the hull in Beat 6
    if plunge > 0.15 or snap > 0.05:
        strength = sat(max(plunge, snap))
        p0 = origin + V(1.65, 2.75, 1.08)
        _arrow_3d(m, p0, p0 + V(0.75, -1.95 * strength, 0.0), radius=0.11, head_r=0.30, head_len=0.58, k=32)
        if snap > 0.05:
            _arrow_3d(m, origin + V(-0.45, 2.65, 1.08), origin + V(-0.45, 0.85, 1.08), radius=0.11, head_r=0.30, head_len=0.56, k=32)
            _arrow_3d(m, origin + V(0.45, -1.05, 1.08), origin + V(0.45, 0.85, 1.08), radius=0.11, head_r=0.30, head_len=0.56, k=32)
            m.air.powder(origin + V(0, 0.7, 0.6), sat(snap * 1.15 - 0.05), size=1.55)

    return origin, R_aft


def _analogy_tank(m, t):
    """Elevated side-profile Wave Tank at x=-13.0 demonstrating pushed nose-dive vs trailing thread."""
    tx = -13.0
    tank_y = 2.05
    xs = np.linspace(tx - 2.2, tx + 2.2, 48)
    ys = tank_y + 0.55 + 0.26 * np.sin(1.55 * (xs - tx) + 2.4 * t)
    grid = np.stack(
        [
            np.stack([xs, np.full_like(xs, tank_y), np.full_like(xs, 0.82)], axis=1),
            np.stack([xs, ys, np.full_like(xs, 0.82)], axis=1),
        ],
        axis=0,
    )
    nf = np.zeros_like(grid)
    nf[:, :, 2] = 1.0
    m.add(grid, 49, n=nf, closed=False)
    rib = np.stack(
        [
            np.stack([xs, ys - 0.035, np.full_like(xs, 0.85)], axis=1),
            np.stack([xs, ys + 0.035, np.full_like(xs, 0.85)], axis=1),
        ],
        axis=0,
    )
    m.add(rib, 55, n=nf, closed=False)

    # Left toy boat (pushed forward -> nose-dives under crest!)
    dive = ease(43.2, 45.4, t) * (1.0 - 0.3 * ease(47.2, 49.0, t))
    x1 = tx - 1.30 + 0.44 * dive
    y1 = tank_y + 0.58 + 0.26 * sin(1.55 * (x1 - tx) + 2.4 * t) - 0.46 * dive
    R1 = roll(-0.78 * dive + 0.15 * sin(2.4 * t) * (1 - dive))
    p1 = V(x1, y1, 0.25)
    m.box(p1, (0.86, 0.28, 0.42), 32, 0, R1)
    m.box(p1 + R1 @ V(-0.10, 0.22, 0), (0.34, 0.22, 0.30), 31, 0, R1)
    if dive > 0.05:
        _arrow_3d(m, p1 + V(-0.80, 0.72, 0.38), p1 + V(0.32, -0.18, 0.38), radius=0.065, head_r=0.18, head_len=0.36, k=32)

    # Right toy boat (trailing thread sea anchor -> rides the wave slope!)
    ride = ease(45.3, 48.2, t)
    x2 = tx + 1.15
    y2 = tank_y + 0.62 + 0.26 * sin(1.55 * (x2 - tx) + 2.4 * t)
    slope2 = atan(0.26 * 1.55 * cos(1.55 * (x2 - tx) + 2.4 * t))
    R2 = roll(0.85 * slope2)
    p2 = V(x2, y2, 0.25)
    m.box(p2, (0.86, 0.28, 0.42), 47, 0, R2)
    m.box(p2 + R2 @ V(-0.10, 0.22, 0), (0.34, 0.22, 0.30), 31, 0, R2)
    cone_p = V(x2 - 0.88, tank_y + 0.24, 0.25)
    m.rod(p2 + R2 @ V(-0.42, 0.04, 0), cone_p, 0.015, 65, n=6)
    m.shape(cone_p, [0.005, 0.16, 0.20], [0.0, 0.15, 0.24], 59, 0, align(unit(p2 - cone_p)), n=10)
    if ride > 0.05:
        _arrow_3d(m, p2 + V(0, -0.35, 0.38), p2 + R2 @ V(0, 1.05 * ride, 0.38), radius=0.065, head_r=0.18, head_len=0.36, k=56)


def world(m):
    # Continuous side-profile maritime blueprint wall behind all 3 zones (x = -22 .. +26, y = -6 .. +14).
    m.box(V(2.0, 4.0, -3.6), (48.0, 20.0, 0.35), 41)
    # Deep sea-floor bed beneath the ocean cutaway (prevents any sky leak below horizon).
    m.box(V(2.0, -4.4, -0.4), (48.0, 1.4, 8.2), 41)

    # Stationary Wave-Tank Platform & Catwalk at x = -14.0 (y = 1.65 fixed ground for held feet!).
    m.box(V(-14.0, -0.60, 0.1), (8.6, 4.50, 3.8), 41)
    m.box(V(-14.0, 1.68, 0.1), (8.7, 0.12, 3.9), 58)
    # Wave Tank Stand & Glass Frame (x = -13.0)
    m.box(V(-13.0, 1.88, 0.25), (4.8, 0.34, 1.4), 65)
    for px in (-15.25, -10.75):
        m.rod(V(px, 2.05, 0.86), V(px, 3.55, 0.86), 0.045, 65, n=8)
    m.rod(V(-15.25, 3.55, 0.86), V(-10.75, 3.55, 0.86), 0.04, 65, n=8)
    m.box(V(-13.0, 5.25, -2.0), (0.14, 0.65, 3.8), 37, 0, rot(pi / 2))
    m.box(V(-13.0, 4.10, -2.4), (2.4, 1.15, 0.12), 45)

    # Distant storm horizon silhouettes behind ocean cutaway.
    for sx, sy, sw in [(-6.0, 6.8, 10.0), (8.0, 7.2, 12.0), (19.0, 6.6, 9.0)]:
        m.box(V(sx, sy / 2, -4.4), (sw, sy, 0.4), 25)


def animate(m, t):
    _ocean_cutaway(m, t)

    # Determine Hero Ship & Rival Ship animation states across the 4 continuous shots
    if t < 19.90:
        anchor_p = 0.0
        green_p = 0.0
        red_warn = ease(8.8, 13.8, t) * (1.0 - ease(14.0, 15.2, t))
        rival_plunge = 0.0
        rival_snap = 0.0
    elif t < 40.30:
        anchor_p = ease(28.0, 30.8, t)
        green_p = ease(29.2, 31.6, t) * (1.0 - 0.5 * ease(33.5, 35.0, t))
        red_warn = 0.0
        rival_plunge = ease(34.8, 37.0, t)
        rival_snap = ease(37.2, 39.4, t)
    elif t < 49.10:
        anchor_p = 1.0
        green_p = 1.0
        red_warn = 0.0
        rival_plunge = 1.0
        rival_snap = 1.0
    else:
        anchor_p = 1.0
        green_p = ease(49.2, 51.0, t)
        red_warn = 0.0
        rival_plunge = 1.0
        rival_snap = 1.0

    hero_o, hero_R = _hero_ship(m, t, anchor_p, green_p, red_warn)
    rival_o, rival_R = _rival_ship(m, t, rival_plunge, rival_snap)
    _analogy_tank(m, t)

    # --- Shot-by-Shot Cast Staging (every cast member clearly visible above 0.58H) ---
    if t < 19.90:
        # Shot 1 (rogue_swell): Captain, Mate, Crew on Hero Ship bridge & foredeck.
        cut_g = gesture(t, 1.0, 5.2)
        cap_expr = _blink(t, "determined" if t < 14.5 else "squint")
        _deck_pose(
            m, t, captain, hero_o, hero_R, V(-1.45, 2.09, 0.32), yaw=0.22,
            turn=0.14 * sin(t * 1.6),
            nod=-0.10 * cut_g,
            hands=[
                hero_o + hero_R @ V(-1.12, 2.85 + 0.32 * cut_g, 0.45),
                hero_o + hero_R @ V(-1.78, 2.75, 0.42),
            ],
            id="cap_s1", expression=cap_expr,
        )

        joke_g = gesture(t, 15.0, 19.5)
        mate_expr = _blink(t, "squint" if t < 15.0 else "smile")
        _deck_pose(
            m, t, mate, hero_o, hero_R, V(-2.22, 2.09, 0.32), yaw=0.28,
            turn=-0.12 * joke_g,
            nod=0.14 * sin(t * 9.0) * joke_g,
            hands=[
                hero_o + hero_R @ V(-2.55, 2.72, 0.45),
                hero_o + hero_R @ V(-1.88, 2.88 + 0.45 * joke_g, 0.52),
            ],
            id="mate_s1", expression=mate_expr,
        )
        # Inverted cartoon umbrella prop for Beat 3 joke line!
        if joke_g > 0.05:
            umb_hand = hero_o + hero_R @ V(-1.88, 2.88 + 0.45 * joke_g, 0.52)
            Ru = hero_R @ roll(-0.22 * joke_g) @ tilt(0.15)
            m.rod(umb_hand, umb_hand + Ru @ V(0, 1.18, 0), 0.028, 48, n=6)
            m.shape(umb_hand + Ru @ V(0, 1.18, 0), [0.02, 0.52 * joke_g, 0.68 * joke_g], [0.0, 0.14, 0.34], 32, 0, Ru, n=14)

        _deck_pose(
            m, t, crew, hero_o, hero_R, V(-0.15, 0.91, 0.35), yaw=0.18,
            turn=0.16 * sin(t * 2.4),
            lean=-0.14 * gesture(t, 0.2, 4.5),
            id="crew_s1", expression=_blink(t, "surprised"),
        )

    elif t < 40.30:
        # Shot 2 (speed_vs_anchor): Rival Captain on Rival Ship AND Captain/Mate/Crew on Hero Ship.
        h_riv, H_riv = _deck_pose(
            m, t, rival, rival_o, rival_R, V(-1.45, 1.72, 0.28), yaw=-0.22,
            turn=0.14 * sin(t * 2.0),
            nod=0.14 * gesture(t, 36.5, 39.8),
            hands=[
                rival_o + rival_R @ V(-1.85, 2.48 + 0.32 * gesture(t, 20.5, 25.5), 0.35),
                rival_o + rival_R @ V(-1.05, 2.52 + 0.42 * gesture(t, 35.5, 39.5), 0.35),
            ],
            id="riv_s2", expression=_blink(t, "surprised" if t > 35.2 else "smile"),
        )
        _sweat_drops(m, h_riv, H_riv, t, ease(35.8, 38.0, t))

        drop_g = gesture(t, 28.0, 32.8)
        _deck_pose(
            m, t, captain, hero_o, hero_R, V(-1.45, 2.09, 0.32), yaw=0.22,
            turn=0.10 * sin(t * 1.8),
            nod=-0.10 * drop_g,
            hands=[
                hero_o + hero_R @ V(-1.05, 2.82 + 0.36 * drop_g, 0.45),
                hero_o + hero_R @ V(-1.82, 2.74, 0.42),
            ],
            id="cap_s2", expression=_blink(t, "determined"),
        )
        _deck_pose(
            m, t, mate, hero_o, hero_R, V(-2.22, 2.09, 0.32), yaw=0.28,
            lean=-0.12 * drop_g,
            id="mate_s2", expression=_blink(t, "surprised" if t < 32.5 else "smile"),
        )
        _deck_pose(
            m, t, crew, hero_o, hero_R, V(-0.15, 0.91, 0.35), yaw=0.18,
            lean=-0.10 * drop_g,
            id="crew_s2", expression=_blink(t, "surprised" if t < 32.5 else "smile"),
        )

    elif t < 49.10:
        # Shot 3 (wave_tank_analogy): Captain stands PLANTED on stationary catwalk (held > 0, max_px < 2!).
        point_g = gesture(t, 41.4, 48.4)
        pose(
            m, t, captain, V(-16.15, 1.74, 0.45), yaw=0.36,
            turn=turn(t, 42.5, 46.2, 0.05, 0.22),
            nod=0.06 * sin(t * 2.2),
            hands=[
                V(-16.55, 2.48, 0.55),
                V(-15.55, 2.68 + 0.35 * point_g, 0.60),
            ],
            id="cap_tank", expression=_blink(t, "determined"),
        )

    else:
        # Shot 4 (dawn_physics): Dawn breaks over stabilized Hero Ship with Captain, Mate & Crew proud.
        calm_g = gesture(t, 50.0, 55.8)
        _deck_pose(
            m, t, captain, hero_o, hero_R, V(-1.45, 2.09, 0.32), yaw=0.22,
            turn=0.08 * sin(t * 1.4),
            hands=[
                hero_o + hero_R @ V(-1.05, 2.86 + 0.35 * calm_g, 0.45),
                hero_o + hero_R @ V(-1.82, 2.75, 0.42),
            ],
            id="cap_s4", expression=_blink(t, "smile"),
        )
        _deck_pose(
            m, t, mate, hero_o, hero_R, V(-2.22, 2.09, 0.32), yaw=0.26,
            id="mate_s4", expression=_blink(t, "smile"),
        )
        _deck_pose(
            m, t, crew, hero_o, hero_R, V(-0.15, 0.91, 0.35), yaw=0.18,
            id="crew_s4", expression=_blink(t, "smile"),
        )

    # Storm sea spray & mist particles in Shots 1-2
    if t < 40.30:
        m.air.snow(m.eye, t, count=150, span=14)


# --- 4 Long Continuous Sweeping Shots (only 3 cuts across 56.6 s) ---
shot1 = Shot(
    "rogue_swell",
    0.0,
    [
        (-1.8, (-0.5, 4.1, 13.0), (-0.4, 3.25, 0.2), 59, -1.0),
        (2.4, (-0.2, 4.2, 12.6), (-0.2, 3.30, 0.2), 58, 0.6),
        (7.8, (1.2, 4.4, 13.6), (0.3, 2.70, 0.2), 59, 1.2),
        (13.2, (1.8, 4.4, 13.8), (0.4, 2.65, 0.2), 59, 0.5),
        (16.8, (-0.8, 4.2, 11.8), (-0.9, 3.35, 0.3), 58, -1.0),
        (21.2, (-1.1, 4.1, 11.6), (-1.1, 3.35, 0.3), 58, -1.2),
    ],
    light="night",
    shadow=((0, 2, 0), 22),
    sd=0.50,
    fast=((5.6, 8.6),),
    rim=1.30,
)

shot2 = Shot(
    "speed_vs_anchor",
    19.90,
    [
        (18.5, (14.1, 3.85, 12.4), (14.6, 2.45, 0.1), 58, -1.0),
        (22.5, (14.5, 3.75, 11.8), (14.7, 2.45, 0.1), 58, 0.8),
        (26.2, (13.8, 3.70, 12.0), (13.8, 2.40, 0.1), 58, 0.2),
        (29.2, (-0.8, 3.55, 13.0), (-0.9, 2.35, 0.2), 59, -1.5),
        (33.2, (-1.1, 3.50, 13.0), (-1.0, 2.35, 0.2), 59, -1.0),
        (35.8, (14.3, 3.65, 12.2), (14.6, 2.25, 0.1), 58, 1.5),
        (38.8, (14.8, 3.35, 11.4), (14.8, 2.05, 0.1), 58, -1.8),
        (41.5, (14.9, 3.30, 11.2), (14.8, 2.00, 0.1), 58, -2.0),
    ],
    light="night",
    shadow=((7, 2, 0), 26),
    sd=0.46,
    fast=((26.4, 29.0), (33.4, 35.8)),
    rim=1.30,
)

shot3 = Shot(
    "wave_tank_analogy",
    40.30,
    [
        (38.0, (-14.8, 3.85, 13.2), (-14.3, 2.95, 0.2), 58, -0.8),
        (42.5, (-14.3, 3.70, 12.6), (-14.0, 2.90, 0.2), 58, 0.2),
        (46.8, (-13.7, 3.55, 12.0), (-13.6, 2.85, 0.2), 57, 1.0),
        (51.4, (-13.2, 3.45, 11.6), (-13.4, 2.80, 0.2), 57, 0.6),
    ],
    light="noon",
    shadow=((-14, 2, 0), 20),
    sd=0.55,
    rim=1.15,
)

shot4 = Shot(
    "dawn_physics",
    49.10,
    [
        (47.4, (-3.4, 3.85, 13.2), (-0.9, 2.45, 0.2), 59, 0.8),
        (51.2, (-1.6, 3.60, 12.8), (-0.9, 2.40, 0.2), 59, 0.2),
        (54.4, (0.2, 3.45, 12.4), (-0.7, 2.35, 0.2), 58, -0.5),
        (58.0, (1.5, 3.40, 12.2), (-0.6, 2.35, 0.2), 58, -0.8),
    ],
    light="dawn",
    shadow=((0, 2, 0), 22),
    sd=0.52,
    rim=1.20,
)

CUES = (
    [(0.4, "rumble"), (1.4, "click"), (2.6, "thump"), (8.8, "wind"), (15.2, "pass")]
    + [(19.9, "pass"), (21.2, "rumble"), (27.4, "pass"), (29.2, "wind"), (30.6, "chime")]
    + [(34.6, "pass"), (36.8, "thump"), (37.5, "crack"), (38.8, "crack")]
    + [(40.3, "pass"), (43.4, "wind"), (45.8, "chime")]
    + [(49.1, "pass"), (52.5, "chime")]
)

scene = Scene(
    length=56.6,
    fps=30,
    shots=[shot1, shot2, shot3, shot4],
    world=world,
    animate=animate,
    cast=CAST,
    cues=CUES,
    signs=SIGNS,
    shader=SHADER,
)
