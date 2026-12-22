"""Canavar dışındaki kapı kartlarının 3B modelleri: ırklar, sınıflar, lanetler, güçlendiriciler.

Irklar ve sınıflar ayakta duran kahramanlardır. Lanetler ve güçlendiriciler çoğunlukla havada süzülen,
kendi etrafında dönen nesnelerdir. Hepsi model3d.Builder ile koddan kurulur.
"""

import math

from .model3d import EMIT, Builder, _arm_anim, _axe, _staff, _sword, humanoid

sin, cos, pi = math.sin, math.cos, math.pi

GOLD = (230, 190, 80)
STEEL = (170, 172, 180)
WOOD = (110, 74, 42)


# =================================================================== ırklar

def elf():
    b = Builder()
    skin, green, hair = (240, 214, 190), (58, 120, 64), (240, 220, 140)
    H = humanoid(b, skin, green, (90, 70, 46), (70, 50, 30), h=1.05, bulk=0.9, head_r=0.2, eye=(60, 140, 90),
                 eye_glow=False, head_shape=(0.92, 1.1, 0.95), sleeves=green)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.25, -hr * 0.15), (hr * 1.05, hr * 1.0, hr * 1.02), hair, seg=10, rings=5, half=True)
    b.ellipsoid((0, hy - hr * 0.4, -hr * 0.55), (hr * 0.85, hr * 1.4, hr * 0.45), hair, seg=8, rings=5)
    for s in (-1, 1):
        b.cone((s * hr * 0.85, hy + hr * 0.1, 0), (s * hr * 1.9, hy + hr * 0.75, -hr * 0.3), 0.055, skin, seg=4)
    b.box((0, hy - hr * 0.45, hr * 0.85), (0.08, 0.02, 0.02), (150, 80, 70))
    b.use(H["body"])
    b.ellipsoid((0, 1.0, 0.0), (0.27, 0.06, 0.2), (90, 60, 30), seg=8, rings=3)
    cape = b.part((0, H["sh_y"], -0.12), lambda t, r: (0.06 * sin(t * 1.3) + 0.2 * r, 0, 0))
    b.poly([(-0.34, H["sh_y"], -0.18), (0.34, H["sh_y"], -0.18), (0.42, 0.35, -0.38), (-0.42, 0.35, -0.38)], (40, 90, 46))
    b.use(H["body"])
    b.tube((0.15, 1.1, -0.28), (-0.1, 1.75, -0.32), 0.06, 0.07, (100, 70, 40), seg=6)            # sadak
    for k in range(3):
        b.cone((-0.08 + k * 0.03, 1.72, -0.32), (-0.12 + k * 0.03, 1.92, -0.34), 0.03, (200, 60, 50), seg=3)
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    pts = [(hx, hy2 + 0.6 * sin(a), hz + 0.1 + 0.25 * cos(a)) for a in [-1.2 + i * 0.3 for i in range(9)]]
    b.chain(pts, [0.025] * len(pts), WOOD, seg=4)
    b.tube(pts[0], pts[-1], 0.006, 0.006, (230, 230, 220), seg=3, caps=False)
    return b.model(size=0.6)


def dwarf():
    b = Builder()
    skin, beard, cloth = (230, 180, 150), (190, 90, 40), (120, 50, 40)
    H = humanoid(b, skin, cloth, (80, 60, 40), (60, 40, 25), h=0.72, bulk=1.45, head_r=0.25, eye=(40, 30, 20),
                 eye_glow=False, head_shape=(1.0, 1.0, 1.0), sleeves=cloth)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.25, 0), (hr * 1.08, hr * 0.85, hr * 1.08), STEEL, seg=10, rings=4, half=True)
    b.tube((0, hy + hr * 0.22, 0), (0, hy + hr * 0.32, 0), hr * 1.1, hr * 1.1, (130, 132, 140), seg=10, caps=False)
    for s in (-1, 1):
        b.cone((s * hr * 0.9, hy + hr * 0.55, 0), (s * hr * 1.6, hy + hr * 1.4, 0.05), 0.06, (240, 232, 210), seg=5)
    b.sphere((0, hy - hr * 0.05, hr * 0.98), 0.075, (225, 150, 130), 7, 4)
    b.cone((0, hy - hr * 0.3, hr * 0.6), (0, hy - hr * 2.6, hr * 0.75), hr * 0.85, beard, seg=8)
    for s in (-1, 1):
        b.ellipsoid((s * hr * 0.45, hy - hr * 0.3, hr * 0.8), (hr * 0.35, hr * 0.15, hr * 0.12), beard, seg=6, rings=3)
    b.use(H["body"])
    b.ellipsoid((0, 0.68, 0.0), (0.42, 0.08, 0.32), (70, 46, 26), seg=10, rings=3)
    b.box((0, 0.68, 0.3), (0.12, 0.1, 0.03), GOLD)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.tube((hx, hy2 - 0.1, hz - 0.1), (hx, hy2 + 0.35, hz + 0.45), 0.035, 0.035, WOOD, seg=5)
    b.box((hx, hy2 + 0.4, hz + 0.5), (0.18, 0.18, 0.32), STEEL, rot=(-0.85, 0, 0))
    return b.model(size=0.48)


def orc_hero():
    b = Builder()
    skin = (100, 150, 70)
    H = humanoid(b, skin, (90, 70, 50), (60, 50, 40), (40, 30, 24), h=1.0, bulk=1.35, head_r=0.22, arm_r=0.11,
                 eye=(255, 200, 60), eye_glow=False, sleeves=skin)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.cone((s * hr * 0.4, hy - hr * 0.55, hr * 0.75), (s * hr * 0.48, hy, hr * 0.98), 0.04, (240, 235, 210), seg=4)
        b.cone((s * hr * 0.9, hy + hr * 0.1, 0), (s * hr * 1.5, hy + hr * 0.4, -0.05), 0.06, skin, seg=4)
    for k in range(5):
        b.box((0, hy + hr * 0.95, hr * (0.6 - k * 0.32)), (0.05, 0.14, 0.12), (190, 40, 30))
    b.use(H["body"])
    b.tube((-0.4, H["sh_y"], 0.15), (0.3, 1.0, 0.24), 0.04, 0.04, (60, 40, 30), seg=4)
    b.ellipsoid((-0.5, H["sh_y"] + 0.05, 0), (0.2, 0.12, 0.2), (80, 76, 72), seg=8, rings=3, half=True)
    b.use(H["arms"][1])
    _sword(b, H["hands"][1], color=(150, 150, 160), length=1.0, guard=(70, 60, 50))
    return b.model(size=0.6)


def goblin_hero():
    b = Builder()
    skin, hood = (120, 170, 70), (110, 80, 50)
    H = humanoid(b, skin, hood, (80, 60, 40), (60, 40, 25), h=0.7, bulk=0.85, head_r=0.25, eye=(255, 220, 60),
                 eye_glow=False, head_shape=(1.1, 0.95, 1.0))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.cone((s * hr * 0.9, hy + hr * 0.1, 0), (s * hr * 2.3, hy + hr * 0.45, -hr * 0.25), 0.08, skin, seg=4)
    b.cone((0, hy, hr * 0.85), (0, hy - hr * 0.4, hr * 1.5), 0.06, skin, seg=5)
    b.ellipsoid((0, hy + hr * 0.2, -hr * 0.2), (hr * 1.1, hr * 1.0, hr * 1.05), hood, seg=10, rings=5, half=True)
    b.cone((0, hy + hr * 0.6, -hr * 0.6), (0, hy + hr * 0.2, -hr * 1.8), hr * 0.5, hood, seg=6)
    b.box((0, hy - hr * 0.45, hr * 0.85), (0.16, 0.04, 0.03), (50, 30, 20))
    for s in (-1, 1):
        b.cone((s * 0.05, hy - hr * 0.42, hr * 0.88), (s * 0.05, hy - hr * 0.6, hr * 0.88), 0.015, (250, 250, 240), seg=3)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.tube((hx, hy2, hz + 0.05), (hx, hy2 + 0.12, hz + 0.45), 0.035, 0.006, (190, 195, 205), seg=4)
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.ellipsoid((hx, hy2 - 0.1, hz), (0.12, 0.14, 0.12), (150, 110, 60), seg=8, rings=5)
    for k in range(3):
        b.tube((hx - 0.05 + k * 0.05, hy2 + 0.04, hz), (hx - 0.05 + k * 0.05, hy2 + 0.05, hz), 0.035, 0.035, GOLD, seg=6, flags=EMIT)
    return b.model(size=0.45)


# =================================================================== sınıflar

def barbarian():
    b = Builder()
    skin, fur = (215, 160, 120), (120, 88, 56)
    H = humanoid(b, skin, skin, (100, 70, 40), (70, 46, 28), h=1.05, bulk=1.45, head_r=0.22, arm_r=0.12,
                 eye=(60, 40, 30), eye_glow=False, sleeves=skin, torso_shape=(1.05, 1.0))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.1, -hr * 0.3), (hr * 1.05, hr * 1.2, hr * 0.85), (150, 70, 30), seg=10, rings=5)
    b.ellipsoid((0, hy - hr * 0.6, hr * 0.55), (hr * 0.6, hr * 0.45, hr * 0.4), (150, 70, 30), seg=8, rings=4)
    b.box((0, hy + hr * 0.42, hr * 0.85), (0.24, 0.03, 0.03), (90, 40, 20))
    b.use(H["body"])
    b.ellipsoid((0, 0.95, 0.0), (0.4, 0.16, 0.3), fur, seg=10, rings=4)
    for s in (-1, 1):
        b.ellipsoid((s * 0.5, H["sh_y"] + 0.02, -0.02), (0.24, 0.15, 0.24), fur, seg=8, rings=4)
    b.tube((-0.45, H["sh_y"], 0.2), (0.35, 0.95, 0.26), 0.035, 0.035, (80, 50, 30), seg=4)
    for i in range(3):
        b.box((-0.1 + i * 0.14, 1.32 + 0.04 * i, 0.27), (0.1, 0.05, 0.03), (190, 130, 100))
    for arm in H["arms"]:
        arm.anim = (lambda s: lambda t, r: (-0.15 * sin(t * 1.3 + s) - 2.6 * r, 0, s * (0.15 + 0.2 * r)))(1 if arm is H["arms"][1] else -1)
    b.use(H["arms"][1])
    _sword(b, H["hands"][1], color=(190, 195, 205), length=1.55, guard=(120, 90, 50))
    return b.model(size=0.62)


def wizard():
    b = Builder()
    robe, beard = (52, 70, 150), (235, 235, 240)
    star = lambda i, j: (230, 200, 90) if (i * 7 + j * 3) % 11 == 0 else robe
    H = humanoid(b, (235, 200, 175), robe, robe, robe, robe=robe, h=1.0, head_r=0.2, eye=(80, 160, 255), eye_glow=False,
                 sleeves=robe)
    b.use(H["body"])
    b.tube((0, H["sh_y"] - 0.1, 0), (0, 0.02, 0), 0.3, 0.52, robe, seg=12)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.cone((0, hy - hr * 0.2, hr * 0.5), (0, hy - hr * 3.4, hr * 0.9), hr * 0.85, beard, seg=8)
    b.ellipsoid((0, hy - hr * 0.35, hr * 0.75), (hr * 0.7, hr * 0.3, hr * 0.25), beard, seg=8, rings=3)
    b.tube((0, hy + hr * 0.55, 0), (0, hy + hr * 0.65, 0), hr * 2.0, hr * 2.0, robe, seg=14)
    b.tube((0, hy + hr * 0.6, 0), (-0.25, hy + hr * 4.0, -0.25), hr * 1.0, 0.0, robe, seg=12)
    for x, y, z in ((-0.1, hy + hr * 1.6, hr * 0.7), (0.08, hy + hr * 2.4, hr * 0.45), (-0.05, hy + hr * 1.1, -hr * 0.9)):
        b.sphere((x, y, z), 0.03, (255, 230, 120), 5, 3, EMIT)
    b.cone((0, hy, hr * 0.85), (0, hy - hr * 0.2, hr * 1.25), 0.05, (230, 190, 170), seg=5)
    b.use(H["arms"][1])
    _staff(b, H["hands"][1], orb=(120, 220, 255), wood=(90, 64, 40), length=1.9)
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.sphere((hx, hy2 + 0.12, hz + 0.1), 0.07, (160, 120, 255), 6, 4, EMIT)
    b.glow((hx, hy2 + 0.12, hz + 0.17), (0, 0, 1), (160, 120, 255), 0.3)
    return b.model(size=0.62)


def priest():
    b = Builder()
    robe, trim = (236, 232, 220), (220, 180, 70)
    H = humanoid(b, (230, 196, 170), robe, robe, robe, robe=robe, h=1.0, head_r=0.21, eye=(60, 50, 40), eye_glow=False,
                 sleeves=robe)
    b.use(H["body"])
    b.box((0, 1.0, 0.33), (0.12, 1.1, 0.03), trim)
    b.tube((0, 0.06, 0), (0, 0.12, 0), 0.5, 0.48, trim, seg=12, caps=False)
    b.box((0, 1.35, 0.28), (0.05, 0.24, 0.03), (255, 220, 110), flags=EMIT)
    b.box((0, 1.4, 0.28), (0.16, 0.05, 0.03), (255, 220, 110), flags=EMIT)
    b.glow((0, 1.38, 0.31), (0, 0, 1), (255, 220, 110), 0.3)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.35, -hr * 0.1), (hr * 0.9, hr * 0.6, hr * 0.9), (130, 90, 60), seg=10, rings=4, half=True)
    b.ring((0, hy + hr * 1.45, -0.05), hr * 0.95, 0.02, (255, 225, 120), axis="y", seg=16, flags=EMIT)
    b.glow((0, hy + hr * 1.45, 0.1), (0, 0.5, 1), (255, 225, 120), 0.5)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.tube((hx, hy2 - 0.1, hz - 0.05), (hx, hy2 + 0.25, hz + 0.45), 0.03, 0.03, WOOD, seg=5)
    b.sphere((hx, hy2 + 0.3, hz + 0.52), 0.1, STEEL, 8, 5)
    for d in ((0.1, 0, 0), (-0.1, 0, 0), (0, 0.1, 0), (0, 0, 0.1)):
        b.cone((hx, hy2 + 0.3, hz + 0.52), (hx + d[0] * 1.6, hy2 + 0.3 + d[1] * 1.6, hz + 0.52 + d[2] * 1.6), 0.03, STEEL, seg=3)
    return b.model(size=0.6)


def bard():
    b = Builder()
    red, yellow = (170, 40, 50), (230, 190, 70)
    H = humanoid(b, (235, 200, 170), red, yellow, (90, 50, 30), h=1.0, bulk=1.0, head_r=0.21, eye=(60, 40, 30),
                 eye_glow=False, sleeves=yellow)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.75, 0), (hr * 1.7, hr * 0.12, hr * 1.5), (60, 40, 80), seg=12, rings=2)
    b.ellipsoid((0, hy + hr * 0.85, 0), (hr * 0.95, hr * 0.5, hr * 0.95), (60, 40, 80), seg=10, rings=4, half=True)
    b.poly([(hr * 0.6, hy + hr * 0.9, 0), (hr * 1.6, hy + hr * 2.4, -0.2), (hr * 1.9, hy + hr * 2.2, -0.3), (hr * 0.9, hy + hr * 0.8, -0.05)],
           (240, 80, 60))
    b.ellipsoid((0, hy - hr * 0.55, hr * 0.7), (hr * 0.25, hr * 0.15, hr * 0.15), (120, 70, 40), seg=6, rings=3)
    b.use(H["body"])
    for i in range(4):
        b.box((0, 1.0 + i * 0.14, 0.24), (0.36, 0.04, 0.02), yellow)
    cape = b.part((0, H["sh_y"], -0.12), lambda t, r: (0.08 * sin(t * 1.4) + 0.2 * r, 0, 0))
    b.poly([(-0.36, H["sh_y"], -0.18), (0.36, H["sh_y"], -0.18), (0.45, 0.9, -0.35), (-0.45, 0.9, -0.35)], (60, 40, 80))
    # ud: göğsünün önünde, sol elinde
    lute = b.part((0, 1.2, 0.3), lambda t, r: (0, 0, 0.06 * sin(t * 5)))
    b.ellipsoid((0.12, 1.05, 0.34), (0.22, 0.26, 0.09), (170, 110, 50), seg=10, rings=5)
    b.tube((0.12, 1.05, 0.44), (0.12, 1.05, 0.45), 0.06, 0.06, (40, 24, 14), seg=8)
    b.box((-0.2, 1.38, 0.36), (0.06, 0.48, 0.05), (90, 60, 30), rot=(0, 0, 0.8))
    b.box((-0.4, 1.58, 0.36), (0.09, 0.12, 0.06), (70, 46, 24), rot=(0, 0, 0.8))
    for arm in H["arms"]:
        arm.anim = (lambda s: lambda t, r: (-0.9 - 0.06 * sin(t * 8 + s) - 0.5 * r, 0, s * 0.35 + (0.08 * sin(t * 8) if s > 0 else 0)))(1 if arm is H["arms"][1] else -1)
    return b.model(size=0.6)


# =================================================================== lanetler

def black_cat():
    b = Builder()
    fur = (34, 30, 38)
    b.ellipsoid((0, 0.45, -0.1), (0.3, 0.42, 0.32), fur, seg=10, rings=6)
    for s in (-1, 1):
        b.tube((s * 0.14, 0.4, 0.15), (s * 0.13, 0.03, 0.22), 0.06, 0.05, fur, seg=5)
        b.ellipsoid((s * 0.13, 0.03, 0.26), (0.07, 0.04, 0.09), fur, seg=6, rings=3)
        b.ellipsoid((s * 0.22, 0.12, -0.15), (0.1, 0.12, 0.18), fur, seg=7, rings=4)
    tail = b.part((0, 0.15, -0.4), lambda t, r: (0, 0.35 * sin(t * 1.6), 0.1 * sin(t * 1.1)))
    b.chain([(0, 0.15, -0.4), (0.3, 0.1, -0.55), (0.5, 0.3, -0.5), (0.55, 0.6, -0.42), (0.45, 0.8, -0.35)],
            [0.06, 0.055, 0.05, 0.045, 0.035], fur, seg=6)
    head = b.part((0, 0.8, 0.05), lambda t, r: (-0.25 * r + 0.06 * sin(t * 1.2), 0.3 * sin(t * 0.7), 0.08 * sin(t * 0.9)))
    b.ellipsoid((0, 0.95, 0.08), (0.24, 0.2, 0.21), fur, seg=10, rings=6)
    for s in (-1, 1):
        b.cone((s * 0.13, 1.08, 0.02), (s * 0.2, 1.3, 0.0), 0.08, fur, seg=4)
        b.cone((s * 0.13, 1.1, 0.06), (s * 0.18, 1.24, 0.05), 0.04, (150, 80, 100), seg=4)
        for k in (-1, 1):
            b.tube((s * 0.05, 0.9, 0.27), (s * 0.32, 0.91 + k * 0.04, 0.25), 0.004, 0.002, (200, 200, 200), seg=3, caps=False)
    b.ellipsoid((0, 0.9, 0.26), (0.08, 0.06, 0.05), fur, seg=6, rings=3)
    b.sphere((0, 0.93, 0.3), 0.025, (180, 90, 110), 5, 3)
    b.eyes(0.99, 0.24, 0.085, 0.045, (255, 220, 40))
    return b.model(size=0.4)


def frog():
    b = Builder()
    green, belly = (80, 160, 70), (200, 220, 150)
    b.ellipsoid((0, 0.35, 0), (0.42, 0.32, 0.38), green, seg=12, rings=7)
    b.ellipsoid((0, 0.3, 0.15), (0.3, 0.24, 0.25), belly, seg=10, rings=5)
    for s in (-1, 1):
        b.ellipsoid((s * 0.38, 0.15, -0.05), (0.14, 0.15, 0.28), green, seg=8, rings=4)
        b.ellipsoid((s * 0.42, 0.02, 0.22), (0.12, 0.03, 0.12), green, seg=7, rings=2)
        b.tube((s * 0.2, 0.3, 0.25), (s * 0.24, 0.03, 0.36), 0.05, 0.04, green, seg=5)
        b.sphere((s * 0.18, 0.72, 0.12), 0.13, green, 8, 5)
        b.sphere((s * 0.18, 0.74, 0.22), 0.07, (250, 250, 230), 7, 4)
        b.sphere((s * 0.18, 0.74, 0.28), 0.035, (20, 20, 20), 5, 3)
    head = b.part((0, 0.5, 0.3), lambda t, r: (-0.3 * r, 0, 0))
    b.ellipsoid((0, 0.52, 0.36), (0.16, 0.08, 0.06), (230, 60, 90), seg=8, rings=4)      # öpücük dudakları
    b.ellipsoid((0, 0.46, 0.38), (0.13, 0.06, 0.05), (210, 40, 70), seg=8, rings=4)
    b.use(b.parts[0])
    for i in range(5):                                                                   # küçük taç
        a = -1.0 + i * 0.5
        b.cone((sin(a) * 0.13, 0.62, 0.05 + cos(a) * 0.1), (sin(a) * 0.14, 0.8, 0.05 + cos(a) * 0.11), 0.035, GOLD, seg=4)
    b.ring((0, 0.63, 0.05), 0.13, 0.025, GOLD, axis="y", seg=10)
    hearts = b.part((0, 0, 0), lambda t, r: (0, 0, 0, 0, (t * 0.35) % 0.6, 0))
    for x, y in ((-0.35, 0.9), (0.4, 1.05), (0.05, 1.2)):
        b.sphere((x, y, 0.2), 0.05, (255, 110, 150), 6, 4, EMIT)
        b.glow((x, y, 0.25), (0, 0, 1), (255, 110, 150), 0.18)
    return b.model(size=0.36)


def flying_hat():
    b = Builder()
    hat, band = (60, 46, 110), (200, 160, 60)
    b.ellipsoid((0, 0.0, 0), (0.5, 0.05, 0.45), hat, seg=14, rings=3)
    b.tube((0, 0.02, 0), (0.08, 0.75, -0.08), 0.26, 0.0, hat, seg=12)
    b.tube((0, 0.05, 0), (0, 0.13, 0), 0.26, 0.24, band, seg=12, caps=False)
    b.box((0, 0.09, 0.26), (0.1, 0.09, 0.02), GOLD)
    for s in (-1, 1):
        b.part((s * 0.25, 0.15, -0.05), (lambda s: lambda t, r: (0, 0, s * (0.7 * sin(t * 9) + 0.2)))(s))
        pts = [(s * 0.25, 0.15, -0.05), (s * 0.55, 0.35, -0.1), (s * 0.85, 0.3, -0.1), (s * 0.75, 0.15, -0.08), (s * 0.6, 0.1, -0.06)]
        b.poly(pts, (240, 240, 250))
        b.poly([(s * 0.3, 0.12, -0.05), (s * 0.55, 0.08, -0.08), (s * 0.7, 0.0, -0.06)], (220, 220, 235))
    return b.model(size=0.32, float_h=0.9, bob=0.15, turntable=True)


def rusty_armor():
    b = Builder()
    rust, dark = (160, 96, 52), (96, 56, 34)
    spots = lambda i, j: dark if (i * 5 + j * 7) % 6 == 0 else rust
    b.tube((0, 0.0, 0), (0, 1.0, 0), 0.04, 0.04, WOOD, seg=5)
    b.box((0, 0.02, 0), (0.5, 0.04, 0.5), WOOD)
    b.box((0, 1.0, 0), (0.6, 0.04, 0.04), WOOD)
    b.ellipsoid((0, 1.15, 0.02), (0.36, 0.42, 0.22), rust, seg=12, rings=7, color_fn=spots)
    for s in (-1, 1):
        b.ellipsoid((s * 0.3, 1.36, 0), (0.17, 0.12, 0.17), rust, seg=8, rings=4, half=True, color_fn=spots)
    b.ellipsoid((0, 0.72, 0.0), (0.33, 0.1, 0.22), dark, seg=10, rings=3)
    for k in range(4):                                       # dökülen pas parçaları
        def fall(t, r, k=k):
            q = (t * 0.6 + k * 0.25) % 1.0
            return (q * 3, q * 2, 0, 0.1 * k - 0.15, -q * 1.1, 0.25)
        b.part((0, 0.9, 0.2), fall)
        b.box((0, 0.9, 0.2), (0.06, 0.04, 0.02), dark)
    return b.model(size=0.48, turntable=True)


def boot_worm():
    b = Builder()
    leather = (110, 70, 40)
    b.tube((0, 0.15, -0.05), (0, 0.85, -0.05), 0.2, 0.22, leather, seg=10)
    b.ellipsoid((0, 0.14, 0.15), (0.2, 0.14, 0.38), leather, seg=10, rings=5)
    b.ellipsoid((0, 0.02, 0.12), (0.22, 0.03, 0.42), (50, 34, 22), seg=10, rings=2)
    b.tube((0, 0.8, -0.05), (0, 0.88, -0.05), 0.23, 0.23, (80, 50, 30), seg=10, caps=False)
    for i in range(4):
        b.sphere((0.12, 0.4 + i * 0.1, 0.13), 0.02, GOLD, 4, 3)
    b.ellipsoid((-0.14, 0.18, 0.38), (0.07, 0.06, 0.02), (20, 14, 10), seg=8, rings=3)          # delik
    b.part((-0.14, 0.18, 0.38), lambda t, r: (0.3 * sin(t * 3), 0.5 * sin(t * 2.1), 0))
    pts = [(-0.14, 0.18, 0.38), (-0.16, 0.3, 0.52), (-0.1, 0.45, 0.58), (-0.02, 0.55, 0.55)]
    b.chain(pts, [0.05, 0.05, 0.045, 0.04], (220, 140, 150), seg=6)
    b.eyes(0.57, 0.59, 0.025, 0.015, (20, 20, 20), glow=False, x0=-0.02)
    b.part((0, 0.85, -0.05), lambda t, r: (0.4 * sin(t * 2.6) - 0.5 * r, 0.6 * sin(t * 1.7), 0))
    pts = [(0, 0.85, -0.05), (0.05, 1.05, 0.0), (0.0, 1.2, 0.08)]
    b.chain(pts, [0.06, 0.055, 0.05], (220, 140, 150), seg=6)
    b.eyes(1.24, 0.12, 0.03, 0.018, (20, 20, 20), glow=False)
    return b.model(size=0.42, turntable=True)


def genie():
    b = Builder()
    blue, gold = (80, 140, 220), GOLD
    b.tube((0, 0.95, 0), (0.25, 0.1, -0.2), 0.3, 0.02, (120, 180, 240), seg=10, flags=EMIT)
    b.glow((0.1, 0.5, 0.1), (0, 0, 1), (120, 180, 240), 0.6)
    b.ellipsoid((0, 1.25, 0), (0.34, 0.38, 0.24), blue, seg=12, rings=7)
    b.ellipsoid((0, 1.0, 0), (0.3, 0.1, 0.22), (150, 40, 120), seg=10, rings=3)
    head = b.part((0, 1.6, 0), lambda t, r: (-0.2 * r + 0.05 * sin(t * 1.2), 0.25 * sin(t * 0.6), 0))
    b.sphere((0, 1.8, 0), 0.21, blue, 10, 6)
    b.ellipsoid((0, 2.02, -0.02), (0.07, 0.07, 0.07), (20, 20, 40), seg=6, rings=4)
    b.cone((0, 2.06, -0.02), (0.15, 2.35, -0.2), 0.04, (20, 20, 40), seg=4)
    b.eyes(1.82, 0.19, 0.075, 0.03, (255, 240, 120))
    for s in (-1, 1):
        b.ring((s * 0.21, 1.72, 0.0), 0.04, 0.012, gold, axis="x", seg=8)
        b.cone((s * 0.18, 1.85, 0), (s * 0.32, 1.92, -0.05), 0.04, blue, seg=4)
    b.box((0, 1.72, 0.19), (0.12, 0.025, 0.02), (40, 30, 60), rot=(0, 0, 0.2))
    for s in (-1, 1):
        b.part((s * 0.4, 1.5, 0), (lambda s: lambda t, r: (-1.2 - 0.1 * sin(t * 1.4) - 0.5 * r, 0, s * 0.9))(s))
        b.sphere((s * 0.4, 1.5, 0), 0.1, blue, 7, 4)
        b.tube((s * 0.4, 1.5, 0), (s * 0.45, 1.0, 0.05), 0.08, 0.07, blue, seg=6)
        b.ring((s * 0.45, 1.05, 0.05), 0.07, 0.018, gold, axis="y", seg=8)
    b.use(b.parts[0])
    b.ellipsoid((0.0, 1.22, 0.34), (0.14, 0.16, 0.12), (150, 110, 60), seg=8, rings=5)   # çalınmış eşya çuvalı
    b.sphere((0.02, 1.36, 0.4), 0.035, gold, 5, 3, EMIT)
    return b.model(size=0.55, float_h=0.1, bob=0.1)


def masks():
    b = Builder()
    for k, (col, mood) in enumerate((((230, 190, 80), 1), ((190, 194, 205), -1))):
        x = -0.3 + k * 0.6
        b.part((x, 0.0, 0), (lambda k: lambda t, r: (0.15 * sin(t * 1.3 + k * 2), 0.4 * sin(t * 0.9 + k * 3), 0.2 * sin(t + k)))(k))
        b.ellipsoid((x, 0.0, 0), (0.3, 0.38, 0.14), col, seg=12, rings=6, half=False)
        for s in (-1, 1):
            b.ellipsoid((x + s * 0.11, 0.08, 0.12), (0.07, 0.04, 0.03), (20, 16, 24), seg=8, rings=3)
            b.box((x + s * 0.11, 0.17, 0.12), (0.12, 0.025, 0.02), (40, 30, 30), rot=(0, 0, -s * mood * 0.35))
        for i in range(5):
            a = -0.6 + i * 0.3
            y = -0.14 - mood * 0.05 * cos(a * 2.2)
            b.box((x + sin(a) * 0.13, y, 0.13), (0.06, 0.03, 0.02), (60, 20, 30), rot=(0, 0, -mood * a * 0.8))
    b.use(b.parts[0])
    b.sphere((0, -0.35, 0.05), 0.06, (200, 60, 200), 6, 4, EMIT)
    b.glow((0, -0.35, 0.11), (0, 0, 1), (200, 60, 200), 0.3)
    return b.model(size=0.38, float_h=0.9, bob=0.12)


def mirror():
    b = Builder()
    frame = (90, 60, 90)
    b.ellipsoid((0, 1.2, 0), (0.42, 0.62, 0.03), (150, 70, 220), seg=14, rings=6, flags=EMIT)
    b.glow((0, 1.2, 0.06), (0, 0, 1), (170, 90, 240), 0.9)
    b.ellipsoid((0, 1.2, -0.04), (0.44, 0.64, 0.03), (40, 30, 44), seg=14, rings=4)
    for i in range(18):
        a = 2 * pi * i / 18
        b.sphere((sin(a) * 0.46, 1.2 + cos(a) * 0.66, 0.0), 0.065, frame if i % 2 else GOLD, 6, 4)
    b.cone((0, 1.86, 0.0), (0, 2.1, 0.0), 0.08, GOLD, seg=5)
    for s in (-1, 1):
        b.tube((s * 0.3, 0.75, -0.02), (s * 0.45, 0.0, 0.15), 0.04, 0.03, frame, seg=5)
        b.tube((s * 0.3, 0.75, -0.02), (s * 0.4, 0.0, -0.3), 0.04, 0.03, frame, seg=5)
    b.part((0, 1.2, 0.05), lambda t, r: (0, 0, t * 0.8))
    for i in range(3):                                       # aynanın içinde dönen kıvılcımlar
        a = 2 * pi * i / 3
        b.sphere((sin(a) * 0.22, 1.2 + cos(a) * 0.3, 0.06), 0.03, (255, 200, 255), 5, 3, EMIT)
    return b.model(size=0.6, turntable=True)


def storm_cloud():
    b = Builder()
    cloud = (70, 70, 84)
    for x, y, z, r in ((0, 1.6, 0, 0.36), (-0.38, 1.5, 0.05, 0.28), (0.4, 1.52, -0.02, 0.3), (-0.15, 1.82, -0.05, 0.27),
                       (0.2, 1.8, 0.05, 0.25), (0.65, 1.45, 0.0, 0.2), (-0.65, 1.42, 0.0, 0.18)):
        b.sphere((x, y, z), r, cloud, 9, 5)
    bolt = [(0.05, 1.3, 0.15), (-0.12, 0.95, 0.15), (0.06, 0.95, 0.15), (-0.15, 0.45, 0.15), (0.2, 1.05, 0.15), (0.02, 1.05, 0.15), (0.18, 1.3, 0.15)]
    b.part((0, 1.0, 0.15), lambda t, r: (0, 0, 0, 0, 0 if (t * 2.3) % 1.0 < 0.55 else 40, 0))
    b.poly(bolt, (255, 240, 120), flags=EMIT)
    b.glow((0.0, 0.9, 0.2), (0, 0, 1), (255, 240, 140), 0.5)
    for k in range(8):                                        # yağmur
        def rain(t, r, k=k):
            q = (t * 1.2 + k * 0.137) % 1.0
            return (0, 0, 0, 0, -q * 1.1, 0)
        x = -0.55 + k * 0.16
        b.part((x, 1.3, 0.1), rain)
        b.tube((x, 1.3, 0.1 + (k % 3) * 0.05), (x, 1.18, 0.1 + (k % 3) * 0.05), 0.012, 0.012, (120, 170, 230), seg=3)
    b.use(b.parts[0])
    b.ring((0.0, 0.25, 0.1), 0.2, 0.04, STEEL, axis="z", seg=10)        # kırık nal
    b.box((0.0, 0.07, 0.1), (0.12, 0.08, 0.06), (40, 36, 44))
    return b.model(size=0.55, turntable=False)


def leaky_purse():
    b = Builder()
    leather = (140, 96, 54)
    b.ellipsoid((0, 1.2, 0), (0.36, 0.38, 0.34), leather, seg=12, rings=7)
    b.tube((0, 1.52, 0), (0, 1.7, 0), 0.14, 0.2, leather, seg=10)
    b.ring((0, 1.55, 0), 0.15, 0.025, (80, 50, 30), axis="y", seg=10)
    b.ellipsoid((0.0, 0.86, 0.08), (0.09, 0.04, 0.06), (24, 14, 8), seg=8, rings=3)          # delik
    for k in range(6):                                        # dökülen altınlar
        def coin(t, r, k=k):
            q = (t * 0.9 + k / 6) % 1.0
            return (q * 6 + k, q * 3, 0, 0.08 * sin(k * 2.1) * q * 3, -q * 0.85, 0.05 * q)
        b.part((0, 0.82, 0.1), coin)
        b.tube((0, 0.82, 0.08), (0, 0.84, 0.08), 0.06, 0.06, (240, 200, 70), seg=8, flags=EMIT)
    b.use(b.parts[0])
    for i in range(5):
        a = i * 1.3
        b.tube((sin(a) * 0.25, 0.03, cos(a) * 0.25), (sin(a) * 0.25, 0.06, cos(a) * 0.25), 0.07, 0.07, (230, 190, 70), seg=8)
    return b.model(size=0.5, turntable=True)


# =================================================================== güçlendiriciler / zayıflatıcılar

def rage_skull():
    b = Builder()
    bone = (230, 220, 200)
    b.ellipsoid((0, 1.2, 0), (0.3, 0.32, 0.32), bone, seg=12, rings=7)
    b.box((0, 0.9, 0.12), (0.34, 0.12, 0.22), bone)
    for s in (-1, 1):
        b.sphere((s * 0.11, 1.2, 0.25), 0.08, (20, 14, 12), 7, 4)
    b.eyes(1.2, 0.3, 0.11, 0.04, (255, 60, 30))
    for i in range(5):
        b.box((-0.1 + i * 0.05, 0.86, 0.23), (0.035, 0.06, 0.02), (250, 246, 236))
    for k in range(9):                                        # öfke alevleri
        a = 2 * pi * k / 9
        b.part((sin(a) * 0.3, 1.25, cos(a) * 0.3), (lambda k: lambda t, r: (0, 0, 0, 0, 0.06 * sin(t * 9 + k), 0))(k))
        base = (sin(a) * 0.3, 1.3 + 0.1 * cos(a * 2), cos(a) * 0.3)
        b.cone(base, (sin(a) * 0.42, 1.75 + 0.1 * (k % 2), cos(a) * 0.42), 0.09, (255, 120 + 15 * (k % 3), 30), seg=4, flags=EMIT)
    b.use(b.parts[0])
    b.glow((0, 1.5, 0.3), (0, 0, 1), (255, 110, 30), 0.7)
    b.ellipsoid((0, 0.72, 0.08), (0.12, 0.06, 0.08), (240, 250, 240), seg=6, rings=3)   # köpük
    return b.model(size=0.5, float_h=0.0, bob=0.1, turntable=True)


def growth_potion():
    b = Builder()
    glass = (190, 220, 230)
    b.sphere((0, 0.55, 0), 0.42, (110, 230, 80), 12, 7)
    b.ellipsoid((-0.15, 0.72, 0.3), (0.08, 0.12, 0.04), (240, 255, 240), seg=6, rings=3, flags=EMIT)
    b.glow((0, 0.6, 0.4), (0, 0, 1), (130, 240, 100), 0.8)
    b.tube((0, 0.9, 0), (0, 1.3, 0), 0.12, 0.12, glass, seg=10)
    b.tube((0, 1.3, 0), (0, 1.42, 0), 0.15, 0.15, (150, 100, 60), seg=10)
    b.box((0, 0.55, 0.43), (0.3, 0.2, 0.02), (240, 230, 200))
    for k in range(4):                                        # büyüme okları
        def up(t, r, k=k):
            q = (t * 0.6 + k / 4) % 1.0
            return (0, 0, 0, 0, q * 0.9, 0)
        a = 2 * pi * k / 4 + 0.4
        x, z = sin(a) * 0.65, cos(a) * 0.65
        b.part((x, 0.3, z), up)
        b.tube((x, 0.2, z), (x, 0.45, z), 0.04, 0.04, (120, 255, 120), seg=4, flags=EMIT)
        b.cone((x, 0.45, z), (x, 0.62, z), 0.1, (120, 255, 120), seg=4, flags=EMIT)
    return b.model(size=0.5, float_h=0.2, bob=0.1, turntable=True)


def armored():
    b = Builder()
    b.ellipsoid((0, 0.9, 0.0), (0.48, 0.62, 0.08), (150, 40, 40), seg=14, rings=7)
    b.ellipsoid((0, 0.9, -0.03), (0.52, 0.66, 0.08), STEEL, seg=14, rings=5)
    b.sphere((0, 0.9, 0.08), 0.12, GOLD, 8, 5)
    b.box((0, 0.9, 0.07), (0.08, 1.0, 0.03), GOLD)
    b.box((0, 1.05, 0.07), (0.75, 0.08, 0.03), GOLD)
    b.part((0.0, 1.7, 0.0), lambda t, r: (0, 0.3 * sin(t * 0.8), 0))
    b.ellipsoid((0, 1.75, 0.0), (0.24, 0.28, 0.26), STEEL, seg=10, rings=6)
    b.box((0, 1.72, 0.24), (0.3, 0.05, 0.04), (20, 20, 24))
    b.box((0, 1.6, 0.25), (0.05, 0.16, 0.04), (140, 142, 150))
    b.cone((0, 2.0, 0), (0, 2.25, -0.2), 0.05, (200, 40, 40), seg=4)
    return b.model(size=0.58, turntable=True, float_h=0.1, bob=0.06)


def old_and_tired():
    b = Builder()
    b.chain([(0.1, 0.0, 0), (0.1, 1.3, 0), (0.0, 1.5, 0), (-0.2, 1.48, 0), (-0.25, 1.35, 0)], [0.04, 0.04, 0.04, 0.04, 0.035], WOOD, seg=6)
    b.part((0, 1.0, 0.25), lambda t, r: (0.1 * sin(t * 1.2), 0.3 * sin(t * 0.7), 0))
    for s in (-1, 1):
        b.ring((s * 0.17, 1.0, 0.25), 0.12, 0.018, (60, 50, 40), axis="z", seg=12)
        b.ellipsoid((s * 0.17, 1.0, 0.25), (0.11, 0.11, 0.01), (200, 220, 240), seg=10, rings=2)
    b.tube((-0.05, 1.0, 0.25), (0.05, 1.0, 0.25), 0.015, 0.015, (60, 50, 40), seg=4)
    b.use(b.parts[0])
    b.part((0, 0.5, 0.25), lambda t, r: (0, 0, 0, 0, 0.03 * sin(t * 4), 0))
    b.ellipsoid((0.0, 0.5, 0.25), (0.22, 0.1, 0.16), (230, 140, 150), seg=10, rings=4)      # takma diş
    for i in range(6):
        b.box((-0.13 + i * 0.052, 0.53, 0.38), (0.04, 0.06, 0.02), (250, 248, 240))
    return b.model(size=0.5, turntable=True)


def baby():
    b = Builder()
    b.ring((0, 1.1, 0.0), 0.18, 0.035, (120, 190, 240), axis="z", seg=14)          # emzik halkası
    b.ellipsoid((0, 0.88, 0.0), (0.3, 0.16, 0.05), (250, 200, 220), seg=12, rings=4)
    b.ellipsoid((0, 0.88, 0.1), (0.07, 0.07, 0.12), (250, 220, 160), seg=8, rings=5)
    b.part((0.6, 0.6, 0), lambda t, r: (0, 0, 0.4 * sin(t * 6)))                     # çıngırak
    b.tube((0.6, 0.0, 0), (0.6, 0.55, 0), 0.04, 0.04, (250, 220, 120), seg=6)
    b.sphere((0.6, 0.72, 0), 0.2, (240, 120, 160), 10, 6,)
    for k in range(5):
        a = 2 * pi * k / 5
        b.sphere((0.6 + sin(a) * 0.2, 0.72 + cos(a) * 0.2, 0.1), 0.045, (120, 220, 255), 5, 3)
    b.use(b.parts[0])
    b.sphere((-0.55, 0.25, 0.0), 0.25, (255, 255, 255), 10, 6)                         # bebek bezi topu
    b.ellipsoid((-0.55, 0.32, 0.2), (0.15, 0.05, 0.05), (130, 200, 250), seg=6, rings=3)
    return b.model(size=0.42, turntable=True, float_h=0.1, bob=0.08)


def sleepy():
    b = Builder()
    b.ellipsoid((0, 0.25, 0), (0.6, 0.18, 0.42), (230, 230, 245), seg=12, rings=6)    # yastık
    for s in (-1, 1):
        for k in (-1, 1):
            b.cone((s * 0.52, 0.25, k * 0.35), (s * 0.68, 0.25, k * 0.48), 0.06, (230, 230, 245), seg=4)
    b.part((0, 0.45, 0), lambda t, r: (0, 0, 0.08 * sin(t * 1.1)))
    b.ellipsoid((0, 0.47, 0), (0.28, 0.08, 0.28), (90, 110, 200), seg=10, rings=3)    # gece şapkası
    b.chain([(0, 0.5, 0), (0.1, 0.85, -0.05), (0.35, 1.0, -0.05), (0.5, 0.85, 0.0)], [0.26, 0.15, 0.08, 0.04], (90, 110, 200), seg=8)
    b.sphere((0.52, 0.8, 0.0), 0.08, (250, 250, 255), 7, 4)
    for k in range(3):                                        # Z Z Z (yükselen kabarcıklar)
        def rise(t, r, k=k):
            q = (t * 0.4 + k / 3) % 1.0
            return (0, 0, 0, 0.2 * q, q * 0.8, 0)
        b.part((0, 1.0, 0), rise)
        b.sphere((-0.3, 1.0, 0.1), 0.05 + 0.02 * k, (170, 200, 255), 6, 4, EMIT)
    return b.model(size=0.4, turntable=True, float_h=0.1, bob=0.05)


def crowded_dungeon():
    from .model3d import build
    b = Builder()
    b.merge(build("Bodrum Faresi"), (-0.75, 0, 0.1), 0.55, spin=0.3)
    b.merge(build("Huysuz Tavuk"), (0.75, 0, 0.0), 0.5, spin=-0.3)
    b.merge(build("Hırçın Mantar"), (0.0, 0, -0.5), 0.6)
    b.merge(build("Kör Yarasa Sürüsü"), (0.0, 0.3, 0.0), 0.5)
    return b.model(size=0.5)


RECIPES = {
    # ırklar
    "Elf": elf,
    "Cüce": dwarf,
    "Ork": orc_hero,
    "Goblin": goblin_hero,
    # sınıflar
    "Barbar": barbarian,
    "Sihirbaz": wizard,
    "Rahip": priest,
    "Ozan": bard,
    # lanetler
    "Kara Kedi": black_cat,
    "Kurbağa Öpücüğü": frog,
    "Şapka Uçtu": flying_hat,
    "Zırh Paslandı": rusty_armor,
    "Ayakkabı Kurdu": boot_worm,
    "Eşya Hırsızı Cin": genie,
    "Kimlik Bunalımı": masks,
    "Ayna Laneti": mirror,
    "Talihsizlik": storm_cloud,
    "Cebi Delik": leaky_purse,
    # canavar güçlendiriciler / zayıflatıcılar
    "Kudurmuş": rage_skull,
    "Dev Boyutlu": growth_potion,
    "Zırhlı": armored,
    "Yaşlı ve Yorgun": old_and_tired,
    "Bebek": baby,
    "Uykulu": sleepy,
    # ek canavar
    "Kalabalık Zindan": crowded_dungeon,
}
