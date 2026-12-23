"""Gaudi: the architect who hung his cathedral upside down on strings.

Workshop half of the hall (x < 4): oak floor, plaster walls, the hanging
funicular model with shot bags. Nave half (x > 4): sandstone tree columns,
stained glass. One camera sweep carries the audience from one to the other.
"""

from math import cos, exp, pi, sin
from pathlib import Path

import numpy as np

from engine.animation import gesture, turn
from engine.camera import Shot
from engine.characters import CharacterSpec, pose
from engine.core import V, align, ease, eye3, lerp, rot, tilt, up
from engine.environments import lantern
from engine.scene import Scene

HERE = Path(__file__).resolve().parent

# ── word times (from words.json, rounded) ────────────────────────────────
T_CRITIC, T_RIVAL, T_NOD = 16.3, 20.2, 23.8
T_BAGS, T_SAG, T_CRACK = 29.1, 32.4, 34.4
T_WAIT, T_FLIP, T_LOCK = 37.5, 43.1, 45.3
T_GREEN, T_SAGRADA, T_LETGO = 46.3, 48.2, 55.2

# ── hanging model ────────────────────────────────────────────────────────
NET_N = 7
NET_SPAN = 2.2
EDGE_Y = 5.2
SAG = 2.4
PIVOT = V(0, 2.6, 0)


def net_point(i, j, sag=1.0):
    u = i / (NET_N - 1) * 2 - 1
    v = j / (NET_N - 1) * 2 - 1
    return V(u * NET_SPAN, EDGE_Y - SAG * sag * (1 - u * u) * (1 - v * v), v * NET_SPAN)


def rz(a):
    s, c = sin(a), cos(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def model_point(i, j, sag, R):
    p = net_point(i, j, sag)
    return R @ (p - PIVOT) + PIVOT


def draw_net(m, t):
    sag = (0.62 + 0.38 * ease(28.0, 33.0, t)) if t < T_FLIP else 1.0
    flip = ease(T_FLIP + 0.3, T_LOCK + 0.1, t)
    R = rz(pi * flip)
    bounce = 0.05 * sin(9 * (t - T_LOCK)) * exp(-2.5 * max(0, t - T_LOCK)) if t > T_LOCK else 0

    pts = [[model_point(i, j, sag, R) for j in range(NET_N)] for i in range(NET_N)]

    # ceiling frame + brass rim (only while the web still hangs)
    if flip < 0.06:
        for i in range(NET_N):
            for j in range(NET_N):
                if i in (0, NET_N - 1) or j in (0, NET_N - 1):
                    m.rod(V(pts[i][j][0], 6.3, pts[i][j][2]), pts[i][j], 0.009, 31)
        for a, b in [((0, 0), (NET_N - 1, 0)), ((0, NET_N - 1), (NET_N - 1, NET_N - 1)),
                     ((0, 0), (0, NET_N - 1)), ((NET_N - 1, 0), (NET_N - 1, NET_N - 1))]:
            m.rod(pts[a[0]][a[1]], pts[b[0]][b[1]], 0.03, 48)

    # the string web itself stays readable through most of the turn
    if flip < 0.985:
        r = 0.017 * (1 - ease(0.8, 0.985, flip))
        for i in range(NET_N):
            for j in range(NET_N):
                if i + 1 < NET_N:
                    m.rod(pts[i][j], pts[i + 1][j], r, 31)
                if j + 1 < NET_N:
                    m.rod(pts[i][j], pts[i][j + 1], r, 31)

    # shot bags: hang on the nodes, then fall away during the flip
    fall = max(0.0, t - (T_FLIP + 0.4))
    for i in range(1, NET_N - 1):
        for j in range(1, NET_N - 1):
            p = pts[i][j]
            size = 1.0 + 0.12 * ease(T_BAGS, T_SAG, t)
            if flip > 0.05:
                k = (i * NET_N + j) % 7
                dt = max(0.0, fall - 0.06 * k)
                drop = min(4.2, 0.5 * 9.8 * dt * dt)
                p = p + V(0.3 * sin(k + dt * 2.2) * drop, -drop, 0.12 * k * drop * 0.05)
                size *= max(0.0, 1 - drop * 0.2)
            if size > 0.02:
                m.ball(p, (0.09 * size, 0.13 * size, 0.085 * size), 44, 0.55 + 0.1 * ((i + j) % 3), n=7, m=5)
                m.rod(p + V(0, 0.11 * size, 0), p + V(0, 0.22 * size, 0), 0.012 * size, 44, 0.9, 5)

    # loose string swinging through the first shot (the hook)
    if t < 17.0:
        pivot = V(-0.2, 5.1, 1.0)
        th = 0.95 * cos(4.6 * t + 0.25) * exp(-0.16 * t)
        bag = pivot + V(1.9 * sin(th), -1.9 * cos(th), 0)
        m.rod(pivot, bag, 0.011, 31)
        m.ball(bag, (0.11, 0.15, 0.1), 44, 0.8, n=8, m=6)

    # a shot bag snaps free and drops right in front of the camera
    if t < 2.6:
        p = V(0.2, max(1.15, 4.9 - 4.4 * t * t), 1.5)
        m.rod(V(0.2, 5.35, 1.5), p, 0.012, 31)
        m.ball(p, (0.13, 0.17, 0.12), 44, 0.8, n=8, m=6)

    # stone vault locking in as the web inverts
    lock = ease(0.62, 1.0, flip)
    if lock > 0:
        chains = [("x", f) for f in range(NET_N)] + [("z", f) for f in range(NET_N)]
        for axis, fixed in chains:
            chain = []
            for i in range(NET_N):
                p = pts[i][fixed] if axis == "x" else pts[fixed][i]
                chain.append((p, i))
            for n, (p, i) in enumerate(chain[:-1]):
                q = chain[n + 1][0]
                frac = 1 - abs((i + 0.5) / (NET_N - 1) * 2 - 1)
                stagger = 0.05 * ((i + fixed) % 4)
                if frac < lock * 1.2 - stagger:
                    d = q - p
                    L = np.linalg.norm(d)
                    if L < 1e-4:
                        continue
                    R = align(d)
                    m.box((p + q) * 0.5, (0.26, L * 1.06, 0.3), 31, 0.12 + 0.08 * ((i + n) % 3), R)
        # glowing keystone at the crown
        keystone = (pts[NET_N // 2][NET_N // 2] + pts[NET_N // 2 + 1][NET_N // 2]) * 0.5
        m.shape(keystone + V(0, 0.12, 0), [0.2, 0.3, 0.18, 0.0], [0, 0.14, 0.36, 0.5], 46, 0, eye3, 8)

    # downward compression arrows going from red to green
    if t > T_LOCK:
        grow = ease(T_LOCK, T_GREEN + 0.6, t)
        for n in range(9):
            u = n / 8 * 2 - 1
            i = (u + 1) / 2 * (NET_N - 1)
            i0 = int(np.clip(round(i), 0, NET_N - 2))
            f = i - i0
            p = lerp(pts[i0][NET_N // 2], pts[i0 + 1][NET_N // 2], f) + V(0, bounce + 0.3, 0.42)
            green = t > T_GREEN + 0.12 * n
            k = 23 if green else 32
            L = 1.0 * grow * (0.5 + 0.5 * (1 - abs(u)))
            tip = p + V(0, -L, 0)
            m.rod(p, tip, 0.045, k, 0, 7)
            m.shape(tip + V(0, 0.28, 0), [0.16, 0.0], [0.0, 0.28], k, 0, align(V(0, -1, 0)), 9)


# ── rival's buttress, which cracks on the word "cracks" ─────────────────
def draw_buttress(m, t):
    base = V(1.8, 0, -4.6)
    crack = max(0.0, t - T_CRACK)
    for n in range(9):  # pier
        y = 0.32 + n * 0.46
        m.box(base + V(0, y, 0), (0.62 - 0.02 * n, 0.47, 0.62 - 0.02 * n), 38, 0.25)
    # flying arch curving to the right
    for n in range(11):
        a = n / 10 * pi * 0.62
        p = base + V(0.2 + 2.0 * sin(a), 3.9 + 1.25 * (1 - cos(a)), 0)
        fall = 0.0
        if n >= 5 and crack > 0:
            fall = min(3.6, 0.5 * 9.8 * max(0.0, crack - 0.06 * (n - 5)) ** 2)
        R = tilt(-0.4 * crack * (n >= 5)) if n >= 5 else eye3
        if fall < 3.7:
            m.box(p + V(0.2 * crack * (n - 4), -fall, 0.1 * (n - 6) * crack), (0.34, 0.5, 0.4), 38, 0.3, R)
    m.box(base + V(-0.1, 5.5, 0), (0.4, 1.6, 0.4), 38, 0.4)
    m.box(base + V(-0.1, 6.35, 0), (0.55, 0.12, 0.55), 25, 0.2)


# ── world ───────────────────────────────────────────────────────────────
def wall_panel(m, center, size, k=31, c=0.0):
    m.box(V(*center), V(*size), k, c)


def arched_window(m, x, y, z, w, h):
    """A lit window with a stone surround and mullions, on a z-facing wall."""
    m.box(V(x, y + h / 2, z + 0.06), (w + 0.5, h + 0.5, 0.16), 38, 0.2)
    m.box(V(x, y + h / 2, z + 0.16), (w, h, 0.06), 34, 0.0)
    for j in range(4):
        m.box(V(x, y + 0.2 + j * h / 3.4, z + 0.24), (w, 0.06, 0.05), 44)
    for j in range(3):
        m.box(V(x - w / 3 + j * w / 3, y + h / 2, z + 0.24), (0.06, h, 0.05), 44)


def tree_column(m, o, h):
    m.rod(o, o + up * h * 0.5, 0.34, 31, 0.15, 14)
    m.shape(o + up * h * 0.5, [0.36, 0.42, 0.3], [0, 0.18, 0.35], 31, 0.2, n=14)
    top = o + up * h * 0.5
    for d in (-1, 0, 1, 2):
        a = d * pi / 4 + 0.3
        dirv = V(cos(a) * 0.55, 1.0, sin(a) * 0.55)
        tip = top + dirv * h * 0.28
        m.rod(top, tip, 0.16, 31, 0.25, 10)
        for e in (-1, 1):
            m.rod(tip, tip + V(e * 0.35, h * 0.2, e * 0.2), 0.08, 31, 0.3, 8)


def workshop(m):
    # floor
    m.box(V(-4.5, -0.1, 2), (17, 0.2, 20), 44)
    # back wall with a tall window
    wall_panel(m, (-7, 0.6, -8), (6, 1.2, 0.3))
    wall_panel(m, (-11.5, 3.2, -8), (3, 6.4, 0.3))
    wall_panel(m, (0, 3.2, -8), (8, 6.4, 0.3))
    wall_panel(m, (-7, 6.1, -8), (6, 0.6, 0.3))
    arched_window(m, -7, 1.2, -8, 5.6, 4.6)
    # left wall with two windows
    wall_panel(m, (-13, 3.2, 2), (0.3, 6.4, 20))
    for z in (-3.0, 4.0):
        m.box(V(-12.8, 3.0, z), (0.1, 4.2, 2.6), 34)
        for j in range(3):
            m.box(V(-12.72, 3.0, z - 0.9 + j * 0.9), (0.05, 4.2, 0.06), 44)
    # ceiling and beams
    m.box(V(-4.5, 6.7, 2), (17, 0.2, 20), 44, 0.4)
    for x in np.arange(-12, 4.1, 2.6):
        m.box(V(x, 6.45, 2), (0.24, 0.3, 19.6), 44, 0.15)
    # timber posts along the workshop
    for x in (-12.0, -9.2, -6.4, -3.6, -0.8):
        m.rod(V(x, 0, -5.4), V(x, 6.4, -5.4), 0.2, 44, 0.1, 10)
        m.box(V(x, 6.1, -5.4), (0.55, 0.3, 0.55), 44, 0.2)
        m.box(V(x, 0.15, -5.4), (0.6, 0.3, 0.6), 44, 0.25)
    # worktable + props
    m.box(V(-7.6, 1.0, 3.0), (6.0, 0.14, 1.5), 44, 0.2)
    for dx in (-2.8, 2.8):
        for dz in (-0.6, 0.6):
            m.rod(V(-7.6 + dx, 0, 3.0 + dz), V(-7.6 + dx, 0.95, 3.0 + dz), 0.07, 44, 0.3, 8)
    # rulers and pencils on the table
    for n, (dx, dz, a) in enumerate([(-1.6, 0.2, 0.2), (-0.6, -0.3, -0.1), (1.1, 0.25, 0.5)]):
        p0 = V(-7.6 + dx, 1.09, 3.0 + dz)
        m.rod(p0, p0 + V(1.3 * cos(a), 0, 1.3 * sin(a)), 0.028, 48, 0, 5)
    # plaster casts on the shelf against the left wall
    for n, z in enumerate(np.arange(-1.0, 5.0, 1.2)):
        m.shape(V(-12.3, 1.9 + 0.95 * (n % 2), z), [0.22, 0.32, 0.24, 0.05], [0, 0.2, 0.55, 0.8], 31, 0.1, n=10)
        m.box(V(-12.4, 0.9, z), (0.5, 0.1, 0.9), 44, 0.2)
    # mirror on the floor under the model
    m.box(V(0, 0.06, 0), (4.9, 0.08, 3.7), 48, 0.0)
    m.box(V(0, 0.11, 0), (4.5, 0.02, 3.3), 65, 0.0)
    # hanging lamps
    lantern(m, V(-5.0, 4.6, -1.0))
    lantern(m, V(-9.8, 4.4, 0.6))
    # framed drawings on the plaster
    for x, y, z, w, h, yaw in ((-2.7, 3.5, -7.82, 1.3, 0.9, 0), (-11.4, 3.7, -7.82, 1.0, 1.3, 0),
                              (-2.2, 2.1, -7.82, 1.1, 0.8, 0), (-12.8, 3.4, -0.6, 1.2, 0.9, pi / 2)):
        R = rot(yaw)
        m.box(V(x, y, z), (w + 0.14, h + 0.14, 0.07), 48, 0.1, R)
        m.box(V(x, y, z), (w, h, 0.09), 31, 0.45, R)
        for n in range(3):
            m.rod(V(x - w * 0.35, y - h * 0.25 + n * h * 0.22, z + 0.06),
                  V(x + w * 0.3, y - h * 0.25 + n * h * 0.22, z + 0.06), 0.02, 35, 0, 5)
    # shelf of plaster casts behind the model
    m.box(V(0, 2.3, -5.8), (5.0, 0.12, 0.7), 44, 0.2)
    for n, x in enumerate(np.arange(-2.0, 2.1, 0.9)):
        m.shape(V(x, 2.4, -5.8), [0.18, 0.26, 0.2, 0.04], [0, 0.18, 0.5, 0.72], 31, 0.1, n=10)
    # chalkboard sign
    m.box(V(-6.2, 4.7, -7.62), (3.2, 0.7, 0.08), 37, 0.0)


def nave(m):
    # floor
    m.box(V(12, -0.1, 2), (16.2, 0.2, 20), 25)
    # back wall of stained glass
    wall_panel(m, (12, 4.5, -8), (16, 9, 0.4), 31, 0.2)
    palette = [34, 34, 32, 35, 72, 23, 46]
    cx = 10.2
    for row in range(12):
        y = 1.6 + row * 0.5
        half = 3.3 * max(0.0, 1 - ((y - 1.5) / 6.1) ** 1.8)
        cols = int(half / 0.36)
        for col in range(-cols, cols + 1):
            k = palette[(row + col) % len(palette)]
            m.box(V(cx + col * 0.72, y, -7.72), (0.62, 0.46, 0.06), k, ((row * 3 + col) % 4) / 3)
    # tracery: horizontal bars clipped to the arch, vertical mullions
    for row in range(13):
        y = 1.35 + row * 0.5
        half = 3.45 * max(0.0, 1 - (abs(y - 1.5) / 6.15) ** 1.8) + 0.18
        if half > 0.2:
            m.box(V(cx, y, -7.64), (2 * half, 0.07, 0.08), 25, 0.25)
    for col in range(-4, 5):
        x = cx + col * 0.72
        top = 1.5 + 6.1 * max(0.0, 1 - (abs(col) * 0.72 / 3.3) ** (1 / 1.8))
        m.rod(V(x, 1.3, -7.64), V(x, min(7.5, top), -7.64), 0.05, 25, 0.2, 6)
    # stone arch of the window
    for n in range(23):
        u = n / 22 * 2 - 1
        y = 1.5 + 6.1 * (1 - abs(u) ** 1.8)
        m.box(V(cx + u * 3.62, y + 0.12, -7.66), (0.42, 0.5, 0.3), 38, 0.25)
    # tree columns
    tree_column(m, V(10, 0, -2.0), 8.6)
    tree_column(m, V(10, 0, 3.0), 8.6)
    tree_column(m, V(13.4, 0, 0.0), 9.2)
    tree_column(m, V(16.2, 0, -4.0), 9.2)
    # vault ribs
    for zc in (-2.0, 3.0):
        pts = [V(4 + i / 12 * 12, 9.0 - 1.6 * sin(pi * i / 12), zc) for i in range(13)]
        for a, b in zip(pts, pts[1:]):
            m.rod(a, b, 0.09, 31, 0.2, 7)
    for xc in (10, 13.4):
        pts = [V(xc, 9.0 - 1.6 * sin(pi * i / 12), -7 + i / 12 * 13) for i in range(13)]
        for a, b in zip(pts, pts[1:]):
            m.rod(a, b, 0.08, 31, 0.25, 7)
    # warm light in the nave: hanging lanterns and floor candles
    for p in (V(13.2, 5.2, -1.6), V(15.4, 4.8, 1.8), V(7.4, 5.0, -4.6)):
        lantern(m, p)
    for x, z in ((8.6, -2.6), (12.0, 2.2), (15.4, -1.0)):
        m.rod(V(x, 0, z), V(x, 1.5, z), 0.05, 48, 0, 6)
        m.shape(V(x, 1.5, z), [0.035, 0.12, 0.07, 0.01], [0, 0.1, 0.42, 0.5], 46, 0, eye3, 7)
    # right wall
    wall_panel(m, (20.1, 4.5, 2), (0.4, 9, 20), 31, 0.15)
    for z in (-4.0, 2.0, 7.0):
        m.box(V(19.9, 3.6, z), (0.1, 5.2, 2.4), 34, 0.2)
    m.box(V(12, 10.2, 2), (16.2, 0.3, 20), 31, 0.3)
    # entrance arch wall between the workshop and the nave
    m.box(V(4, 3.2, -4.0), (0.7, 6.4, 8.0), 31, 0.1)
    m.box(V(4, 6.15, 3.5), (0.7, 0.9, 7.2), 31, 0.1)
    for n in range(15):
        a = n / 14 * pi
        p = V(4, 2.75 + 3.4 * sin(a), 3.5 + 3.4 * cos(a))
        R = np.column_stack((V(1, 0, 0), V(0, cos(a), -sin(a)), V(0, sin(a), cos(a))))
        m.box(p, (0.72, 0.36, 0.55), 38, 0.2, R)
    # stone bench along the nave wall
    m.box(V(17.4, 0.45, 1.0), (0.8, 0.9, 3.2), 25, 0.2)

def world(m):
    workshop(m)
    nave(m)


# ── cast ────────────────────────────────────────────────────────────────
gaudi = CharacterSpec(
    "Gaudi", style="plain", skin="#e6b287", body="#5d4128", clothes="#efe6cf",
    hair="#8f8d86", hat="#3e2c1e", cheek="#cf8a63", eyes="#241611", mouth="#432318",
    ratio=1.05, band=(1.02, 1.09), expression="determined",
)
critic = CharacterSpec(
    "Critic", style="bowler", skin="#f0c9a5", body="#23232b", clothes="#3b3b47",
    hair="#2a2a2a", hat="#17171d", cheek="#d98f6b", eyes="#1a1010", mouth="#3a1a1a",
    ratio=1.06, band=(1.02, 1.10), expression="squint",
)
rival = CharacterSpec(
    "Rival", style="brim", skin="#f2d3b3", body="#2f4160", clothes="#d9e2ec",
    hair="#3d2a1e", hat="#22304a", cheek="#dba07d", eyes="#201510", mouth="#3a2018",
    ratio=1.06, band=(1.02, 1.10), expression="smile",
)
apprentice = CharacterSpec(
    "Apprentice", style="curl", skin="#c98f66", body="#2f6f6a", clothes="#e8dcc0",
    hair="#2a1c14", hat="#2f6f6a", cheek="#b06b4c", eyes="#1c120c", mouth="#3a1e16",
    ratio=1.05, band=(1.02, 1.09), expression="neutral",
)
crowd = CharacterSpec(
    "Crowd", style="flat", skin="#e9c09a", body="#3b2f3f", clothes="#484050",
    hair="#241a18", hat="#2a2230", cheek="#d08e68", eyes="#1b1210", mouth="#33201a",
    ratio=1.05, band=(1.02, 1.09), expression="neutral",
)

# fixed stage positions
G_W = V(-0.8, 0, 1.2)
G_N = V(9.8, 0, -0.8)
A_W = V(-3.2, 0, 2.6)
C_W = V(-6.4, 0, 2.0)
R_W = V(-8.2, 0, 0.6)
K_W = [V(-9.9, 0, -0.5), V(-10.6, 0, 1.3), V(-9.4, 0, 2.2)]


def animate(m, t):
    fx = m.air
    draw_net(m, t)
    draw_buttress(m, t)

    # sparkle as the arch locks
    if T_LOCK < t < T_GREEN + 1.5:
        idx = np.arange(30)
        r = lambda s: (np.sin(idx * 73.1 + s * 191.7) * 3571.3) % 1.0
        spark = ease(T_LOCK, T_LOCK + 0.4, t) * (1 - ease(T_GREEN, T_GREEN + 1.4, t))
        pos = np.stack((-2.2 + 4.4 * r(12), 0.2 + 2.4 * r(13), -1 + 2 * r(14)), 1)
        fx.emit(pos, 0.03, 0.7 * spark, 1, 3)

    # ── workshop people ────────────────────────────────────────────────
    if t < 43.0:
        look = turn(t, 0.0, 3.0, 0.0, 0.9) + turn(t, 26.0, 28.5, 0.0, -0.7)
        g_nod = (0.16 * sin(3.2 * t) + 0.55 * gesture(t, 1.0, 2.6)
                 - 0.5 * gesture(t, 28.4, 31.5) + 0.18 * sin(7 * t) * ease(43.0, 43.6, t))
        h, H = pose(
            m, t, gaudi, G_W, yaw=0.35, turn=look,
            nod=g_nod, lean=0.04 * sin(2.1 * t),
            expression="surprised" if T_WAIT < t < 40.2 else "determined",
            id="gaudi",
        )
        fx.breath(h, H, t)

        h, H = pose(
            m, t, apprentice, A_W, yaw=0.5, turn=turn(t, 0, 8, 0.0, 0.5),
            nod=0.1 * sin(2.6 * t), id="apprentice",
        )

        sneer = gesture(t, T_CRITIC - 0.2, T_CRITIC + 3.2)
        h, H = pose(
            m, t, critic, C_W, yaw=1.3, turn=turn(t, T_CRITIC, T_CRITIC + 3.4, 0.0, -0.55),
            nod=-0.35 * sneer + 0.1 * sin(2.2 * t), lean=-0.08 * sneer,
            expression="squint" if t > T_CRITIC - 0.2 else "smile", id="critic",
        )

        show = gesture(t, T_RIVAL, T_RIVAL + 4.5)
        h, H = pose(
            m, t, rival, R_W, yaw=0.5, turn=turn(t, T_RIVAL, T_RIVAL + 4.0, 0.0, -0.35),
            nod=0.12 * sin(1.9 * t) + 0.3 * show, lean=0.1 * show,
            expression="smile", id="rival",
        )

        nod_c = 0.22 * sin(7 * t) * ease(T_NOD, T_NOD + 1.2, t) * (1 - ease(26.5, 28.0, t))
        for n, p in enumerate(K_W):
            pose(
                m, t, crowd, p, yaw=0.9 + 0.25 * n, turn=0.25 * sin(1.3 * t + n),
                nod=nod_c + 0.06 * sin(2.0 * t + n), expression="smile", id=f"crowd{n}",
            )

        # crisp blueprint unrolls in the rival's hands
        grow = ease(T_RIVAL, T_RIVAL + 1.2, t)
        L = 0.3 + 1.7 * grow
        m.box(V(-8.2, 1.45, 1.35), (L, 1.1, 0.04), 35, 0.05)
        m.box(V(-8.2, 1.45, 1.39), (L * 0.92, 1.0, 0.02), 35, 0.25)
        for n in range(4):
            m.box(V(-8.2, 1.05 + n * 0.26, 1.42), (L * 0.86, 0.022, 0.02), 31)
        m.box(V(-8.2, 1.45, 1.42), (0.025, 1.0, 0.02), 31)
        m.rod(V(-8.2 - L / 2, 1.45, 1.4), V(-8.2 + L / 2, 1.45, 1.4), 0.035, 48)

        # loosened dust in the workshop light
        idx = np.arange(34)
        r = lambda s: (np.sin(idx * 127.1 + s * 311.7) * 43758.5453) % 1.0
        pos = np.stack((-11 + 13 * r(1), 0.4 + 4.6 * r(2) + 0.08 * np.sin(t + idx), -6 + 11 * r(3)), 1)
        fx.emit(pos, 0.02, 0.10, 2, 7)

    # ── the nave ──────────────────────────────────────────────────────
    else:
        gaze = 0.4 + 0.55 * ease(T_SAGRADA, 53.4, t)
        h, H = pose(
            m, t, gaudi, G_N, yaw=-0.6, turn=0.2 * sin(0.9 * t) - 0.2,
            nod=-gaze + 0.05 * sin(2.0 * t), lean=0.05 * sin(1.1 * t),
            expression="smile" if t > T_SAGRADA + 1.0 else "surprised", id="gaudi-nave",
        )
        fx.breath(h, H, t)
        # last shot bag leaves his hand on "let go"
        if t > T_LETGO:
            dt = t - T_LETGO
            m.ball(G_N + V(0.15, 2.3 - 4.9 * dt * dt, 0.2), (0.07, 0.1, 0.06), 44, 0.7, n=7, m=5)
        # warm motes in the stained-glass light
        idx = np.arange(40)
        r = lambda s: (np.sin(idx * 91.7 + s * 217.3) * 23421.63) % 1.0
        pos = np.stack((6 + 10 * r(4), 1.2 + 6.5 * r(5) + 0.1 * np.sin(1.4 * t + idx), -6 + 12 * r(6)), 1)
        fx.emit(pos, 0.02, 0.16, 2, 11)

    # buttress dust at the crack
    if T_CRACK < t < T_CRACK + 2.4:
        idx = np.arange(16)
        r = lambda s: (np.sin(idx * 53.3 + s * 97.1) * 13572.31) % 1.0
        pos = np.stack((1.8 + r(7) * 2.4, 4.0 + r(8) * 1.4 - 1.4 * (t - T_CRACK), -4.6 + 0.6 * r(9)), 1)
        fx.emit(pos, 0.05, 0.5 * (1 - (t - T_CRACK) / 2.4), 2, 19)


# ── camera ──────────────────────────────────────────────────────────────
workshop_shot = Shot(
    "workshop", 0,
    [
        (0.0, (0.9, 3.6, 2.4), (0.0, 4.2, 0.8), 48),
        (1.4, (1.2, 3.0, 3.6), (-0.2, 3.2, 0.6), 52, 1),
        (2.4, (0.6, 2.3, 5.6), (-0.9, 2.2, 0.5), 55, 1),
        (4.6, (-0.6, 2.6, 6.8), (-1.4, 2.0, 0.2), 56, -1),
        (7.5, (-1.4, 2.3, 8.2), (-2.0, 1.7, 0.2), 55, 0),
        (11.9, (-3.4, 2.2, 8.6), (-4.2, 1.6, 0.5), 55, 1),
        (14.6, (-4.8, 2.3, 8.8), (-6.0, 1.6, 0.8), 56, 0),
        (17.0, (-5.6, 2.4, 8.6), (-7.0, 1.6, 1.0), 56, -1),
    ],
    light="dusk", shadow=((0, 0, 0), 20), sd=0.5,
)

debate_shot = Shot(
    "debate", 17,
    [
        (17.0, (-5.6, 2.4, 8.6), (-7.0, 1.6, 1.0), 56, -1),
        (19.8, (-6.6, 2.0, 8.2), (-7.6, 1.3, 0.8), 55, 0),
        (21.1, (-7.8, 1.9, 8.0), (-8.6, 1.3, 0.6), 55, 1),
        (23.2, (-8.8, 2.0, 8.2), (-9.4, 1.3, 0.4), 56, 0),
        (25.5, (-7.4, 2.2, 8.4), (-8.0, 1.5, 0.8), 56, -1),
        (28.0, (-4.2, 2.4, 8.8), (-2.0, 2.0, 0.2), 56, 0),
    ],
    light="dusk", shadow=((0, 0, 0), 20), sd=0.5,
)

model_shot = Shot(
    "model", 28,
    [
        (28.0, (-2.5, 2.2, 7.4), (0.0, 2.6, 0.0), 55),
        (29.7, (-1.5, 2.1, 7.0), (-0.2, 2.6, 0.0), 54, 1),
        (32.4, (0.2, 1.9, 6.8), (-0.2, 2.5, 0.0), 53, 0),
        (35.2, (1.4, 2.2, 6.6), (-0.3, 2.4, -1.0), 54, -1),
        (37.5, (0.8, 2.8, 6.4), (-0.2, 2.6, 0.0), 54, 0),
        (40.5, (0.0, 2.4, 6.0), (-0.2, 2.9, 0.0), 52, 1),
        (43.0, (-0.4, 2.2, 5.4), (-0.2, 3.0, 0.0), 52, 0),
    ],
    light="noon", shadow=((0, 0, 0), 20), sd=0.4,
)

flip_shot = Shot(
    "flip", 43,
    [
        (43.0, (-0.4, 2.2, 5.4), (-0.2, 3.0, 0.0), 52),
        (44.0, (0.2, 2.3, 7.0), (0.0, 2.7, 0.0), 53, -1),
        (45.4, (0.8, 2.4, 8.6), (0.0, 2.4, 0.0), 54, 0),
        (46.8, (1.6, 2.4, 8.8), (0.4, 2.3, 0.0), 54, 1),
        (48.2, (3.0, 2.8, 6.4), (3.6, 2.6, 0.8), 55, 0),
        (50.5, (5.4, 3.2, 5.0), (6.8, 2.9, 0.8), 56, -1),
        (53.4, (8.0, 2.6, 5.8), (9.7, 1.8, 0.4), 56, 0),
        (55.8, (8.6, 2.3, 7.6), (10.0, 1.6, -1.0), 57, 1),
    ],
    light="noon", shadow=((0, 0, 0), 22), sd=0.45,
)

cues = [
    (0.2, "wind"), (2.0, "thump"), (6.4, "step"),
    (T_CRITIC, "chime"), (T_RIVAL, "click"), (T_NOD, "pass"),
    (T_BAGS, "thump"), (T_SAG, "rumble"), (T_CRACK, "crack"),
    (T_WAIT, "chime"), (T_FLIP, "pass"), (T_LOCK, "thump"),
    (T_GREEN, "chime"), (T_SAGRADA, "chime"), (53.4, "wind"), (T_LETGO, "thump"),
]

shader = (HERE / "shader.glsl").read_text(encoding="utf-8") if (HERE / "shader.glsl").exists() else ""

scene = Scene(
    length=56.0,
    fps=30,
    shots=[workshop_shot, debate_shot, model_shot, flip_shot],
    world=world,
    animate=animate,
    cast=(gaudi, critic, rival, apprentice, crowd),
    cues=cues,
    signs=("S A G R A D A",),
    shader=shader,
)
