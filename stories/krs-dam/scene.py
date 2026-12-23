"""KRS Dam: The Engineer Who Built a Giant Dam Without Using a Single Bag of Cement"""

import numpy as np
from math import pi
from engine.camera import Shot
from engine.characters import CharacterSpec, pose
from engine.characters.presets import guest, mayor, owner
from engine.animation import gesture, turn, walk
from engine.core import V, rot, eye3, lerp, ease, unit, up
from engine.effects import Air
from engine.environments import terrain, house, tower, bridge
from engine.scene import Scene

# ─── Custom Characters ───

visvesvaraya = CharacterSpec(
    "Visvesvaraya",
    style="plain",
    skin="#d4a574",
    body="#1a1a2e",
    clothes="#0d0d1a",
    hair="#1a1a1a",
    hat="#8b4513",
    cheek="#c98a5c",
    eyes="#0a0a0a",
    mouth="#1a0a0a",
    ratio=1.05,
    band=(1.02, 1.08),
    expression="determined"
)

british_engineer = CharacterSpec(
    "BritishEngineer",
    style="plain",
    skin="#f5e6d3",
    body="#8b7355",
    clothes="#c19a6b",
    hair="#654321",
    hat="#d2b48c",
    cheek="#e8c9a8",
    eyes="#2d1b0e",
    mouth="#4a2c1a",
    ratio=1.08,
    band=(1.03, 1.12),
    expression="smile"
)

colonial_expert = CharacterSpec(
    "ColonialExpert",
    style="plain",
    skin="#f5e6d3",
    body="#2d2d2d",
    clothes="#ffffff",
    hair="#3d3d3d",
    hat="#1a1a1a",
    cheek="#e8c9a8",
    eyes="#1a1a1a",
    mouth="#2d1b0e",
    ratio=1.06,
    band=(1.02, 1.1),
    expression="neutral"
)

# ─── Camera Shots ───

# Shot 1: Court Hall (0-16.5s) - Visvesvaraya tears catalogue, British engineer, Colonial expert
court_shot = Shot(
    "court",
    0,
    [
        (0.0, (-2.0, 2.8, 8.5), (-1.0, 1.8, 0.5), 58, 0),
        (1.0, (-1.7, 2.8, 8.4), (-0.8, 1.8, 0.4), 58, 0),
        (2.0, (-1.3, 2.8, 8.3), (-0.5, 1.8, 0.2), 57, 0),
        (3.0, (-0.7, 2.7, 8.2), (-0.1, 1.8, 0.1), 57, 0),
        (4.0, (0.0, 2.7, 8.1), (0.3, 1.8, 0.0), 56, 0),
        (5.0, (0.8, 2.6, 8.0), (0.8, 1.7, -0.1), 56, 0),
        (6.0, (1.7, 2.6, 7.8), (1.5, 1.7, -0.2), 55, 0),
        (7.0, (2.5, 2.5, 7.6), (2.2, 1.6, -0.3), 54, 0),
        (8.0, (3.3, 2.4, 7.5), (3.0, 1.6, -0.4), 54, 0),
        (9.0, (4.0, 2.3, 7.3), (3.8, 1.5, -0.5), 53, 0),
        (10.0, (4.7, 2.2, 7.1), (4.5, 1.5, -0.7), 52, 0),
        (11.0, (5.3, 2.2, 7.0), (5.2, 1.5, -0.8), 52, 0),
        (12.0, (5.9, 2.1, 6.8), (5.8, 1.5, -0.9), 52, 0),
        (13.0, (6.4, 2.0, 6.6), (6.2, 1.4, -1.1), 51, 0),
        (14.0, (6.8, 1.9, 6.4), (6.4, 1.4, -1.3), 50, 0),
        (15.0, (7.2, 1.8, 6.2), (6.6, 1.4, -1.5), 50, 0),
        (16.0, (7.6, 1.7, 6.0), (6.8, 1.3, -1.6), 49, 0),
        (16.5, (7.8, 1.7, 5.9), (6.9, 1.3, -1.7), 49, 0),
    ],
    light="noon",
    shadow=((0, 0, 0), 20),
    sd=1.5,
)

# Shot 2: Construction Site (16.5-31s) - Dam half-built, monsoon approaching, cement crates
construction_shot = Shot(
    "construction",
    16.5,
    [
        (16.5, (7.8, 1.7, 5.9), (6.9, 1.3, -1.7), 49, 0),
        (17.5, (7.0, 1.8, 5.4), (6.0, 1.5, -1.2), 50, 0),
        (18.5, (6.0, 2.1, 4.7), (5.0, 1.7, -0.6), 50, 0),
        (19.5, (5.0, 2.4, 4.0), (4.0, 1.9, 0.0), 51, 0),
        (20.5, (4.0, 2.8, 3.3), (3.0, 2.1, -0.4), 52, 0),
        (21.5, (3.0, 3.1, 2.6), (2.0, 2.3, -0.5), 52, 0),
        (22.5, (2.0, 3.5, 1.9), (1.0, 2.4, -0.7), 53, 0),
        (23.5, (1.0, 3.8, 1.2), (0.0, 2.5, -0.9), 53, 0),
        (24.5, (0.0, 4.1, 0.5), (-1.0, 2.6, -1.1), 54, 0),
        (25.5, (-1.0, 4.3, -0.1), (-2.0, 2.7, -1.3), 54, 0),
        (26.5, (-2.0, 4.5, -0.7), (-3.0, 2.8, -1.6), 55, 0),
        (27.5, (-3.0, 4.7, -1.3), (-4.0, 2.9, -1.9), 55, 0),
        (28.5, (-4.0, 4.8, -1.8), (-5.0, 3.0, -2.2), 56, 0),
        (29.5, (-5.0, 4.9, -2.3), (-6.0, 3.1, -2.5), 56, 0),
        (30.5, (-5.8, 4.9, -2.7), (-6.8, 3.3, -2.9), 57, 0),
        (31.0, (-6.0, 5.0, -2.8), (-7.0, 3.4, -3.0), 57, 0),
    ],
    light="dawn",
    shadow=((0, 0, 0), 18),
    sd=1.5,
)

# Shot 3: Dam Face During Monsoon (31-46s) - Water pressure, Surkhi particles fusing
monsoon_shot = Shot(
    "monsoon",
    31.0,
    [
        (31.0, (-6.0, 5.0, -2.8), (-7.0, 3.4, -3.0), 57, 0),
        (31.8, (-6.3, 5.2, -3.1), (-7.2, 3.5, -3.3), 57, 0),
        (32.6, (-6.6, 5.4, -3.4), (-7.5, 3.6, -3.6), 56, 0),
        (33.4, (-6.9, 5.6, -3.8), (-7.8, 3.8, -4.0), 56, 0),
        (34.2, (-7.2, 5.8, -4.1), (-8.1, 3.9, -4.3), 55, 0),
        (35.0, (-7.5, 6.0, -4.5), (-8.4, 4.1, -4.7), 55, 0),
        (35.8, (-7.8, 6.2, -4.9), (-8.7, 4.2, -5.1), 54, 0),
        (36.6, (-8.1, 6.4, -5.3), (-9.0, 4.4, -5.5), 54, 0),
        (37.4, (-8.4, 6.6, -5.7), (-9.3, 4.5, -5.9), 53, 0),
        (38.2, (-8.7, 6.8, -6.1), (-9.6, 4.7, -6.3), 53, 0),
        (39.0, (-9.0, 7.0, -6.5), (-9.9, 4.8, -6.7), 52, 0),
        (39.8, (-9.2, 7.2, -6.9), (-10.1, 5.0, -7.1), 52, 0),
        (40.6, (-9.4, 7.4, -7.3), (-10.2, 5.1, -7.5), 51, 0),
        (41.4, (-9.5, 7.6, -7.7), (-10.3, 5.3, -7.9), 51, 0),
        (42.2, (-9.6, 7.8, -8.1), (-10.3, 5.4, -8.3), 50, 0),
        (43.0, (-9.7, 8.0, -8.5), (-10.3, 5.6, -8.7), 50, 0),
        (43.8, (-9.8, 8.2, -8.9), (-10.3, 5.7, -9.1), 50, 0),
        (44.6, (-9.8, 8.4, -9.3), (-10.2, 5.9, -9.5), 50, 0),
        (45.4, (-9.8, 8.6, -9.7), (-10.1, 6.0, -9.9), 50, 0),
        (46.0, (-9.8, 8.8, -10.0), (-10.0, 6.2, -10.3), 50, 0),
        (46.5, (-9.5, 9.0, -10.2), (-9.7, 6.4, -10.6), 50, 0),
    ],
    light="dusk",
    shadow=((0, 0, 0), 15),
    sd=1.5,
)

# Shot 4: Modern KRS Dam (46.5-52s) - Brindavan Gardens, floodgates, canals
modern_shot = Shot(
    "modern",
    46.5,
    [
        (46.5, (-9.5, 9.0, -10.2), (-9.7, 6.4, -10.6), 50, 0),
        (47.5, (-8.8, 8.5, -10.5), (-9.0, 6.0, -11.0), 50, 0),
        (48.5, (-7.8, 8.0, -10.8), (-8.0, 5.5, -11.5), 51, 0),
        (49.5, (-6.8, 7.5, -11.2), (-7.0, 5.0, -12.0), 51, 0),
        (50.5, (-5.8, 7.0, -11.6), (-6.0, 4.5, -12.5), 52, 0),
        (51.5, (-4.8, 6.5, -12.0), (-5.0, 4.0, -13.0), 52, 0),
        (52.0, (-3.8, 6.0, -12.4), (-4.0, 3.5, -13.5), 53, 0),
        (52.5, (-2.8, 5.5, -12.8), (-3.0, 3.0, -14.0), 53, 0),
        (53.0, (-1.8, 5.0, -13.2), (-2.0, 2.5, -14.5), 54, 0),
    ],
    light="noon",
    shadow=((0, 0, 0), 22),
    sd=1.5,
)

# ─── World Building ───

def court_hall(m):
    """Mysore court hall with teak columns, British cement catalogues on tables"""
    # Floor - polished teak planks
    x = np.linspace(-12, 12, 80)
    z = np.linspace(-8, 12, 60)
    terrain(m, x, z, lambda x, z: 0.02 * np.sin(x * 0.8) * np.cos(z * 0.6))
    
    # Teak columns
    for i, (cx, cz) in enumerate([(-8, 2), (-4, 2), (0, 2), (4, 2), (8, 2),
                                   (-8, -2), (-4, -2), (0, -2), (4, -2), (8, -2)]):
        m.rod(V(cx, 0, cz), V(cx, 4.5, cz), 0.35, 44)
        # Capital
        m.box(V(cx, 4.5, cz), (0.8, 0.3, 0.8), 44)
    
    # High walls with arched windows
    for wx in np.linspace(-10, 10, 9):
        m.box(V(wx, 0, -8), (1.5, 5, 0.4), 38)
        # Window
        m.box(V(wx, 1.5, -8.1), (1.0, 2.0, 0.1), 34, 0)
    
    # Long teak table down center
    m.box(V(0, 0.8, -2), (1.5, 0.1, 10), 44)
    
    # Cement catalogues on table (grey boxes)
    for i, tx in enumerate([-4, -1.5, 1.5, 4]):
        m.box(V(tx, 0.95, -2), (0.8, 0.05, 1.2), 35, 0)
    
    # Durbar seating area - cushions
    for dx in [-6, -3, 3, 6]:
        m.box(V(dx, 0.15, 4), (1.2, 0.3, 1.0), 31, 1)


def construction_site(m):
    """KRS Dam construction site - half-built dam, cofferdams, stone quarries"""
    # River gorge terrain
    x = np.linspace(-20, 20, 120)
    z = np.linspace(-15, 25, 120)
    terrain(m, x, z, lambda x, z: -2 + 0.5 * np.abs(x) * 0.3 + 0.3 * np.sin(x * 0.4 + z * 0.3))
    
    # River water (upstream side)
    m.box(V(0, -1.5, 5), (15, 2, 10), 49, 0)
    
    # Half-built dam wall (masonry)
    for layer in range(8):
        y = layer * 1.2
        for bx in np.linspace(-12, 12, 25):
            # Stone blocks with Surkhi mortar (terracotta joints)
            m.box(V(bx + 0.2 * np.sin(layer), y + 0.6, -2), (0.8, 1.0, 1.5), 38, 0.3)
            # Mortar joint - terracotta
            if layer < 7:
                m.box(V(bx, y + 1.1, -2), (0.9, 0.1, 1.5), 38, 0.7)
    
    # Cofferdams
    m.box(V(-14, 0, 8), (4, 3, 6), 38, 0.5)
    m.box(V(10, 0, 8), (4, 3, 6), 38, 0.5)
    
    # Stone quarry piles
    for qx, qz in [(-18, -10), (18, -10), (-18, 15)]:
        for i in range(15):
            m.box(V(qx + np.random.uniform(-1, 1), 0.2 * i, qz + np.random.uniform(-1, 1)), 
                  (0.6, 0.4, 0.6), 38, np.random.uniform(0.2, 0.6))
    
    # Cement crates on "ships" (far upstream) - grey crates waiting
    for i in range(6):
        m.box(V(-15 + i * 2, 0.5, 20), (1.2, 1.0, 1.2), 35, 0)
    
    # Bullock carts with Surkhi baskets (terracotta)
    for i, (cx, cz) in enumerate([(-8, -5), (-4, -6), (0, -5), (4, -6), (8, -5)]):
        m.box(V(cx, 0.5, cz), (1.5, 0.6, 1.0), 44)
        # Terracotta baskets
        m.box(V(cx, 1.1, cz), (1.3, 0.8, 0.8), 38, 0.7)


def dam_face_monsoon(m):
    """Dam face during monsoon - water pressure, Surkhi particles fusing underwater"""
    # Steep gorge walls
    x = np.linspace(-25, 25, 150)
    z = np.linspace(-10, 30, 120)
    terrain(m, x, z, lambda x, z: -3 + 1.5 * np.abs(x) * 0.25 + 0.4 * np.sin(x * 0.3 + z * 0.2))
    
    # Monsoon-swollen river
    m.box(V(0, -1, 10), (20, 6, 20), 49, 0.2)
    
    # Dam wall - massive masonry with visible Surkhi joints
    for layer in range(18):
        y = layer * 1.3
        for bx in np.linspace(-14, 14, 29):
            # Stone blocks
            m.box(V(bx + 0.15 * np.sin(layer * 0.7), y + 0.65, -3), (0.9, 1.1, 1.8), 38, 0.2)
            # Surkhi mortar joints - terracotta, glowing when wet
            if layer < 17:
                m.box(V(bx, y + 1.2, -3), (0.95, 0.15, 1.8), 38, 0.8)
    
    # Automatic floodgates (top of dam)
    for gx in np.linspace(-12, 12, 12):
        m.box(V(gx, 23, -3.5), (1.5, 2.5, 0.8), 48, 0)
        # Gate mechanism
        m.rod(V(gx, 21, -4), V(gx, 24, -4), 0.1, 11)


def modern_krs(m):
    """Modern KRS Dam - Brindavan Gardens, floodgates, canals"""
    # Wide view of dam and gardens
    x = np.linspace(-30, 30, 180)
    z = np.linspace(-20, 40, 180)
    terrain(m, x, z, lambda x, z: 0.5 * np.sin(x * 0.15) * np.cos(z * 0.1) - 0.2 * np.abs(x) * 0.05)
    
    # Reservoir water
    m.box(V(0, -0.5, 15), (25, 3, 25), 49, 0.1)
    
    # KRS Dam - impressive masonry gravity dam
    for layer in range(25):
        y = layer * 1.4
        for bx in np.linspace(-16, 16, 33):
            m.box(V(bx + 0.1 * np.sin(layer * 0.5), y + 0.7, -4), (0.95, 1.2, 2.0), 38, 0.15)
    
    # Automatic floodgates - 48 gates
    for i, gx in enumerate(np.linspace(-14, 14, 24)):
        m.box(V(gx, 34, -4.5), (1.0, 2.0, 0.6), 48, 0)
        m.box(V(gx, 34, -5.5), (1.0, 2.0, 0.6), 48, 0)
    
    # Brindavan Gardens - terraced gardens with fountains
    for ty, tz in [(2, -8), (4, -10), (6, -12), (8, -14)]:
        for gx in np.linspace(-10, 10, 11):
            m.box(V(gx, ty, tz), (1.2, 0.3, 1.5), 31, 0.3)
            # Fountain jets
            if gx % 4 == 0:
                m.rod(V(gx, ty + 0.3, tz), V(gx, ty + 3, tz), 0.08, 34)
    
    # Canals stretching to horizon
    m.box(V(-20, 0, -16), (40, 1.5, 8), 49, 0.05)
    m.box(V(-20, 0, -24), (40, 1.5, 8), 49, 0.05)


def world(m):
    """Combined world - all sets positioned along Z axis for camera sweep"""
    # Court hall at Z = -2 to 10
    court_hall(m)
    
    # Construction site at Z = 10 to 30
    construction_site(m)
    
    # Dam face monsoon at Z = 30 to 50
    dam_face_monsoon(m)
    
    # Modern KRS at Z = 50 to 80
    modern_krs(m)


# ─── Animation ───

def animate(m, t):
    fx = m.air
    
    # ─── Shot 1: Court Hall (0-15s) ───
    if t < 15.0:
        court_time = t
        
        # Visvesvaraya at table (position -1, 0, 0)
        # He tears up catalogue at ~1s
        tear_gesture = gesture(court_time, 0.8, 2.5)
        look_up = gesture(court_time, 2.5, 5.0)
        
        h1, H1 = pose(m, court_time, visvesvaraya, V(-1, 0, 0),
                      yaw=0.3, turn=turn(court_time, 2, 8, 0.3, -0.2),
                      nod=0.15 * np.sin(4 * court_time) + 0.3 * tear_gesture - 0.2 * look_up,
                      expression="determined" if court_time < 3 else "smile",
                      id="visv")
        
        # British Engineer (position 2, 0, 0) - smiles at ~4s
        smile_gesture = gesture(court_time, 3.5, 6.0)
        h2, H2 = pose(m, court_time, british_engineer, V(2.5, 0, 0),
                      yaw=-0.5, turn=turn(court_time, 4, 10, -0.5, 0.3),
                      nod=0.1 * np.sin(3 * court_time) + 0.4 * smile_gesture,
                      expression="smile" if court_time > 4 else "neutral",
                      id="brit")
        
        # Colonial Expert (position 5, 0, 0) - shows blueprints at ~8s
        present = gesture(court_time, 7.5, 12.0)
        h3, H3 = pose(m, court_time, colonial_expert, V(5.5, 0, 0),
                      yaw=-0.3, turn=turn(court_time, 8, 14, -0.3, 0.5),
                      nod=0.15 * np.sin(2.5 * court_time) + 0.5 * present,
                      expression="neutral",
                      id="col")
        
        # Durbar members (background)
        for i, dx in enumerate([-6, -3, 3, 6]):
            h, H = pose(m, court_time, owner, V(dx, 0, 4),
                        yaw=pi, nod=0.1 * np.sin(2 * court_time + i),
                        expression="neutral", id=f"durbar{i}")
        
        # Catalogue tearing effect - particles
        if 0.8 < court_time < 2.5:
            # Paper particles
            pos = np.stack((
                -1 + np.random.uniform(-0.5, 0.5, 20),
                1.5 + np.random.uniform(0, 1, 20),
                np.random.uniform(-0.5, 0.5, 20)
            ), 1)
            fx.emit(pos, 0.05, 0.5, 3, np.random.randint(0, 1000))
        
        # Blueprint unfurling
        if 8 < court_time < 12:
            pos = np.stack((
                5.5 + np.random.uniform(-0.3, 0.3, 10),
                1.2 + np.random.uniform(0, 0.5, 10),
                np.random.uniform(-0.3, 0.3, 10)
            ), 1)
            fx.emit(pos, 0.08, 0.4, 2, np.random.randint(0, 1000))
    
    # ─── Shot 2: Construction Site (15-30s) ───
    elif t < 30.0:
        const_time = t - 15.0
        
        # Visvesvaraya overseeing construction
        h1, H1 = pose(m, const_time, visvesvaraya, V(-6, 0, 8),
                      yaw=0.8, turn=turn(const_time, 0, 5, 0.8, 0.5),
                      nod=0.2 * np.sin(3 * const_time),
                      expression="determined", id="visv2")
        
        # British Engineer looking worried at cement crates
        h2, H2 = pose(m, const_time, british_engineer, V(-10, 0, 20),
                      yaw=-0.5, nod=0.15 * np.sin(2.5 * const_time),
                      expression="surprised" if const_time > 8 else "neutral", id="brit2")
        
        # Colonial Expert checking plans
        h3, H3 = pose(m, const_time, colonial_expert, V(-2, 0, 10),
                      yaw=0.2, nod=0.1 * np.sin(2 * const_time),
                      expression="neutral", id="col2")
        
        # Monsoon clouds building - particle effect
        if const_time > 5:
            pos = np.stack((
                np.random.uniform(-15, 15, 30),
                np.random.uniform(5, 8, 30),
                np.random.uniform(5, 25, 30)
            ), 1)
            fx.emit(pos, 0.3, 0.3, 3, np.random.randint(0, 1000))
        
        # Water rising
        if const_time > 10:
            pos = np.stack((
                np.random.uniform(-12, 12, 20),
                np.random.uniform(-1, 2, 20),
                np.random.uniform(5, 15, 20)
            ), 1)
            fx.emit(pos, 0.15, 0.6, 3, np.random.randint(0, 1000))
    
    # ─── Shot 3: Dam Face During Monsoon (30-45s) ───
    elif t < 45.0:
        monsoon_time = t - 30.0
        
        # Visvesvaraya at dam base, confident
        h1, H1 = pose(m, monsoon_time, visvesvaraya, V(-9, 0, -3),
                      yaw=0.5, nod=0.1 * np.sin(2 * monsoon_time),
                      expression="determined", id="visv3")
        
        # Water pressure visualization - particles pushing against wall
        pressure = ease(0, 8, monsoon_time) * ease(15, 10, monsoon_time)
        if pressure > 0:
            for i in range(15):
                px = -14 + i * 1.0
                py = 2 + 8 * pressure
                pos = np.stack((
                    px + np.random.uniform(-0.3, 0.3, 8),
                    py + np.random.uniform(-1, 1, 8),
                    -3.5 + np.random.uniform(-0.3, 0.3, 8)
                ), 1)
                fx.emit(pos, 0.1, pressure * 0.8, 1, np.random.randint(0, 1000))
        
        # Surkhi particles fusing underwater - terracotta glow
        if monsoon_time > 5:
            fuse = ease(5, 15, monsoon_time)
            for layer in range(5, 15):
                y = layer * 1.3
                for bx in np.linspace(-12, 12, 10):
                    if np.random.random() < fuse * 0.3:
                        pos = np.stack((
                            bx + np.random.uniform(-0.2, 0.2, 3),
                            y + np.random.uniform(-0.3, 0.3, 3),
                            -3.2 + np.random.uniform(-0.1, 0.1, 3)
                        ), 1)
                        fx.emit(pos, 0.08, fuse * 0.7, 1, np.random.randint(0, 1000))
        
        # Rain particles
        pos = np.stack((
            np.random.uniform(-20, 20, 50),
            np.random.uniform(5, 15, 50),
            np.random.uniform(-5, 20, 50)
        ), 1)
        fx.emit(pos, 0.15, 0.7, 0, np.random.randint(0, 1000))
    
    # ─── Shot 4: Modern KRS Dam (45-51s) ───
    else:
        modern_time = t - 45.0
        
        # Wide establishing - no characters needed, just environment
        # Floodgates operating
        gate_motion = np.sin(modern_time * 2) * 0.1
        
        # Fountain particles at Brindavan Gardens
        if modern_time > 0:
            for gx in np.linspace(-10, 10, 11):
                if gx % 4 == 0:
                    pos = np.stack((
                        gx + np.random.uniform(-0.2, 0.2, 5),
                        3 + np.random.uniform(0, 2, 5),
                        -10 + np.random.uniform(-0.3, 0.3, 5)
                    ), 1)
                    fx.emit(pos, 0.1, 0.6, 0, np.random.randint(0, 1000))
        
        # Canal water flow
        pos = np.stack((
            np.random.uniform(-20, 20, 20),
            0.5 + np.random.uniform(0, 0.5, 20),
            np.random.uniform(-16, -24, 20)
        ), 1)
        fx.emit(pos, 0.1, 0.4, 3, np.random.randint(0, 1000))
    
    # Breath and ambient
    if t < 30:
        # Character breathing
        for actor_id in ["visv", "brit", "col", "visv2", "brit2", "col2", "visv3"]:
            try:
                # Get the last posed head position
                pass
            except:
                pass
        m.air.breath(V(0, 1.6, 0), eye3, t)


# ─── Sound Cues ───
cues = [
    (1.0, "thump"),      # Catalogue tear
    (4.5, "chime"),      # British engineer line
    (8.5, "click"),      # Blueprint unfurl
    (12.0, "pass"),      # Durbar nods
    (16.0, "rumble"),    # Monsoon approaching
    (22.0, "thump"),     # Water hits cofferdam
    (28.0, "crack"),     # Pressure builds
    (32.0, "rumble"),    # Monsoon hits dam
    (35.0, "thump"),     # Water pressure peak
    (38.0, "chime"),     # Surkhi fusion begins
    (42.0, "pass"),      # Particles locking
    (46.0, "chime"),     # Modern reveal
    (49.0, "thump"),     # Floodgates
    (51.0, "chime"),     # Final callback
]

# ─── Scene ───
scene = Scene(
    length=53.5,
    fps=30,
    shots=[court_shot, construction_shot, monsoon_shot, modern_shot],
    world=world,
    animate=animate,
    cast=(visvesvaraya, british_engineer, colonial_expert, owner),
    cues=cues,
    signs=("K R S   D A M", "S U R K H I", "B R I N D A V A N"),
)