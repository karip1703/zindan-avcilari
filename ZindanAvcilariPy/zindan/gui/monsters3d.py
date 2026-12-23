"""Özel yetenekli ve yüksek seviyeli canavarların 3B modelleri (kurucu ve şekiller model3d.py'de)."""

from .model3d import EMIT, Builder, _arm_anim, _axe, _staff, cos, dragon, humanoid, pi, sin


def hungry_chest():
    b = Builder()
    wood, dark, gold = (134, 84, 44), (92, 56, 30), (226, 180, 70)
    b.box((0, 0.36, 0), (1.1, 0.6, 0.7), wood)
    for x in (-0.45, 0, 0.45):
        b.box((x, 0.36, 0), (0.09, 0.63, 0.74), gold)
    b.box((0, 0.67, 0), (0.98, 0.03, 0.58), (70, 14, 22))
    for s in (-1, 1):
        for z in (-0.22, 0.24):
            b.box((s * 0.42, 0.04, z), (0.18, 0.1, 0.2), dark)
    for i in range(7):
        x = -0.45 + i * 0.15
        b.cone((x, 0.64, 0.32), (x, 0.83, 0.35), 0.06, (250, 244, 226), seg=4)
    # dışarı sarkan dil
    b.part((0, 0.68, 0.1), lambda t, r: (0.06 * sin(t * 3), 0.12 * sin(t * 2), 0))
    b.chain([(0.05, 0.7, 0.0), (0.08, 0.74, 0.38), (0.12, 0.5, 0.56), (0.15, 0.22, 0.6)], [0.13, 0.12, 0.1, 0.05], (214, 60, 90), seg=7)
    # kapak (açılıp kapanır)
    b.part((0, 0.68, -0.34), lambda t, r: (-0.12 * abs(sin(t * 2.2)) - 0.5 * r, 0, 0))
    b.box((0, 1.02, -0.2), (1.1, 0.12, 0.66), wood, rot=(-0.75, 0, 0))
    b.box((0, 1.12, -0.25), (0.8, 0.12, 0.5), dark, rot=(-0.75, 0, 0))
    for x in (-0.45, 0.45):
        b.box((x, 1.05, -0.2), (0.09, 0.17, 0.68), gold, rot=(-0.75, 0, 0))
    for i in range(7):
        x = -0.45 + i * 0.15
        b.cone((x, 1.2, 0.03), (x, 1.02, 0.12), 0.06, (250, 244, 226), seg=4)
    b.eyes(1.36, 0.02, 0.22, 0.085, (255, 210, 50))
    return b.model(size=0.42)


def flame_imp():
    b = Builder()
    skin, dark, fire = (206, 58, 30), (120, 26, 20), (255, 170, 40)
    H = humanoid(b, skin, skin, dark, dark, h=0.72, bulk=0.85, head_r=0.27, eye=(255, 240, 90), eye_r=0.05,
                 head_shape=(1.1, 0.95, 1.0))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.chain([(s * hr * 0.6, hy + hr * 0.6, 0), (s * hr * 1.0, hy + hr * 1.2, 0), (s * hr * 0.8, hy + hr * 1.8, 0.05)],
                [0.07, 0.05, 0.01], (50, 26, 24), seg=5)
        b.cone((s * hr * 0.95, hy, 0), (s * hr * 1.9, hy + hr * 0.35, -0.1), 0.07, skin, seg=4)
    b.box((0, hy - hr * 0.45, hr * 0.85), (0.24, 0.05, 0.03), fire, flags=EMIT)
    for x, h in ((-0.1, 0.28), (0.02, 0.42), (0.12, 0.25)):
        b.cone((x, hy + hr * 0.7, 0), (x * 1.3, hy + hr * 0.7 + h, -0.04), 0.09, fire, seg=5, flags=EMIT)
    b.glow((0, hy + hr * 1.3, 0.05), (0, 0, 1), fire, 0.5)
    for s in (-1, 1):
        b.part((s * 0.12, 1.05, -0.15), (lambda s: lambda t, r: (0, s * 0.3 * sin(t * 9), s * (0.15 + 0.4 * r)))(s))
        b.poly([(s * 0.12, 1.05, -0.17), (s * 0.6, 1.5, -0.3), (s * 0.95, 1.2, -0.35), (s * 0.7, 1.0, -0.3), (s * 0.5, 0.72, -0.25)], dark)
    b.part((0, 0.65, -0.15), lambda t, r: (0, 0.4 * sin(t * 2.5), 0))
    b.chain([(0, 0.65, -0.15), (0.2, 0.4, -0.45), (0.5, 0.5, -0.55), (0.65, 0.75, -0.5)], [0.06, 0.05, 0.035, 0.02], skin, seg=5)
    b.cone((0.65, 0.72, -0.5), (0.7, 0.98, -0.5), 0.09, fire, seg=4, flags=EMIT)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.sphere((hx, hy2 + 0.02, hz + 0.16), 0.13, fire, 8, 5, EMIT)
    b.glow((hx, hy2 + 0.02, hz + 0.3), (0, 0, 1), fire, 0.45)
    return b.model(size=0.46)


def frost_wolf():
    b = Builder()
    fur, light, ice = (142, 172, 200), (222, 236, 246), (150, 230, 255)
    b.ellipsoid((0, 0.85, -0.3), (0.3, 0.3, 0.62), fur, seg=10, rings=6)
    b.ellipsoid((0, 0.95, 0.15), (0.37, 0.4, 0.38), light, seg=10, rings=6)
    for s in (-1, 1):
        for z in (0.25, -0.72):
            b.tube((s * 0.2, 0.75, z), (s * 0.23, 0.38, z - 0.06), 0.13, 0.08, fur, seg=6)
            b.tube((s * 0.23, 0.38, z - 0.06), (s * 0.23, 0.06, z + 0.03), 0.075, 0.055, fur, seg=6)
            b.ellipsoid((s * 0.23, 0.05, z + 0.09), (0.09, 0.06, 0.14), light, seg=6, rings=3)
    for x, y, z, h in ((0, 1.25, 0.1, 0.42), (-0.16, 1.2, -0.05, 0.32), (0.16, 1.2, -0.05, 0.32), (0, 1.1, -0.3, 0.34), (0, 1.05, -0.6, 0.26)):
        b.cone((x, y - 0.05, z), (x * 1.6, y + h, z - 0.15), 0.08, ice, seg=5, flags=EMIT)
    b.part((0, 0.95, -0.85), lambda t, r: (0.1 * sin(t * 2), 0.35 * sin(t * 2.2), 0))
    b.chain([(0, 0.95, -0.85), (0.1, 1.05, -1.2), (0.25, 1.35, -1.4)], [0.1, 0.17, 0.03], light, seg=7)
    b.part((0, 1.15, 0.35), lambda t, r: (-0.4 * r + 0.06 * sin(t * 1.4), 0.22 * sin(t * 0.8), 0))
    b.ellipsoid((0, 1.32, 0.5), (0.25, 0.23, 0.26), fur, seg=10, rings=6)
    b.tube((0, 1.27, 0.65), (0, 1.22, 0.98), 0.15, 0.08, light, seg=7)
    b.sphere((0, 1.27, 0.99), 0.05, (24, 26, 34), 6, 4)
    for s in (-1, 1):
        b.cone((s * 0.16, 1.47, 0.42), (s * 0.24, 1.82, 0.36), 0.1, fur, seg=4)
        b.cone((s * 0.06, 1.17, 0.92), (s * 0.06, 1.02, 0.94), 0.025, (250, 250, 250), seg=4)
        b.cone((s * 0.22, 1.25, 0.45), (s * 0.42, 1.1, 0.35), 0.11, light, seg=4)
    b.eyes(1.4, 0.7, 0.11, 0.038, ice)
    return b.model(size=0.5)


def grave_keeper():
    b = Builder()
    skin, coat = (158, 166, 150), (46, 44, 54)
    H = humanoid(b, skin, coat, coat, (20, 18, 20), h=1.05, robe=coat, eye=(130, 255, 190), head_shape=(0.88, 1.2, 0.95))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.tube((0, hy + hr * 0.6, 0), (0, hy + hr * 0.7, 0), hr * 1.8, hr * 1.8, (26, 24, 30), seg=12)
    b.tube((0, hy + hr * 0.7, 0), (0.03, hy + hr * 1.7, -0.02), hr * 0.95, hr * 0.8, (26, 24, 30), seg=10)
    b.box((0, hy - hr * 0.5, hr * 0.82), (0.13, 0.03, 0.03), (50, 24, 24))
    for i in range(5):
        b.cone((-0.12 + i * 0.06, hy - hr * 0.8, 0.12), (-0.1 + i * 0.05, hy - hr * 2.0, 0.17), 0.045, (190, 192, 186), seg=4)
    # kürek
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.tube((hx, hy2 - 0.75, hz), (hx, hy2 + 0.75, hz + 0.04), 0.035, 0.035, (110, 78, 46), seg=5)
    b.box((hx, hy2 + 0.98, hz + 0.05), (0.32, 0.46, 0.05), (150, 156, 164))
    b.cone((hx, hy2 + 1.18, hz + 0.05), (hx, hy2 + 1.38, hz + 0.05), 0.16, (150, 156, 164), seg=4)
    # fener
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.box((hx, hy2 - 0.14, hz + 0.1), (0.2, 0.04, 0.2), (40, 40, 46))
    b.sphere((hx, hy2 - 0.29, hz + 0.1), 0.1, (140, 255, 170), 8, 5, EMIT)
    b.box((hx, hy2 - 0.42, hz + 0.1), (0.2, 0.04, 0.2), (40, 40, 46))
    b.glow((hx, hy2 - 0.29, hz + 0.22), (0, 0, 1), (120, 255, 160), 0.55)
    # yanında mezar taşı
    b.use(H["body"])
    b.box((-0.85, 0.32, -0.2), (0.5, 0.64, 0.14), (112, 116, 120), rot=(0, 0, 0.09))
    b.tube((-0.88, 0.64, -0.27), (-0.88, 0.64, -0.13), 0.25, 0.25, (112, 116, 120), seg=12)
    b.box((-0.86, 0.5, -0.11), (0.06, 0.3, 0.03), (66, 70, 74))
    b.box((-0.86, 0.56, -0.11), (0.22, 0.06, 0.03), (66, 70, 74))
    return b.model(size=0.62)


def mirror_demon():
    b = Builder()
    glass, frame, glow = (176, 206, 228), (150, 116, 190), (225, 160, 255)
    H = humanoid(b, glass, glass, (120, 150, 186), (76, 60, 110), h=1.05, bulk=1.15, eye=(255, 70, 200), eye_r=0.045,
                 head_shape=(0.9, 1.1, 0.95), sleeves=(140, 170, 204), hands=(76, 60, 110))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.chain([(s * hr * 0.6, hy + hr * 0.6, 0), (s * hr * 1.6, hy + hr * 0.95, -0.05), (s * hr * 1.7, hy + hr * 2.0, 0)],
                [0.08, 0.06, 0.01], frame, seg=5)
    b.use(H["body"])
    # göğsündeki ayna
    b.ellipsoid((0, 1.35, 0.24), (0.27, 0.36, 0.05), frame, seg=14, rings=5)
    b.ellipsoid((0, 1.35, 0.28), (0.2, 0.28, 0.04), (236, 246, 255), seg=14, rings=5, flags=EMIT)
    b.glow((0, 1.35, 0.34), (0, 0, 1), glow, 0.45)
    # etrafında dönen ayna kırıkları
    for i in range(7):
        a = 2 * pi * i / 7
        b.part((0, 0, 0), (lambda a: lambda t, r: (0, t * 0.7, 0, 0, 0.09 * sin(t * 1.8 + a), 0))(a))
        x, z, y = cos(a) * 0.95, sin(a) * 0.95, 0.7 + 0.42 * (i % 4)
        b.poly([(x - 0.09, y - 0.1, z), (x + 0.08, y - 0.03, z + 0.03), (x + 0.02, y + 0.22, z)], (206, 230, 250))
    b.use(b.parts[0])
    return b.model(size=0.62)


def swamp_hydra():
    b = Builder()
    skin, belly, spike = (72, 124, 72), (176, 186, 110), (218, 206, 150)
    b.ellipsoid((0, 0.55, -0.3), (0.7, 0.52, 0.8), skin, seg=12, rings=7)
    b.ellipsoid((0, 0.45, 0.05), (0.52, 0.4, 0.55), belly, seg=10, rings=6)
    for s in (-1, 1):
        for z in (0.25, -0.75):
            b.tube((s * 0.5, 0.5, z), (s * 0.68, 0.06, z + 0.15), 0.18, 0.13, skin, seg=7)
            for c in (-1, 0, 1):
                b.cone((s * 0.68 + c * 0.07, 0.06, z + 0.24), (s * 0.68 + c * 0.09, 0.0, z + 0.4), 0.035, spike, seg=4)
    for i in range(4):
        b.cone((0, 0.98 - i * 0.04, -0.3 - i * 0.2), (0, 1.22 - i * 0.05, -0.4 - i * 0.2), 0.08, spike, seg=4)
    b.part((0, 0.5, -1.0), lambda t, r: (0, 0.3 * sin(t * 1.3), 0))
    b.chain([(0, 0.5, -1.0), (0.3, 0.3, -1.4), (0.8, 0.2, -1.5), (1.2, 0.3, -1.3)], [0.28, 0.2, 0.12, 0.03], skin, seg=7)
    necks = ((0.0, 2.15, 0.65, 0.0), (-0.55, 1.75, 0.75, 1.3), (0.55, 1.75, 0.75, 2.6), (-1.05, 1.3, 0.6, 3.9), (1.05, 1.3, 0.6, 5.2))
    for x, y, z, ph in necks:
        base = (x * 0.35, 0.85, 0.2)
        b.part(base, (lambda ph: lambda t, r: (0.07 * sin(t * 1.7 + ph) - 0.12 * r, 0.12 * sin(t * 1.1 + ph), 0.07 * sin(t * 1.4 + ph)))(ph))
        b.chain([base, (x * 0.85, 0.85 + (y - 0.85) * 0.5, z * 0.35), (x, y, z * 0.75)], [0.19, 0.14, 0.12], skin, seg=7)
        b.ellipsoid((x, y + 0.05, z * 0.75 + 0.1), (0.17, 0.15, 0.2), skin, seg=9, rings=5)
        b.ellipsoid((x, y + 0.04, z * 0.75 + 0.32), (0.12, 0.07, 0.18), skin, seg=8, rings=4)
        b.ellipsoid((x, y - 0.09, z * 0.75 + 0.27), (0.1, 0.04, 0.17), (150, 40, 50), seg=7, rings=3)
        for s in (-1, 1):
            b.cone((x + s * 0.07, y, z * 0.75 + 0.42), (x + s * 0.07, y - 0.12, z * 0.75 + 0.43), 0.022, (250, 246, 230), seg=3)
            b.cone((x + s * 0.1, y + 0.13, z * 0.75), (x + s * 0.18, y + 0.36, z * 0.75 - 0.16), 0.045, spike, seg=4)
        b.eyes(y + 0.12, z * 0.75 + 0.24, 0.09, 0.034, (255, 220, 50), x0=x)
    b.use(b.parts[0])
    return b.model(size=0.62)


def cyclops():
    b = Builder()
    skin, hide = (206, 156, 116), (110, 76, 46)
    H = humanoid(b, skin, skin, hide, (70, 50, 36), h=1.15, bulk=1.75, head_r=0.31, arm_r=0.12, leg_r=0.15,
                 head_shape=(1.0, 1.05, 1.0), torso_shape=(1.05, 1.15))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.sphere((0, hy + hr * 0.18, hr * 0.78), 0.14, (250, 246, 232), 12, 8, EMIT)
    b.sphere((0, hy + hr * 0.18, hr * 0.78 + 0.1), 0.07, (210, 110, 20), 9, 6, EMIT)
    b.sphere((0, hy + hr * 0.18, hr * 0.78 + 0.15), 0.035, (16, 10, 8), 7, 4)
    b.box((0, hy + hr * 0.72, hr * 0.82), (0.38, 0.07, 0.09), (70, 42, 26))
    b.cone((0, hy + hr * 0.85, 0.05), (0, hy + hr * 1.75, 0.14), 0.1, (232, 220, 190), seg=6)
    b.box((0, hy - hr * 0.55, hr * 0.82), (0.24, 0.06, 0.05), (90, 30, 26))
    for s in (-1, 1):
        b.cone((s * 0.08, hy - hr * 0.62, hr * 0.86), (s * 0.09, hy - hr * 0.3, hr * 0.96), 0.03, (250, 244, 224), seg=4)
        b.sphere((s * hr * 1.0, hy, 0), 0.08, skin, 6, 4)
    b.use(H["body"])
    b.ellipsoid((0, 1.06, 0.02), (0.6, 0.2, 0.42), hide, seg=11, rings=4)
    b.tube((-0.55, 1.85, 0.1), (0.4, 1.12, 0.42), 0.08, 0.08, hide, seg=5)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.tube((hx, hy2 - 0.15, hz - 0.1), (hx, hy2 + 0.75, hz + 0.75), 0.07, 0.21, (112, 78, 48), seg=8)
    for dx, dy, dz in ((0.17, 0.5, 0.6), (-0.17, 0.6, 0.6), (0, 0.72, 0.42), (0.13, 0.7, 0.75)):
        b.cone((hx + dx * 0.8, hy2 + dy, hz + dz), (hx + dx * 2.1, hy2 + dy + 0.12, hz + dz), 0.05, (196, 200, 206), seg=4)
    return b.model(size=0.66)


def kraken():
    b = Builder()
    skin, light = (126, 62, 130), (226, 160, 200)
    b.ellipsoid((0, 1.25, -0.1), (0.55, 0.75, 0.52), skin, seg=13, rings=8,
                color_fn=lambda i, j: skin if (i * 3 + j) % 5 else (152, 84, 156))
    b.ellipsoid((0, 0.62, 0), (0.5, 0.35, 0.48), skin, seg=12, rings=5)
    for s in (-1, 1):
        b.poly([(s * 0.35, 1.7, -0.1), (s * 0.85, 1.75, -0.2), (s * 0.5, 1.2, -0.1)], light)
        b.sphere((s * 0.26, 0.95, 0.38), 0.16, (250, 226, 90), 10, 6, EMIT)
        b.box((s * 0.26, 0.95, 0.53), (0.05, 0.22, 0.04), (16, 10, 16))
        b.glow((s * 0.26, 0.95, 0.56), (0, 0, 1), (255, 220, 80), 0.35)
        b.box((s * 0.26, 1.15, 0.42), (0.34, 0.06, 0.08), (84, 38, 90), rot=(0, 0, s * 0.4))
    b.cone((0, 0.62, 0.42), (0, 0.42, 0.68), 0.11, (44, 34, 30), seg=5)
    for i in range(8):
        a = 2 * pi * (i + 0.5) / 8
        ca, sa = cos(a), sin(a)
        up = 1.15 if i in (0, 3) else 0.18 + 0.12 * (i % 2)
        b.part((ca * 0.35, 0.45, sa * 0.35), (lambda a: lambda t, r: (0.1 * sin(t * 1.9 + a * 2), 0.16 * sin(t * 1.5 + a), 0.1 * sin(t * 1.7 + a) + 0.2 * r * cos(a)))(a))
        pts = [(ca * 0.35, 0.45, sa * 0.35), (ca * 0.8, 0.16, sa * 0.75), (ca * 1.2, 0.2 + up * 0.35, sa * 1.05), (ca * 1.3, 0.2 + up, sa * 1.1)]
        b.chain(pts, [0.17, 0.13, 0.08, 0.02], skin, seg=7)
        for q, r in ((pts[1], 0.05), (pts[2], 0.035)):
            b.sphere((q[0], q[1] + 0.08, q[2] + 0.07), r, light, 6, 4)
    b.use(b.parts[0])
    return b.model(size=0.6)


def serpent_queen():
    b = Builder()
    skin, scale, gold = (206, 178, 130), (36, 134, 104), (240, 196, 72)
    # kıvrılmış yılan gövde
    n = 15
    pts, radii = [], []
    for i in range(n):
        a = i * 0.72
        rad = 0.78 - i * 0.046
        pts.append((cos(a) * rad, 0.15 + max(0, i - 6) * 0.095, sin(a) * rad))
        radii.append(min(0.05 + i * 0.03, 0.22))
    pts.append((0, 1.15, 0))
    radii.append(0.22)
    b.chain(pts, radii, scale, seg=8)
    b.ellipsoid((0, 1.45, 0), (0.29, 0.42, 0.2), scale, seg=11, rings=7, color_fn=lambda i, j: scale if (i + j) % 2 else (54, 164, 124))
    b.ellipsoid((0, 1.62, 0.12), (0.24, 0.13, 0.12), gold, seg=10, rings=4)
    b.ellipsoid((0, 1.2, 0), (0.25, 0.06, 0.2), gold, seg=10, rings=3)
    b.tube((0, 1.75, 0), (0, 1.96, 0), 0.075, 0.07, skin, seg=7)
    b.part((0, 1.9, 0), lambda t, r: (-0.3 * r + 0.04 * sin(t * 1.3), 0.2 * sin(t * 0.7), 0.05 * sin(t)))
    b.poly([(0, 1.82, -0.1), (0.45, 2.05, -0.14), (0.42, 2.42, -0.16), (0, 2.6, -0.16), (-0.42, 2.42, -0.16), (-0.45, 2.05, -0.14)], (28, 104, 82))
    b.ellipsoid((0, 2.12, 0.02), (0.185, 0.22, 0.19), skin, seg=10, rings=7)
    b.eyes(2.14, 0.185, 0.075, 0.032, (120, 255, 90))
    b.box((0, 2.0, 0.19), (0.09, 0.025, 0.03), (150, 24, 44))
    b.tube((0, 2.24, 0), (0, 2.31, 0), 0.19, 0.19, gold, seg=10, caps=False)
    for i in range(5):
        a = -0.9 + i * 0.45
        b.cone((sin(a) * 0.18, 2.29, cos(a) * 0.16), (sin(a) * 0.23, 2.55 - 0.06 * abs(i - 2), cos(a) * 0.18), 0.045, gold, seg=4)
    b.sphere((0, 2.31, 0.19), 0.04, (255, 60, 90), 6, 4, EMIT)
    for s in (-1, 1):
        sx = s * 0.33
        b.part((sx, 1.72, 0), _arm_anim(s, 1.8, 0.2, 0.25))
        b.sphere((sx, 1.72, 0), 0.09, gold, 7, 4)
        b.tube((sx, 1.72, 0), (sx + s * 0.14, 1.16, 0.12), 0.07, 0.055, skin, seg=6)
        b.sphere((sx + s * 0.15, 1.12, 0.13), 0.065, skin, 6, 4)
        if s > 0:
            _staff(b, (sx + 0.15, 1.12, 0.13), orb=(120, 255, 140), wood=gold, length=1.75)
    b.use(b.parts[0])
    return b.model(size=0.64)


def lava_colossus():
    b = Builder()
    rock, dark, lava = (74, 60, 60), (48, 38, 40), (255, 112, 24)
    H = humanoid(b, rock, rock, dark, dark, h=1.15, bulk=1.85, head_r=0.25, arm_r=0.13, leg_r=0.16,
                 eye=(255, 210, 70), eye_r=0.05, head_shape=(1.15, 0.9, 1.0), torso_shape=(1.05, 1.15), hands=lava)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.box((0, hy - hr * 0.42, hr * 0.85), (0.28, 0.07, 0.05), lava, flags=EMIT)
    for x, h in ((-0.16, 0.24), (0, 0.38), (0.15, 0.28)):
        b.cone((x, hy + hr * 0.6, 0), (x * 1.4, hy + hr * 0.6 + h, -0.05), 0.1, lava, seg=5, flags=EMIT)
    b.use(H["body"])
    for x, y, w, h, a in ((-0.25, 1.55, 0.05, 0.42, 0.5), (0.22, 1.6, 0.05, 0.4, -0.6), (0, 1.3, 0.06, 0.4, 0.15),
                          (0.3, 1.2, 0.04, 0.28, 0.7), (-0.3, 1.18, 0.04, 0.26, -0.5)):
        b.box((x, y, 0.42 - abs(x) * 0.25), (w, h, 0.05), lava, rot=(0, 0, a), flags=EMIT)
    b.glow((0, 1.45, 0.52), (0, 0, 1), lava, 0.85)
    for s in (-1, 1):
        b.box((s * 0.72, H["sh_y"] + 0.08, 0), (0.48, 0.36, 0.46), dark, rot=(0.2, 0.3, s * 0.35))
        b.cone((s * 0.72, H["sh_y"] + 0.2, -0.05), (s * 0.85, H["sh_y"] + 0.58, -0.1), 0.13, rock, seg=5)
    for arm, (hx, hy2, hz) in zip(H["arms"], H["hands"]):
        b.use(arm)
        b.box((hx, hy2, hz + 0.02), (0.36, 0.38, 0.38), dark, rot=(0.3, 0.4, 0.1))
        b.box((hx, hy2, hz + 0.22), (0.05, 0.28, 0.04), lava, rot=(0, 0, 0.5), flags=EMIT)
        b.glow((hx, hy2, hz + 0.26), (0, 0, 1), lava, 0.35)
    return b.model(size=0.68)


def soul_reaper():
    b = Builder()
    robe, bone, soul = (34, 34, 46), (226, 222, 206), (90, 220, 255)
    b.tube((0, 1.7, 0), (0, 0.2, 0), 0.3, 0.58, robe, seg=12)
    for k in range(10):
        a = 2 * pi * k / 10
        b.cone((cos(a) * 0.48, 0.28, sin(a) * 0.48), (cos(a) * 0.58, -0.2 - 0.12 * (k % 2), sin(a) * 0.58), 0.14, robe, seg=3)
    b.ellipsoid((0, 1.68, 0), (0.44, 0.2, 0.28), robe, seg=10, rings=4)
    for i, y in enumerate((1.5, 1.38, 1.26)):
        b.tube((-0.17, y, 0.27 + i * 0.02), (0.17, y, 0.27 + i * 0.02), 0.022, 0.022, bone, seg=4)
    b.sphere((0, 1.12, 0.33), 0.08, soul, 8, 5, EMIT)
    b.glow((0, 1.12, 0.42), (0, 0, 1), soul, 0.5)
    b.part((0, 1.8, 0), lambda t, r: (-0.3 * r + 0.05 * sin(t * 1.1), 0.18 * sin(t * 0.6), 0))
    b.ellipsoid((0, 2.06, -0.08), (0.29, 0.34, 0.27), robe, seg=11, rings=7)
    b.cone((0, 2.25, -0.18), (0, 2.6, -0.42), 0.2, robe, seg=7)
    b.ellipsoid((0, 2.03, 0.09), (0.19, 0.22, 0.17), bone, seg=10, rings=6)
    b.box((0, 1.85, 0.17), (0.15, 0.08, 0.1), bone)
    for s in (-1, 1):
        b.sphere((s * 0.075, 2.05, 0.23), 0.052, (12, 12, 20), 6, 4)
    b.eyes(2.05, 0.27, 0.075, 0.026, soul)
    for s in (-1, 1):
        sx = s * 0.42
        b.part((sx, 1.68, 0), _arm_anim(s, 1.7, 0.16))
        b.tube((sx, 1.68, 0), (sx + s * 0.1, 1.15, 0.12), 0.1, 0.15, robe, seg=7)
        b.tube((sx + s * 0.1, 1.17, 0.12), (sx + s * 0.11, 1.0, 0.16), 0.03, 0.03, bone, seg=5)
        b.sphere((sx + s * 0.11, 0.97, 0.17), 0.055, bone, 6, 4)
        if s > 0:                                # tırpan
            x = sx + 0.12
            b.tube((x, 0.15, 0.17), (x + 0.05, 2.5, 0.2), 0.035, 0.03, (84, 60, 44), seg=5)
            blade = [(x + 0.05, 2.5, 0.2), (x - 0.35, 2.66, 0.24), (x - 0.75, 2.56, 0.28), (x - 1.05, 2.25, 0.32), (x - 0.7, 2.42, 0.28), (x - 0.3, 2.42, 0.24)]
            b.poly(blade[:3] + blade[4:], (190, 204, 220))
            b.poly([blade[2], blade[3], blade[4]], (190, 204, 220))
    b.use(b.parts[0])
    return b.model(size=0.66, float_h=0.2, bob=0.08)


def void_eye():
    b = Builder()
    skin, iris, dark = (84, 48, 116), (190, 80, 255), (44, 24, 64)
    b.sphere((0, 1.2, 0), 0.72, skin, 16, 10)
    b.ellipsoid((0, 1.25, 0.42), (0.47, 0.45, 0.36), (240, 232, 246), seg=16, rings=9)
    b.ellipsoid((0, 1.25, 0.66), (0.25, 0.26, 0.16), iris, seg=14, rings=7, flags=EMIT)
    b.ellipsoid((0, 1.25, 0.78), (0.07, 0.2, 0.07), (10, 6, 16), seg=10, rings=6)
    b.glow((0, 1.25, 0.88), (0, 0, 1), iris, 0.9)
    b.box((0, 1.72, 0.42), (0.85, 0.12, 0.3), dark, rot=(0.5, 0, 0))
    b.box((0, 0.72, 0.5), (0.62, 0.07, 0.12), (24, 8, 26))
    for i in range(7):
        x = -0.27 + i * 0.09
        b.cone((x, 0.76, 0.54), (x, 0.62, 0.6), 0.04, (246, 238, 220), seg=4)
    for i in range(7):                       # göz sapları
        a = -1.35 + i * 0.45
        x, y = sin(a), cos(a)
        base = (x * 0.55, 1.2 + y * 0.55, -0.05)
        b.part(base, (lambda i: lambda t, r: (0.12 * sin(t * 1.8 + i), 0, 0.14 * sin(t * 1.5 + i * 1.7)))(i))
        tip = (x * 1.12, 1.2 + y * 1.08, 0.16)
        b.chain([base, (x * 0.88, 1.2 + y * 0.92, -0.1), tip], [0.09, 0.06, 0.05], skin, seg=6)
        b.sphere(tip, 0.12, (240, 232, 246), 8, 5)
        b.sphere((tip[0], tip[1], tip[2] + 0.085), 0.055, iris, 7, 4, EMIT)
        b.glow((tip[0], tip[1], tip[2] + 0.14), (0, 0, 1), iris, 0.18)
    for i in range(6):                       # alttaki dokunaçlar
        a = 2 * pi * i / 6
        base = (cos(a) * 0.35, 0.65, sin(a) * 0.35)
        b.part(base, (lambda a: lambda t, r: (0.2 * sin(t * 1.6 + a), 0, 0.2 * sin(t * 1.3 + a)))(a))
        b.chain([base, (cos(a) * 0.45, 0.35, sin(a) * 0.45), (cos(a) * 0.36, 0.02, sin(a) * 0.36)], [0.09, 0.06, 0.015], dark, seg=5)
    b.use(b.parts[0])
    return b.model(size=0.6, float_h=0.25, bob=0.1)


def titan():
    b = Builder()
    stone, gold, rune = (168, 160, 140), (222, 178, 76), (90, 220, 255)
    H = humanoid(b, stone, stone, (130, 124, 110), (110, 104, 92), h=1.2, bulk=1.7, head_r=0.25, arm_r=0.125, leg_r=0.155,
                 eye=rune, eye_r=0.045, head_shape=(0.95, 1.1, 1.0), sleeves=(148, 142, 124))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.25, -0.02), (hr * 1.12, hr * 1.0, hr * 1.12), gold, seg=11, rings=5, half=True)
    b.box((0, hy - hr * 0.1, hr * 1.02), (0.05, hr * 1.0, 0.05), gold)
    for i in range(6):
        z = 0.16 - i * 0.075
        b.cone((0, hy + hr * 1.1 - abs(i - 2) * 0.025, z), (0, hy + hr * 2.1 - abs(i - 2) * 0.05, z - 0.06), 0.06, (180, 50, 44), seg=4)
    b.use(H["body"])
    b.ellipsoid((0, 1.55, 0.1), (0.56, 0.4, 0.36), gold, seg=12, rings=6)
    b.ring((0, 1.55, 0.47), 0.16, 0.03, rune, "z", 14, EMIT)
    b.box((0, 1.55, 0.47), (0.04, 0.3, 0.03), rune, flags=EMIT)
    b.glow((0, 1.55, 0.52), (0, 0, 1), rune, 0.6)
    for k in range(5):
        b.box((-0.36 + k * 0.18, 0.88, 0.24 - abs(k - 2) * 0.05), (0.15, 0.36, 0.05), gold if k % 2 else (150, 60, 44))
    for s in (-1, 1):
        b.ellipsoid((s * 0.72, H["sh_y"] + 0.02, 0), (0.3, 0.26, 0.3), gold, seg=9, rings=4, half=True)
    b.use(H["arms"][0])                      # kalkan
    hx, hy2, hz = H["hands"][0]
    b.tube((hx - 0.05, hy2 + 0.15, hz + 0.16), (hx - 0.07, hy2 + 0.15, hz + 0.24), 0.46, 0.42, gold, seg=14)
    b.tube((hx - 0.07, hy2 + 0.15, hz + 0.24), (hx - 0.07, hy2 + 0.15, hz + 0.27), 0.3, 0.27, (150, 60, 44), seg=14)
    b.sphere((hx - 0.07, hy2 + 0.15, hz + 0.29), 0.1, rune, 8, 5, EMIT)
    b.glow((hx - 0.07, hy2 + 0.15, hz + 0.4), (0, 0, 1), rune, 0.35)
    b.use(H["arms"][1])
    _axe(b, H["hands"][1], big=1.7, head=(206, 200, 180), handle=gold)
    return b.model(size=0.7)


def dungeon_heart():
    b = Builder()
    flesh, dark, glow, stone = (176, 26, 44), (112, 14, 34), (255, 90, 60), (86, 80, 88)

    def beat(t, r):
        k = max(0.0, sin(t * 4.2)) ** 4
        return (0.05 * k, 0.08 * sin(t * 0.8), 0.03 * sin(t * 4.2), 0, 0.05 * k + 0.08 * r, 0.08 * k)
    b.part((0, 1.3, 0), beat)
    for s in (-1, 1):
        b.ellipsoid((s * 0.24, 1.55, 0), (0.42, 0.42, 0.4), flesh, seg=12, rings=8, color_fn=lambda i, j: flesh if (i + j * 2) % 5 else dark)
    b.tube((0, 1.5, 0), (0, 0.72, 0.05), 0.55, 0.06, flesh, seg=12)
    for p0, p1, c in (((-0.12, 1.8, 0), (-0.3, 2.35, -0.05), dark), ((0.12, 1.85, 0), (0.12, 2.45, -0.05), flesh), ((0.38, 1.78, 0), (0.66, 2.2, -0.05), dark)):
        b.tube(p0, p1, 0.13, 0.11, c, seg=8)
        b.ellipsoid(p1, (0.14, 0.05, 0.14), (60, 8, 20), seg=8, rings=3)
    # ortasındaki dev göz ve çatlaklar
    b.ellipsoid((0, 1.42, 0.42), (0.27, 0.2, 0.14), (250, 236, 200), seg=12, rings=6, flags=EMIT)
    b.sphere((0, 1.42, 0.52), 0.1, (230, 60, 20), 9, 6, EMIT)
    b.ellipsoid((0, 1.42, 0.61), (0.03, 0.09, 0.03), (14, 6, 8), seg=6, rings=4)
    b.glow((0, 1.42, 0.66), (0, 0, 1), glow, 1.0)
    for x, y, a in ((-0.4, 1.6, 0.7), (0.42, 1.62, -0.7), (-0.2, 1.08, 0.5), (0.22, 1.1, -0.5), (0.0, 1.78, 0.1)):
        b.box((x, y, 0.36 - abs(x) * 0.15), (0.04, 0.26, 0.05), glow, rot=(0, 0, a), flags=EMIT)
    # kalbi tutan taş pençeler ve kökler
    b.use(b.parts[0])
    b.ellipsoid((0, 0.1, 0), (0.8, 0.14, 0.7), stone, seg=12, rings=4)
    for i in range(6):
        a = 2 * pi * (i + 0.5) / 6
        ca, sa = cos(a), sin(a)
        b.chain([(ca * 0.62, 0.1, sa * 0.55), (ca * 0.95, 0.65, sa * 0.85), (ca * 0.78, 1.1, sa * 0.7)], [0.15, 0.12, 0.05], stone, seg=6)
        b.cone((ca * 0.78, 1.08, sa * 0.7), (ca * 0.58, 1.45, sa * 0.5), 0.07, (210, 200, 180), seg=5)
        b.part((ca * 0.3, 0.9, sa * 0.3), (lambda a: lambda t, r: (0.05 * sin(t * 2 + a), 0.05 * sin(t * 1.7 + a), 0))(a))
        b.chain([(ca * 0.15, 0.95, sa * 0.15), (ca * 0.5, 0.45, sa * 0.45), (ca * 1.15, 0.05, sa)], [0.06, 0.06, 0.02], dark, seg=5)
        b.use(b.parts[0])
    return b.model(size=0.66)


RECIPES = {
    "Aç Sandık": hungry_chest,
    "Alev İblisi": flame_imp,
    "Buz Kurdu": frost_wolf,
    "Mezar Bekçisi": grave_keeper,
    "Ayna Şeytanı": mirror_demon,
    "Bataklık Hidrası": swamp_hydra,
    "Tepegöz": cyclops,
    "Kraken Yavrusu": kraken,
    "Yılan Kraliçe": serpent_queen,
    "Buzul Ejderi": lambda: dragon(1.0, skin=(84, 146, 196), belly=(214, 238, 250), wing=(56, 104, 164), horn=(226, 246, 255), eye=(150, 240, 255)),
    "Lav Devi": lava_colossus,
    "Ruh Biçici": soul_reaper,
    "Kemik Ejderha": lambda: dragon(1.05, skin=(214, 206, 180), belly=(92, 84, 76), wing=(62, 54, 70), horn=(244, 238, 216), eye=(120, 255, 130)),
    "Boşluk Gözü": void_eye,
    "Titan Muhafız": titan,
    "Zindanın Kalbi": dungeon_heart,
}
