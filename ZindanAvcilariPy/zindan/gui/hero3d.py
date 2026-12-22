"""Oyuncunun 3B karakteri: ırkı, sınıfı ve kuşandığı eşyalar modelin üstünde görünür.

hero(ırk_adı, sınıf_adı, eşya_kartları) → model3d.Model. Irk ve sınıf kart adlarıyla verilir
("Elf", "Sihirbaz"...; kart yoksa None → insan, sınıfsız). Tanınmayan eşyalara yuvasına göre
genel bir görünüm verilir (ör. bilinmeyen tek el eşyası → kısa kılıç).
"""

import math

from ..models import Slot
from .model3d import EMIT, Builder, _axe, _staff, _sword, humanoid

sin, cos, pi = math.sin, math.cos, math.pi
GOLD, STEEL, WOOD = (230, 190, 80), (175, 178, 188), (110, 74, 42)

RACES = {
    "İnsan": dict(skin=(232, 196, 170), h=1.0, bulk=1.0, head_r=0.21, hair=(90, 60, 36)),
    "Elf": dict(skin=(242, 218, 196), h=1.05, bulk=0.9, head_r=0.2, hair=(240, 220, 140)),
    "Cüce": dict(skin=(230, 180, 150), h=0.74, bulk=1.4, head_r=0.25, hair=(190, 90, 40)),
    "Ork": dict(skin=(104, 152, 72), h=1.0, bulk=1.3, head_r=0.22, hair=(30, 30, 30)),
    "Goblin": dict(skin=(120, 170, 70), h=0.72, bulk=0.85, head_r=0.24, hair=(40, 40, 30)),
}
CLASSES = {
    None: dict(top=(150, 118, 84), legs=(92, 72, 52)),
    "Barbar": dict(top=None, legs=(100, 70, 40)),
    "Sihirbaz": dict(top=(52, 70, 150), legs=(52, 70, 150), robe=(52, 70, 150)),
    "Rahip": dict(top=(236, 232, 220), legs=(236, 232, 220), robe=(236, 232, 220)),
    "Ozan": dict(top=(170, 40, 50), legs=(230, 190, 70)),
}


def hero(race=None, cls=None, cards=()):
    race = race if race in RACES else "İnsan"
    cls = cls if cls in CLASSES else None
    R = RACES[race]
    C = CLASSES[cls]
    # bilinmeyen eşyalar yuvalarına göre bilinen bir görünüme çevrilir
    items = []
    for c in cards:
        n = c.name
        if n not in KNOWN:
            n = FALLBACK.get(c.slot)
        if n:
            items.append(n)
    names = set(items)
    b = Builder()
    skin = R["skin"]
    top = C["top"] or skin
    robe = C.get("robe")
    if "Kutsal Cübbe" in names:
        robe = (240, 236, 226)
        top = robe
    H = humanoid(b, skin, top, C["legs"], (60, 42, 28), h=R["h"], bulk=R["bulk"], head_r=R["head_r"], robe=robe,
                 eye=(50, 40, 30), eye_glow=False, sleeves=top)
    hy, hr, W, sh = H["head_y"], H["head_r"], H["W"], H["sh_y"]
    hip = H["hip_y"]
    # ---- ırk ayrıntıları (baş)
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.3, -hr * 0.15), (hr * 1.02, hr * 0.85, hr * 1.0), R["hair"], seg=10, rings=4, half=True)
    if race == "Elf":
        b.ellipsoid((0, hy - hr * 0.4, -hr * 0.55), (hr * 0.85, hr * 1.4, hr * 0.45), R["hair"], seg=8, rings=5)
        for s in (-1, 1):
            b.cone((s * hr * 0.85, hy + hr * 0.1, 0), (s * hr * 1.9, hy + hr * 0.75, -hr * 0.3), 0.055, skin, seg=4)
    elif race == "Cüce":
        b.sphere((0, hy - hr * 0.05, hr * 0.98), 0.075, (225, 150, 130), 7, 4)
        b.cone((0, hy - hr * 0.3, hr * 0.6), (0, hy - hr * 2.6, hr * 0.75), hr * 0.85, R["hair"], seg=8)
    elif race == "Ork":
        for s in (-1, 1):
            b.cone((s * hr * 0.4, hy - hr * 0.55, hr * 0.75), (s * hr * 0.48, hy, hr * 0.98), 0.04, (240, 235, 210), seg=4)
            b.cone((s * hr * 0.9, hy + hr * 0.1, 0), (s * hr * 1.5, hy + hr * 0.4, -0.05), 0.06, skin, seg=4)
    elif race == "Goblin":
        for s in (-1, 1):
            b.cone((s * hr * 0.9, hy + hr * 0.1, 0), (s * hr * 2.3, hy + hr * 0.45, -hr * 0.25), 0.08, skin, seg=4)
        b.cone((0, hy, hr * 0.85), (0, hy - hr * 0.4, hr * 1.5), 0.06, skin, seg=5)
    else:
        b.cone((0, hy + hr * 0.05, hr * 0.9), (0, hy - hr * 0.2, hr * 1.12), 0.04, skin, seg=4)
    b.box((0, hy - hr * 0.45, hr * 0.86), (0.1, 0.02, 0.02), (140, 70, 60))
    # ---- başlık
    if "Tencere Miğfer" in names:
        b.tube((0, hy + hr * 0.35, 0), (0, hy + hr * 1.25, 0), hr * 1.15, hr * 1.1, (150, 150, 158), seg=12)
        b.box((hr * 1.5, hy + hr * 1.0, 0), (hr * 0.9, 0.04, 0.06), (40, 34, 30))
    elif "Boynuzlu Kask" in names:
        b.ellipsoid((0, hy + hr * 0.25, 0), (hr * 1.1, hr * 0.9, hr * 1.1), STEEL, seg=10, rings=4, half=True)
        b.box((0, hy + hr * 0.2, hr * 1.0), (0.05, hr * 0.9, 0.04), STEEL)
        for s in (-1, 1):
            b.chain([(s * hr * 0.9, hy + hr * 0.6, 0), (s * hr * 1.7, hy + hr * 1.0, 0), (s * hr * 1.9, hy + hr * 1.9, 0.05)],
                    [0.07, 0.05, 0.01], (240, 232, 210), seg=6)
    elif "Düşünür Şapkası" in names or cls == "Sihirbaz":
        hat = (110, 60, 160) if "Düşünür Şapkası" in names else (52, 70, 150)
        b.tube((0, hy + hr * 0.55, 0), (0, hy + hr * 0.65, 0), hr * 2.0, hr * 2.0, hat, seg=14)
        b.tube((0, hy + hr * 0.6, 0), (-0.2, hy + hr * 3.8, -0.2), hr * 1.0, 0.0, hat, seg=12)
        if "Düşünür Şapkası" in names:
            for x, y, z in ((-0.08, hy + hr * 1.5, hr * 0.7), (0.06, hy + hr * 2.3, hr * 0.45)):
                b.sphere((x, y, z), 0.035, (255, 230, 120), 5, 3, EMIT)
            b.glow((0, hy + hr * 1.8, hr * 0.8), (0, 0, 1), (255, 220, 120), 0.25)
    elif cls == "Ozan":
        b.ellipsoid((0, hy + hr * 0.75, 0), (hr * 1.7, hr * 0.12, hr * 1.5), (60, 40, 80), seg=12, rings=2)
        b.ellipsoid((0, hy + hr * 0.85, 0), (hr * 0.95, hr * 0.5, hr * 0.95), (60, 40, 80), seg=10, rings=4, half=True)
        b.poly([(hr * 0.6, hy + hr * 0.9, 0), (hr * 1.6, hy + hr * 2.4, -0.2), (hr * 1.9, hy + hr * 2.2, -0.3)], (240, 80, 60))
    if cls == "Rahip":
        b.ring((0, hy + hr * 1.5 + (0.25 if "Boynuzlu Kask" in names else 0), -0.05), hr * 0.95, 0.02, (255, 225, 120), axis="y", seg=16, flags=EMIT)
    # ---- gövde: sınıf ve zırh
    b.use(H["body"])
    if cls == "Barbar":
        b.ellipsoid((0, hip, 0.0), (0.38 * W, 0.15, 0.28 * W), (120, 88, 56), seg=10, rings=4)
        for s in (-1, 1):
            b.ellipsoid((s * 0.48 * W, sh + 0.02, -0.02), (0.22 * W, 0.14, 0.22 * W), (120, 88, 56), seg=8, rings=4)
    if cls == "Ozan" and "Ozan Lavtası" not in names:
        for i in range(3):
            b.box((0, hip + 0.15 + i * 0.14, 0.23 * W), (0.36 * W, 0.04, 0.02), (230, 190, 70))
    torso_c = (0, (hip + sh) / 2 + 0.06, 0)
    torso_r = (0.37 * W, (sh - hip) / 2 + 0.16, 0.235 * W)
    if "Deri Yelek" in names:
        b.ellipsoid(torso_c, torso_r, (120, 76, 40), seg=12, rings=7, color_fn=lambda i, j: (120, 76, 40) if j not in (3, 4) else top)
    elif "Alevli Zırh" in names:
        b.ellipsoid(torso_c, torso_r, (170, 50, 30), seg=12, rings=7, color_fn=lambda i, j: (170, 50, 30) if (i + j) % 4 else (210, 90, 40))
        for s in (-1, 1):
            b.ellipsoid((s * 0.46 * W, sh + 0.04, 0), (0.2 * W, 0.12, 0.2 * W), (150, 40, 26), seg=8, rings=3, half=True)
            for k in range(3):
                b.cone((s * (0.4 + k * 0.08) * W, sh + 0.1, -0.05 + k * 0.05), (s * (0.42 + k * 0.1) * W, sh + 0.38, -0.05 + k * 0.05),
                       0.05, (255, 140 + k * 30, 40), seg=4, flags=EMIT)
        b.glow((0, sh + 0.25, 0.2), (0, 0, 1), (255, 120, 40), 0.45)
    elif "Mithril Gömlek" in names:
        b.ellipsoid(torso_c, torso_r, (200, 210, 225), seg=14, rings=8, color_fn=lambda i, j: (215, 225, 240) if (i + j) % 2 else (170, 180, 200))
        b.box((0, hip + 0.05, 0.22 * W), (0.5 * W, 0.06, 0.04), (120, 90, 50))
    elif "Kutsal Cübbe" in names:
        b.box((0, 1.0 * R["h"], 0.33 * W), (0.12, 1.0 * R["h"], 0.03), GOLD)
        b.box((0, sh - 0.25, 0.27 * W), (0.05, 0.24, 0.03), (255, 220, 110), flags=EMIT)
        b.box((0, sh - 0.2, 0.27 * W), (0.16, 0.05, 0.03), (255, 220, 110), flags=EMIT)
        b.glow((0, sh - 0.22, 0.31 * W), (0, 0, 1), (255, 220, 110), 0.3)
    # ---- ayakkabı
    feet_y = 0.07
    for s in (-1, 1):
        fx = s * 0.19 * W
        if robe:
            fx = s * 0.15 * W
        if "Hızlı Çizmeler" in names:
            b.tube((fx, 0.05, 0.02), (fx, 0.42 * R["h"], 0.02), 0.12 * W, 0.12 * W, (40, 140, 150), seg=8)
            b.box((fx, 0.06, 0.08), (0.2 * W, 0.12, 0.34), (40, 140, 150))
            b.poly([(fx + s * 0.11 * W, 0.35 * R["h"], 0.0), (fx + s * 0.35, 0.5 * R["h"], -0.15), (fx + s * 0.3, 0.32 * R["h"], -0.18)], (240, 240, 250))
        elif "Demir Postal" in names:
            b.tube((fx, 0.05, 0.02), (fx, 0.36 * R["h"], 0.02), 0.13 * W, 0.13 * W, (130, 132, 140), seg=8)
            b.box((fx, 0.07, 0.09), (0.24 * W, 0.15, 0.38), (110, 112, 120))
            b.box((fx, 0.18 * R["h"], 0.12), (0.25 * W, 0.04, 0.3), (80, 82, 90))
        elif "Tavşan Terlikleri" in names:
            b.ellipsoid((fx, 0.08, 0.1), (0.13 * W, 0.09, 0.22), (250, 200, 220), seg=8, rings=4)
            for k in (-1, 1):
                b.ellipsoid((fx + k * 0.05, 0.22, 0.12), (0.03, 0.12, 0.02), (250, 220, 235), seg=6, rings=3)
            b.sphere((fx, 0.12, 0.3), 0.03, (220, 90, 120), 5, 3)
    # ---- aksesuarlar
    if "Gölge Pelerini" in names:
        b.part((0, sh, -0.12), lambda t, r: (0.08 * sin(t * 1.3) + 0.2 * r, 0, 0.03 * sin(t)))
        for k in range(5):
            xa, xb = -0.45 + k * 0.18, -0.45 + (k + 1) * 0.18
            b.poly([(xa * W, sh, -0.2), (xb * W, sh, -0.2), (xb * 1.3 * W, 0.12, -0.45), (xa * 1.3 * W, 0.12, -0.45)], (40, 34, 60))
        b.use(H["body"])
    if "Şans Tılsımı" in names:
        b.tube((-0.15 * W, sh + 0.05, 0.1), (0, sh - 0.25, 0.25 * W), 0.01, 0.01, GOLD, seg=3, caps=False)
        b.tube((0.15 * W, sh + 0.05, 0.1), (0, sh - 0.25, 0.25 * W), 0.01, 0.01, GOLD, seg=3, caps=False)
        b.sphere((0, sh - 0.27, 0.26 * W), 0.05, (80, 230, 120), 6, 4, EMIT)
        b.glow((0, sh - 0.27, 0.31 * W), (0, 0, 1), (80, 230, 120), 0.2)
    if "Seyyar Top" in names:                                # omzunda taşıdığı top
        b.tube((0.3 * W, sh + 0.08, -0.35), (0.3 * W, sh + 0.2, 0.4), 0.11, 0.09, (50, 48, 52), seg=9)
        b.ring((0.3 * W, sh + 0.2, 0.4), 0.1, 0.025, GOLD, axis="z", seg=10)
        b.sphere((0.3 * W, sh + 0.08, -0.38), 0.12, (40, 38, 42), 8, 5)
        b.tube((-0.3 * W, sh - 0.05, 0.12), (0.3 * W, sh + 0.05, -0.05), 0.015, 0.015, (90, 60, 30), seg=3, caps=False)
    # ---- eller
    one = [n for n in items if n in ONE_HAND]
    two = [n for n in items if n in TWO_HANDS]
    shields = [n for n in one if "Kalkan" in n]
    weapons = [n for n in one if "Kalkan" not in n]
    right, left = H["arms"][1], H["arms"][0]
    rh, lh = H["hands"][1], H["hands"][0]
    if two:
        ONE_OR_TWO[two[0]](b, right, rh, left, lh)
    order = weapons + shields
    slots = [(right, rh, 1), (left, lh, -1)] if not shields or weapons else [(left, lh, -1), (right, rh, 1)]
    for name, (arm, hand, side) in zip(order, slots):
        b.use(arm)
        ONE_HAND[name](b, hand, side)
    if "Kuyruklu Yüzük" in names:
        b.use(left)
        b.ring((lh[0], lh[1] + 0.02, lh[2] + 0.04), 0.05, 0.015, GOLD, axis="y", seg=8)
        b.sphere((lh[0], lh[1] + 0.03, lh[2] + 0.1), 0.03, (255, 60, 120), 5, 3, EMIT)
        b.glow((lh[0], lh[1] + 0.03, lh[2] + 0.13), (0, 0, 1), (255, 60, 120), 0.18)
    b.use(H["body"])
    return b.model(size=0.7)


def _dagger(color, glow=None):
    def f(b, hand, side):
        hx, hy, hz = hand
        b.box((hx, hy, hz + 0.03), (0.05, 0.05, 0.12), (70, 50, 30))
        b.box((hx, hy, hz + 0.1), (0.16, 0.03, 0.03), (120, 100, 60))
        b.tube((hx, hy + 0.01, hz + 0.11), (hx, hy + 0.12, hz + 0.45), 0.035, 0.005, color, seg=4, flags=EMIT if glow else 0)
        if glow:
            b.glow((hx, hy + 0.08, hz + 0.32), (0, 0, 1), glow, 0.2)
    return f


def _short_sword(b, hand, side):
    _sword(b, hand, length=0.75)


def _mace(b, hand, side):
    hx, hy, hz = hand
    b.tube((hx, hy - 0.1, hz - 0.05), (hx, hy + 0.25, hz + 0.45), 0.03, 0.03, WOOD, seg=5)
    b.sphere((hx, hy + 0.3, hz + 0.52), 0.1, STEEL, 8, 5)
    for d in ((0.1, 0, 0), (-0.1, 0, 0), (0, 0.1, 0), (0, 0, 0.1), (0, -0.07, 0.07)):
        b.cone((hx, hy + 0.3, hz + 0.52), (hx + d[0] * 1.6, hy + 0.3 + d[1] * 1.6, hz + 0.52 + d[2] * 1.6), 0.03, STEEL, seg=3)


def _magic_staff(b, hand, side):
    _staff(b, hand, orb=(190, 110, 255), wood=(90, 64, 40), length=1.7)


def _round_shield(b, hand, side):
    hx, hy, hz = hand
    c = (hx + side * 0.06, hy + 0.15, hz + 0.18)
    b.tube((c[0], c[1], c[2] - 0.03), (c[0], c[1], c[2] + 0.03), 0.3, 0.3, (140, 96, 54), seg=12)
    b.ring((c[0], c[1], c[2] + 0.035), 0.3, 0.025, (90, 90, 96), axis="z", seg=12)
    b.sphere((c[0], c[1], c[2] + 0.05), 0.06, STEEL, 6, 4)


def _door_shield(b, hand, side):
    hx, hy, hz = hand
    c = (hx + side * 0.08, hy + 0.3, hz + 0.2)
    b.box(c, (0.55, 0.95, 0.07), (120, 80, 44))
    for dy in (-0.3, 0.3):
        b.box((c[0], c[1] + dy, c[2] + 0.045), (0.57, 0.06, 0.02), (70, 70, 76))
    for k in range(4):
        b.box((c[0] - 0.2 + k * 0.135, c[1], c[2] + 0.04), (0.015, 0.93, 0.01), (80, 52, 28))
    b.ring((c[0] + 0.15, c[1], c[2] + 0.06), 0.05, 0.012, STEEL, axis="z", seg=8)


def _giant_axe(b, right, rh, left, lh):
    b.use(right)
    _axe(b, rh, big=1.5)


def _war_hammer(b, right, rh, left, lh):
    b.use(right)
    hx, hy, hz = rh
    b.tube((hx, hy - 0.25, hz - 0.2), (hx, hy + 0.5, hz + 0.6), 0.04, 0.04, WOOD, seg=5)
    b.box((hx, hy + 0.55, hz + 0.65), (0.22, 0.22, 0.42), (150, 152, 160), rot=(-0.85, 0, 0))
    b.box((hx, hy + 0.55, hz + 0.65), (0.24, 0.06, 0.2), GOLD, rot=(-0.85, 0, 0))


def _long_bow(b, right, rh, left, lh):
    b.use(left)
    hx, hy, hz = lh
    pts = [(hx, hy + 0.75 * sin(a), hz + 0.12 + 0.28 * cos(a)) for a in [-1.25 + i * 0.3125 for i in range(9)]]
    b.chain(pts, [0.028] * len(pts), WOOD, seg=4)
    b.tube(pts[0], pts[-1], 0.006, 0.006, (230, 230, 220), seg=3, caps=False)


def _lute(b, right, rh, left, lh):
    for arm in (right, left):
        arm.anim = (lambda s: lambda t, r: (-0.9 - 0.06 * sin(t * 8 + s) - 0.5 * r, 0, s * 0.35))(1 if arm is right else -1)
    b.part((0, 1.2, 0.3), lambda t, r: (0, 0, 0.06 * sin(t * 5)))
    b.ellipsoid((0.12, 1.05, 0.34), (0.22, 0.26, 0.09), (170, 110, 50), seg=10, rings=5)
    b.tube((0.12, 1.05, 0.44), (0.12, 1.05, 0.45), 0.06, 0.06, (40, 24, 14), seg=8)
    b.box((-0.2, 1.38, 0.36), (0.06, 0.48, 0.05), (90, 60, 30), rot=(0, 0, 0.8))


def _fire_spear(b, right, rh, left, lh):
    b.use(right)
    hx, hy, hz = rh
    b.tube((hx, hy - 0.6, hz - 0.1), (hx, hy + 1.2, hz + 0.25), 0.03, 0.03, WOOD, seg=5)
    b.cone((hx, hy + 1.2, hz + 0.25), (hx, hy + 1.55, hz + 0.32), 0.07, (255, 120, 30), seg=5, flags=EMIT)
    b.glow((hx, hy + 1.35, hz + 0.35), (0, 0, 1), (255, 120, 30), 0.4)


ONE_HAND = {
    "Paslı Hançer": _dagger((150, 100, 70)),
    "Kısa Kılıç": _short_sword,
    "Çivili Topuz": _mace,
    "Büyülü Asa": _magic_staff,
    "Elf Hançeri": _dagger((120, 255, 160), glow=(120, 255, 160)),
    "Ahşap Kalkan": _round_shield,
    "Kale Kapısı Kalkanı": _door_shield,
}
TWO_HANDS = {
    "Dev Balta": _giant_axe,
    "Savaş Çekici": _war_hammer,
    "Uzun Yay": _long_bow,
    "Ozan Lavtası": _lute,
    "Ateş Mızrağı": _fire_spear,
}
ONE_OR_TWO = TWO_HANDS
KNOWN = set(ONE_HAND) | set(TWO_HANDS) | {
    "Tencere Miğfer", "Boynuzlu Kask", "Düşünür Şapkası", "Deri Yelek", "Alevli Zırh", "Mithril Gömlek", "Kutsal Cübbe",
    "Hızlı Çizmeler", "Demir Postal", "Tavşan Terlikleri", "Şans Tılsımı", "Kuyruklu Yüzük", "Gölge Pelerini", "Seyyar Top"}
FALLBACK = {Slot.HEAD: "Tencere Miğfer", Slot.ARMOR: "Deri Yelek", Slot.FEET: "Demir Postal",
            Slot.ONE_HAND: "Kısa Kılıç", Slot.TWO_HANDS: "Dev Balta"}
