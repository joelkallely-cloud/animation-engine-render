"""The Mechanic Who Charged $10,000 to Draw One Chalk Mark (58.2s Short).

Shots (4 long continuous sweeping shots, 3 cuts total):
  hook_and_scoff    0.00-21.40  Beats 1-3: Giant buzzing generator sparks & hums with red fault beacon;
                                Steinmetz draws the glowing chalk X and hands Ford a $10,000 bill;
                                pulls wide across the dead floor; glides onto Foreman scoffing.
  rival_flash      21.40-30.50  Beat 4: Sweeps left to Rival Engineering Bay where flashy Rival waves
                                over manuals & dials as sparks erupt across the floor.
  chalk_and_roar   30.50-46.20  Beats 5-6: Sweeps right back to generator; Steinmetz leans close to
                                listen to the humming coil, flares the crisp glowing white chalk X,
                                points to the 16 turns of copper wire unwinding, and flips the
                                generator from fault red to glowing emerald-gold.
  invoice_punchline 46.20-58.20 Beats 7-8: Ford demands an itemized bill, then smooth sweep right onto
                                the brass-framed Two-Line Invoice Board zooming in for the punchline:
                                "CHALK MARK: $1" / "KNOWING WHERE: $9,999".
"""

from math import cos, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture
from engine.camera import Shot
from engine.characters import pose
from engine.characters.presets import CharacterSpec
from engine.core import V, ease, eye3, lerp, roll, rot, tilt
from engine.scene import Scene

HERE = Path(__file__).parent
SHADER = (HERE / "shader.glsl").read_text(encoding="utf-8")

SIGNS = (
    "CHALK MARK: $1",
    "KNOWING WHERE: $9,999",
    "INVOICE: $10,000",
)

# Cast
steinmetz = CharacterSpec(
    "Steinmetz",
    style="swept",
    skin="#f6d5b8",
    body="#3d405b",
    clothes="#f4f1de",
    hair="#c9c6c0",
    cheek="#e69f8c",
    eyes="#1c192b",
    mouth="#2b1926",
    ratio=1.06,
    band=(1.01, 1.11),
    expression="determined",
)
ford = CharacterSpec(
    "Ford",
    style="bowler",
    skin="#ffd9b3",
    body="#2b3a4a",
    clothes="#e8eef2",
    hair="#4b3f35",
    hat="#1d2630",
    cheek="#e58c7e",
    eyes="#160f23",
    mouth="#231224",
    ratio=1.06,
    band=(1.01, 1.11),
    expression="surprised",
)
foreman = CharacterSpec(
    "Foreman",
    style="flat",
    skin="#ffd6b0",
    body="#6d4c3d",
    clothes="#dfd3c3",
    hair="#3c2a21",
    hat="#4a3728",
    cheek="#e28779",
    eyes="#160f23",
    mouth="#231224",
    ratio=1.06,
    band=(1.01, 1.11),
    expression="squint",
)
rival = CharacterSpec(
    "Rival",
    style="knit",
    skin="#ffe1c1",
    body="#264653",
    clothes="#e9c46a",
    hair="#2e1e1a",
    hat="#d62828",
    cheek="#ed8076",
    eyes="#160f23",
    mouth="#231224",
    ratio=1.06,
    band=(1.01, 1.11),
    expression="smile",
)

CAST = (steinmetz, ford, foreman, rival)

# Zone X centers
RIVAL_X = -8.5
GEN_X = 0.0
INV_X = 8.0


def _factory_shell(m):
    """Continuous industrial floor, brick back wall, steel columns, and overhead truss beam."""
    # Main concrete floor (shader paints safety stripes & spotlights on k=31, y<0.22)
    m.box(V(0.0, -0.10, 0.5), (34.0, 0.20, 22.0), 31)
    # Brick back wall spanning all 3 zones
    m.box(V(0.0, 4.4, -3.9), (32.0, 9.2, 0.35), 87)
    # Heavy steel structural pillars framing the three zones
    for px in (-12.5, -4.6, 4.3, 12.2):
        m.box(V(px, 4.2, -3.55), (0.48, 8.6, 0.48), 80)
        # Riveted gusset footplate
        m.box(V(px, 0.16, -3.55), (0.82, 0.32, 0.82), 80)
    # Overhead steel crane beam
    m.box(V(0.0, 7.6, -2.8), (30.0, 0.42, 0.45), 80)
    # Subtle side end walls so sweeps never see void
    m.box(V(-14.2, 4.2, 0.0), (0.4, 8.8, 12.0), 87)
    m.box(V(14.0, 4.2, 0.0), (0.4, 8.8, 12.0), 87)


def _generator_base(m):
    """Massive cast-iron & steel generator housing + mounting plinth + buzzing schematic frame."""
    # Heavy concrete/steel plinth under generator
    m.box(V(GEN_X, 0.20, -1.7), (4.6, 0.40, 2.5), 80)
    # Main cylindrical turbine casing (axis along X)
    m.ball(V(GEN_X, 1.95, -1.7), (1.85, 1.55, 1.45), 80, n=22, m=14)
    # Steel end-bells / bearing flanges
    m.box(V(GEN_X - 1.95, 1.60, -1.7), (0.55, 2.55, 1.95), 80)
    m.box(V(GEN_X + 1.95, 1.60, -1.7), (0.55, 2.55, 1.95), 80)
    # Front access casing flat plate where the glowing white chalk X appears
    m.box(V(GEN_X - 0.55, 1.85, -0.32), (1.35, 1.35, 0.16), 80)
    # Brass nameplate rim on generator front
    m.box(V(GEN_X - 0.55, 1.85, -0.27), (1.44, 1.44, 0.04), 48)
    # Re-inset inner dark steel plate slightly in front of rim so X pops cleanly
    m.box(V(GEN_X - 0.55, 1.85, -0.24), (1.28, 1.28, 0.04), 80)

    # Overhead Animated Buzzing Coil Schematic Board (k=45 shader draws waves & rings)
    m.box(V(GEN_X, 5.10, -3.42), (5.55, 2.38, 0.16), 48)
    m.box(V(GEN_X, 5.10, -3.32), (5.25, 2.08, 0.12), 45)
    # Two brass bracket arms holding schematic
    for bx in (-1.9, 1.9):
        m.box(V(GEN_X + bx, 3.65, -3.35), (0.18, 1.15, 0.22), 80)

    # Status Beacon Tower on right bearing housing
    m.rod(V(GEN_X + 1.95, 2.85, -1.7), V(GEN_X + 1.95, 3.70, -1.7), 0.09, 80, n=10)
    m.box(V(GEN_X + 1.95, 3.72, -1.7), (0.44, 0.12, 0.44), 48)


def _rival_bay(m):
    """Flashy Rival Engineering Bay with drafting table, manuals, and overloaded spark box."""
    # Drafting desk
    m.box(V(RIVAL_X, 1.05, -0.9), (3.1, 0.16, 1.35), 44)
    for lx in (-1.35, 1.35):
        for lz in (-1.40, -0.40):
            m.box(V(RIVAL_X + lx, 0.50, lz), (0.14, 1.00, 0.14), 80)
    # Tall stack of thick engineering manuals
    m.box(V(RIVAL_X - 0.85, 1.28, -0.9), (0.72, 0.30, 0.52), 32)
    m.box(V(RIVAL_X - 0.82, 1.52, -0.88), (0.68, 0.18, 0.48), 35)
    # Fancy brass chart easel behind Rival
    m.box(V(RIVAL_X, 3.95, -3.25), (3.65, 2.15, 0.16), 48)
    m.box(V(RIVAL_X, 3.95, -3.14), (3.35, 1.85, 0.12), 45)
    # Overloaded Junction Box beside desk (emits sparks on cue)
    m.box(V(RIVAL_X + 1.75, 1.45, -1.55), (0.85, 1.55, 0.65), 80)
    m.box(V(RIVAL_X + 1.75, 2.35, -1.55), (0.55, 0.22, 0.45), 48)


def _invoice_wall(m):
    """Dramatic brass-framed dark-slate Two-Line Invoice Board for the final punchline zoom."""
    # Pedestal base
    m.box(V(INV_X, 0.42, -1.35), (4.6, 0.84, 1.25), 80)
    # Outer gleaming gold/brass frame
    m.box(V(INV_X, 3.25, -1.45), (4.55, 4.95, 0.28), 84)
    # Inner dark slate receipt backing
    m.box(V(INV_X, 3.25, -1.28), (4.18, 4.58, 0.16), 85)
    # Thin brass divider rule between header and line items
    m.box(V(INV_X, 4.18, -1.16), (3.65, 0.06, 0.05), 48)
    # Header sign (k=51 reads along X): "INVOICE: $10,000"
    m.box(V(INV_X, 4.78, -1.14), (3.68, 0.72, 0.14), 51)
    # Line 1 sign (k=37 reads along Z -> rotate +pi/2 around Y to face +Z): "CHALK MARK: $1"
    m.box(V(INV_X, 3.35, -1.14), (0.14, 0.76, 3.72), 37, 0, rot(pi / 2))
    # Line 2 sign (k=50 reads along X): "KNOWING WHERE: $9,999"
    m.box(V(INV_X, 2.15, -1.14), (3.78, 0.82, 0.14), 50)
    # Subtle brass corner rivets
    for cx in (-1.92, 1.92):
        for cy in (1.10, 5.40):
            m.ball(V(INV_X + cx, cy, -1.16), (0.09, 0.09, 0.09), 48, n=8, m=6)


def world(m):
    _factory_shell(m)
    _generator_base(m)
    _rival_bay(m)
    _invoice_wall(m)


def _chalk_x(m, t):
    """Crisp glowing white chalk X painted onto the generator steel front plate."""
    # Appears brightly right on "draws a single chalk X" (5.28s) and flares on 35.50s
    if t < 4.90:
        return
    draw_a = ease(4.95, 5.55, t)
    flare = 1.0 + 0.18 * gesture(t, 35.3, 37.8)
    cx, cy, cz = GEN_X - 0.55, 1.85, -0.18
    L = 0.44 * draw_a * flare
    w = 0.088 * flare
    # Two crossed glowing chalk bars
    m.box(V(cx, cy, cz), (L * 2.0, w, 0.055), 81, 0, roll(pi / 4))
    m.box(V(cx, cy, cz), (L * 2.0, w, 0.055), 81, 0, roll(-pi / 4))


def _copper_coils(m, t):
    """Visible bundle of copper coil windings on right side of generator; unwinds at 41.1-44.2s."""
    unwind = ease(41.1, 44.2, t)
    num_turns = 8
    for i in range(num_turns):
        # Outer turns pull away/down gently during unwind beat
        pull = max(0.0, unwind * (i + 1) / num_turns)
        y_off = 0.0 if pull < 0.02 else -0.55 * pull
        z_off = 0.0 if pull < 0.02 else 0.42 * pull
        x = GEN_X + 0.42 + i * 0.145
        m.box(
            V(x, 1.85 + y_off, -0.25 + z_off),
            (0.095, 1.18 - 0.25 * pull, 0.22),
            82,
            0,
            tilt(0.35 * pull),
        )
    # Highlight ring around the coil section when Steinmetz points ("Unwind sixteen turns")
    if 38.0 <= t <= 43.2:
        p = gesture(t, 38.1, 43.1)
        m.box(V(GEN_X + 0.92, 2.52, -0.14), (1.35, 0.06 + 0.04 * p, 0.06), 86)


def _status_and_lever(m, t):
    """Pulsing fault beacon (red -> emerald-gold at 44.0s) and heavy throw switch lever."""
    # Status beacon bulb (k=83 flips from angry blinking red to steady emerald green at 43.2-45.2s)
    m.ball(V(GEN_X + 1.95, 4.02, -1.7), (0.28, 0.34, 0.28), 83, n=14, m=10)
    # Giant industrial switch lever on right side
    throw = ease(43.2, 44.0, t)
    ang = lerp(-0.55, 0.55, throw)
    base = V(GEN_X + 2.55, 1.40, -0.85)
    m.box(base, (0.34, 0.52, 0.34), 80)
    tip = base + V(0.0, 0.85 * cos(ang), 0.85 * sin(ang))
    m.rod(base + V(0.0, 0.12, 0.0), tip, 0.055, 48, n=8)
    m.ball(tip, (0.12, 0.12, 0.12), 32, n=10, m=8)


def _bill_sheet(m, hand_pos, t):
    """Small white/cream bill card held in Steinmetz's hand during Beat 1."""
    if 5.8 <= t <= 14.5:
        m.box(hand_pos + V(0.0, 0.18, 0.10), (0.48, 0.62, 0.04), 31, 0, roll(-0.12))
        m.box(hand_pos + V(0.0, 0.34, 0.12), (0.34, 0.08, 0.02), 84, 0, roll(-0.12))


def animate(m, t):
    _chalk_x(m, t)
    _copper_coils(m, t)
    _status_and_lever(m, t)

    # ---- CAST (stationary origins & yaws -> planted feet max_px == 0.0) ----

    # 1. Steinmetz (hero) — beside glowing chalk X on generator floor
    listen = gesture(t, 32.2, 35.2)
    draw_x = gesture(t, 4.8, 6.6) + gesture(t, 35.3, 37.3)
    offer_bill = gesture(t, 6.8, 10.0)
    point_coil = gesture(t, 38.2, 41.2)
    s_hand_r = V(-0.62 + 0.15 * offer_bill + 0.35 * point_coil, 1.55 + 0.42 * draw_x + 0.18 * offer_bill, 0.18)
    if offer_bill > 0.2:
        _bill_sheet(m, s_hand_r, t)
    pose(
        m,
        t,
        steinmetz,
        V(-1.35, 0.0, 0.65),
        yaw=0.28,
        turn=0.18 * listen - 0.12 * offer_bill,
        lean=0.16 * listen + 0.06 * draw_x,
        nod=0.06 * sin(t * 2.2) * (1.0 - listen),
        hands=(None, s_hand_r if (draw_x > 0.05 or offer_bill > 0.05 or point_coil > 0.05) else None),
        id="steinmetz",
        expression="determined" if t < 44.0 else "smile",
    )

    # 2. Ford (boss) — right of generator casing, reacting to $10k bill & demanding itemized invoice
    shock = gesture(t, 7.6, 10.5)
    demand = gesture(t, 46.1, 48.6)
    f_hand_l = V(1.05, 1.65 + 0.22 * shock + 0.28 * demand, 0.92)
    pose(
        m,
        t,
        ford,
        V(1.45, 0.0, 0.85),
        yaw=-0.35,
        turn=-0.12 * shock + 0.15 * demand,
        lean=-0.09 * shock + 0.08 * demand,
        nod=0.05 * sin(t * 1.9),
        hands=(f_hand_l if (shock > 0.05 or demand > 0.05) else None, None),
        id="ford",
        expression="surprised" if (shock > 0.1 or demand > 0.1) else "neutral",
    )

    # 3. Foreman (doubter) — behind/right of Ford, scoffing at Beat 3
    scoff = gesture(t, 15.0, 21.0)
    pose(
        m,
        t,
        foreman,
        V(2.38, 0.0, -0.10),
        yaw=-0.52,
        turn=0.14 * sin(t * 3.0) * scoff,
        lean=-0.08 * scoff,
        nod=-0.08 * scoff + 0.05 * sin(t * 2.8) * scoff,
        hands=(V(1.85, 1.62 + 0.18 * scoff, 0.42) if scoff > 0.05 else None, None),
        id="foreman",
        expression="squint" if scoff > 0.1 else "neutral",
    )

    # 4. Rival (flashy young engineer) — in Rival Bay (x = -8.5)
    wave_r = gesture(t, 21.6, 30.2)
    pose(
        m,
        t,
        rival,
        V(RIVAL_X - 0.15, 0.0, 0.72),
        yaw=0.18,
        turn=0.22 * sin(t * 3.4) * wave_r,
        lean=0.07 * wave_r,
        nod=0.09 * sin(t * 4.2) * wave_r,
        hands=(
            V(RIVAL_X - 0.85, 1.75 + 0.25 * sin(t * 5.0), 1.05) if wave_r > 0.05 else None,
            V(RIVAL_X + 0.65, 1.72 + 0.22 * cos(t * 5.0), 1.02) if wave_r > 0.05 else None,
        ),
        id="rival",
        expression="surprised" if 26.2 <= t <= 28.8 else "smile",
    )

    # ---- PARTICLES (smoke & sparks) ----
    fx = m.air
    if t < 44.0:
        # Fault smoke drifting from generator top while broken
        fx.smoke(V(GEN_X - 0.4, 3.25, -1.5), t, r=0.55)
        # Occasional electric spark puffs on generator front casing
        sp = (t * 1.4) % 1.0
        if sp < 0.35:
            fx.powder(V(GEN_X + 0.6, 2.05, -0.15), sp / 0.35, size=0.55)
    else:
        # Clean gentle warm steam glow after restart
        fx.emit(V(GEN_X, 3.45, -1.6), 0.22, 0.35, 2, t * 0.5)

    # Rival bay spark burst right on "sparks across the floor" (26.58s)
    if 25.8 <= t <= 29.0:
        age = ((t - 25.8) % 0.85) / 0.85
        fx.powder(V(RIVAL_X + 1.75, 1.95, -1.2), age, size=0.85)
        fx.smoke(V(RIVAL_X + 1.75, 2.55, -1.3), t, r=0.45)


# ---- SHOTS (4 long sweeping continuous shots, 3 cuts total) ----

s1 = Shot(
    "hook_and_scoff",
    0.0,
    [
        (0.0, (0.25, 2.65, 13.4), (0.35, 2.15, -0.9), 59, -0.7),
        (5.6, (0.15, 2.52, 12.2), (0.25, 2.00, -0.5), 58, 0.5),
        (10.8, (0.35, 2.85, 13.8), (0.40, 2.25, -1.0), 60, -0.9),
        (16.2, (0.65, 2.65, 12.9), (0.55, 2.05, -0.4), 59, 0.9),
        (21.4, (0.75, 2.70, 13.1), (0.65, 2.10, -0.5), 59, 0.4),
    ],
    light="dusk",
    shadow=((0.0, 2.0, -1.0), 16),
    sd=0.46,
)

s2 = Shot(
    "rival_flash",
    21.4,
    [
        (21.4, (-7.4, 2.75, 11.4), (RIVAL_X, 2.20, -1.0), 57, -1.0),
        (25.2, (-8.6, 2.55, 10.2), (RIVAL_X + 0.30, 2.15, -0.9), 56, 0.8),
        (27.8, (-8.0, 2.60, 10.6), (RIVAL_X + 0.45, 2.10, -0.9), 56, -0.9),
        (30.5, (-7.6, 2.70, 11.0), (RIVAL_X + 0.40, 2.20, -1.0), 57, 0.4),
    ],
    light="dusk",
    shadow=((RIVAL_X, 2.0, -1.0), 14),
    sd=0.44,
    fast=((21.5, 23.2),),
)

s3 = Shot(
    "chalk_and_roar",
    30.5,
    [
        (30.5, (0.15, 2.70, 13.0), (0.25, 2.15, -0.8), 58, -0.7),
        (33.4, (0.05, 2.48, 12.1), (0.15, 2.00, -0.5), 58, 0.6),
        (36.8, (0.15, 2.45, 11.9), (0.20, 2.00, -0.4), 58, -0.5),
        (41.4, (0.35, 2.60, 12.6), (0.35, 2.10, -0.5), 59, 0.8),
        (46.2, (0.25, 2.80, 13.4), (0.30, 2.25, -0.9), 59, -0.4),
    ],
    light="dusk",
    shadow=((0.0, 2.0, -1.0), 16),
    sd=0.46,
    fast=((30.6, 32.4),),
)

s4 = Shot(
    "invoice_punchline",
    46.2,
    [
        (46.2, (1.4, 2.65, 10.6), (1.35, 2.05, 0.4), 56, -0.6),
        (49.4, (7.7, 2.60, 11.8), (INV_X, 2.35, -1.2), 57, 0.7),
        (52.2, (7.85, 2.55, 10.6), (INV_X, 2.25, -1.2), 56, -0.4),
        (55.4, (8.00, 2.45, 9.4), (INV_X, 2.15, -1.2), 56, 0.3),
        (58.2, (8.02, 2.45, 8.9), (INV_X, 2.12, -1.2), 56, 0.0),
    ],
    light="noon",
    shadow=((INV_X, 2.5, -1.0), 14),
    sd=0.48,
    fast=((48.8, 50.6),),
)

CUES = [
    (0.2, "rumble"),
    (5.28, "click"),
    (6.20, "chime"),
    (15.2, "wind"),
    (26.58, "crack"),
    (27.1, "thump"),
    (35.5, "click"),
    (41.2, "pass"),
    (43.9, "thump"),
    (44.46, "chime"),
    (51.56, "click"),
    (53.56, "chime"),
]

scene = Scene(
    length=58.20,
    fps=30,
    shots=[s1, s2, s3, s4],
    world=world,
    animate=animate,
    cast=CAST,
    cues=CUES,
    signs=SIGNS,
    shader=SHADER,
)
