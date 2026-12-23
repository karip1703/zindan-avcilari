"""Küçük bir 3B çizici ve canavarların koddan kurulan modelleri.

Hiçbir model dosyası kullanılmaz: her canavar küre, silindir, koni, kutu ve yüzeylerden kurulur
(low-poly). Çizim tamamen pygame ile yapılır:
    - köşeler parça parça döndürülür (kol sallama, kanat çırpma, pelerin dalgalanması, kükreme)
    - arkaya bakan yüzler atılır, kalanlar uzaktan yakına sıralanıp çizilir (ressam algoritması)
    - her yüz iki ışıkla boyanır: önden-soldan meşale ışığı, arkadan kırmızı kenar ışığı
    - EMIT işaretli yüzler (gözler, büyü küreleri) ışıktan etkilenmez; parıltıları ayrıca çizilir

Modeller cinema.py'deki kapı sahnesinde kullanılır: build(kart_adı) → Model, render(...) → çizer.
"""

import math

import pygame

EMIT = 1      # kendinden ışıklı (göz, kristal, alev)
DOUBLE = 2    # iki yüzlü ince yüzey (kanat zarı, pelerin)

sin, cos, pi = math.sin, math.cos, math.pi


# =================================================================== vektör yardımcıları

def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def _rot(v, ax, ay, az):
    """Önce X, sonra Y, sonra Z ekseni etrafında döndürür."""
    x, y, z = v
    if ax:
        c, s = cos(ax), sin(ax)
        y, z = y * c - z * s, y * s + z * c
    if ay:
        c, s = cos(ay), sin(ay)
        x, z = x * c + z * s, -x * s + z * c
    if az:
        c, s = cos(az), sin(az)
        x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def _shade(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))), max(0, min(255, int(c[2] * k))))


# =================================================================== model ve kurucu

class Part:
    """Birlikte hareket eden köşe ve yüzler. anim(t, roar) → (ax, ay, az[, tx, ty, tz])."""
    __slots__ = ("v", "f", "pivot", "anim", "glows")

    def __init__(self, pivot=(0, 0, 0), anim=None):
        self.v = []
        self.f = []
        self.pivot = pivot
        self.anim = anim
        self.glows = []          # (köşe, normal ucu köşesi, renk, boyut)


class Model:
    def __init__(self, parts, size=0.55, float_h=0.0, bob=0.0, sleeping=False, turntable=False):
        self.parts = parts
        self.turntable = turntable   # nesne: kendi etrafında yavaşça döner
        self.size = size         # sahne yüksekliğinin ne kadarını kaplasın
        self.float_h = float_h   # yerden yükseklik (hayalet, lich)
        self.bob = bob           # süzülme genliği
        self.sleeping = sleeping
        xs = [v[0] for p in parts for v in p.v]
        ys = [v[1] for p in parts for v in p.v]
        zs = [v[2] for p in parts for v in p.v]
        self.height = max(0.5, max(ys) - min(0, min(ys)) + float_h + bob)
        self.width = max(0.5, max(xs) - min(xs))
        self.depth = max(0.5, max(zs) - min(zs))
        self.faces = sum(len(p.f) for p in parts)


class Builder:
    def __init__(self):
        self.parts = []
        self.part()

    def part(self, pivot=(0, 0, 0), anim=None):
        p = Part(pivot, anim)
        self.parts.append(p)
        self.cur = p
        return p

    def use(self, part):
        self.cur = part

    def _v(self, p):
        self.cur.v.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.cur.v) - 1

    def _f(self, idx, color, hint=None, flags=0):
        idx = [i for k, i in enumerate(idx) if i not in idx[:k]]
        if len(idx) < 3:
            return
        if hint is not None:
            v = self.cur.v
            a, b, c = v[idx[0]], v[idx[1]], v[idx[2]]
            n = _cross(_sub(b, a), _sub(c, a))
            fc = _mul((sum(v[i][0] for i in idx), sum(v[i][1] for i in idx), sum(v[i][2] for i in idx)), 1 / len(idx))
            if _dot(n, _sub(fc, hint)) < 0:
                idx = idx[::-1]
        self.cur.f.append((tuple(idx), tuple(color), flags))

    # ---------------------------------------------------------------- temel şekiller

    def ellipsoid(self, c, r, color, seg=10, rings=6, color_fn=None, half=False, flags=0):
        cx, cy, cz = c
        rx, ry, rz = r if isinstance(r, tuple) else (r, r, r)
        if half:
            phis = [pi / 2 * i / rings for i in range(rings + 1)]
        else:
            phis = [-pi / 2 + pi * i / rings for i in range(rings + 1)]
        rows = []
        for ph in phis:
            if abs(cos(ph)) < 1e-6:
                k = self._v((cx, cy + ry * sin(ph), cz))
                rows.append([k] * seg)
            else:
                rows.append([self._v((cx + rx * cos(ph) * cos(2 * pi * j / seg), cy + ry * sin(ph),
                                      cz + rz * cos(ph) * sin(2 * pi * j / seg))) for j in range(seg)])
        for i in range(len(rows) - 1):
            for j in range(seg):
                idx = [rows[i][j], rows[i][(j + 1) % seg], rows[i + 1][(j + 1) % seg], rows[i + 1][j]]
                self._f(idx, color_fn(i, j) if color_fn else color, c, flags)
        if half:
            self._f(rows[0], color, (cx, cy + ry, cz), flags)

    def sphere(self, c, r, color, seg=8, rings=5, flags=0):
        self.ellipsoid(c, (r, r, r), color, seg, rings, flags=flags)

    def tube(self, p0, p1, r0, r1, color, seg=7, caps=True, flags=0, color1=None):
        d = _norm(_sub(p1, p0))
        a = (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)
        u = _norm(_cross(d, a))
        w = _cross(d, u)
        mid = _mul(_add(p0, p1), 0.5)

        def ring(p, r):
            if r < 1e-4:
                k = self._v(p)
                return [k] * seg
            return [self._v(_add(p, _add(_mul(u, r * cos(2 * pi * j / seg)), _mul(w, r * sin(2 * pi * j / seg))))) for j in range(seg)]
        ra, rb = ring(p0, r0), ring(p1, r1)
        for j in range(seg):
            self._f([ra[j], ra[(j + 1) % seg], rb[(j + 1) % seg], rb[j]], color, mid, flags)
        if caps:
            if r0 >= 1e-4:
                self._f(ra, color, mid, flags)
            if r1 >= 1e-4:
                self._f(rb, color1 or color, mid, flags)

    def cone(self, p0, p1, r, color, seg=6, flags=0):
        self.tube(p0, p1, r, 0.0, color, seg, True, flags)

    def chain(self, pts, radii, color, seg=7, flags=0):
        """Uç uca eklenmiş borular (kuyruk, boyun, dokunaç); eklemlere küre konur."""
        for i in range(len(pts) - 1):
            self.tube(pts[i], pts[i + 1], radii[i], radii[i + 1], color, seg, caps=False, flags=flags)
            if i > 0:
                self.sphere(pts[i], radii[i], color, seg, 4, flags)
        self.sphere(pts[0], radii[0], color, seg, 4, flags)

    def box(self, c, s, color, rot=(0, 0, 0), flags=0):
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        corners = []
        for x in (-hx, hx):
            for y in (-hy, hy):
                for z in (-hz, hz):
                    corners.append(self._v(_add(c, _rot((x, y, z), *rot))))
        # köşe sırası: x(0/1)*4 + y(0/1)*2 + z(0/1)
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self._f([corners[i] for i in q], color, c, flags)

    def poly(self, pts, color, hint=None, flags=0):
        """İnce yüzey. hint verilmezse iki yüzlü çizilir."""
        idx = [self._v(p) for p in pts]
        self._f(idx, color, hint, flags if hint is not None else flags | DOUBLE)

    def glow(self, p, normal, color, size):
        a = self._v(p)
        b = self._v(_add(p, _mul(_norm(normal), 0.1)))
        self.cur.glows.append((a, b, color, size))

    def eyes(self, y, z, dx, r, color, glow=True, x0=0.0, normal=(0, 0, 1)):
        for x in (x0 - dx, x0 + dx):
            self.sphere((x, y, z), r, color, 6, 4, EMIT)
            if glow:
                self.glow((x, y, z + r), normal, color, r * 3.2)

    def ring(self, c, radius, thick, color, axis="z", seg=14, flags=0):
        """Halka (simit): ekseni x, y ya da z olan çember boyunca borular."""
        def at(a):
            u, v = radius * cos(a), radius * sin(a)
            if axis == "z":
                return (c[0] + u, c[1] + v, c[2])
            if axis == "y":
                return (c[0] + u, c[1], c[2] + v)
            return (c[0], c[1] + u, c[2] + v)
        pts = [at(2 * pi * i / seg) for i in range(seg + 1)]
        for i in range(seg):
            self.tube(pts[i], pts[i + 1], thick, thick, color, 5, caps=False, flags=flags)

    def merge(self, model, offset=(0, 0, 0), scale=1.0, spin=0.0):
        """Başka bir modelin parçalarını küçültüp kaydırarak bu modele katar (hareketleriyle birlikte)."""
        ox, oy, oz = offset
        cs, sn = cos(spin), sin(spin)

        def place(v):
            x, z = v[0] * cs + v[2] * sn, -v[0] * sn + v[2] * cs
            return (x * scale + ox, v[1] * scale + oy, z * scale + oz)
        for part in model.parts:
            anim = part.anim
            if anim is not None:
                anim = (lambda a: lambda t, r: (lambda q: (q[0], q[1], q[2]) + tuple(x * scale for x in q[3:]))(a(t, r)))(anim)
            p = Part(place(part.pivot), anim)
            p.v = [place(v) for v in part.v]
            p.f = list(part.f)
            p.glows = [(a, b_, col, size * scale) for a, b_, col, size in part.glows]
            self.parts.append(p)
        self.cur = self.parts[0]

    def model(self, **kw):
        return Model(self.parts, **kw)


# =================================================================== çizim

LIGHT = _norm((-0.45, 0.55, 0.75))
RIM = _norm((0.55, 0.35, -0.75))
CAM_D = 7.0


def render(surf, model, cx, cy, ppu, yaw, t, roar=0.0, bright=1.0, pitch=0.12, rim=(255, 70, 40)):
    """Modeli (cx, cy) ayak noktasına, birim başına ppu pikselle çizer. Parıltı noktalarını döndürür:
    [(x, y, renk, yarıçap_piksel)]."""
    cyw, syw = cos(yaw), sin(yaw)
    cp, sp = cos(pitch), sin(pitch)
    breathe = 1 + 0.018 * sin(t * 2.4) + 0.05 * roar
    lift = model.float_h + model.bob * sin(t * 1.6)
    D = CAM_D
    polys = []
    glows = []
    lx, ly, lz = LIGHT
    rx_, ry_, rz_ = RIM
    for part in model.parts:
        anim = part.anim(t, roar) if part.anim else None
        out = []
        if anim:
            ax, ay, az = anim[0], anim[1], anim[2]
            tx, ty, tz = (anim[3], anim[4], anim[5]) if len(anim) > 3 else (0.0, 0.0, 0.0)
            px, py, pz = part.pivot
        for v in part.v:
            if anim:
                x, y, z = _rot((v[0] - px, v[1] - py, v[2] - pz), ax, ay, az)
                x, y, z = x + px + tx, y + py + ty, z + pz + tz
            else:
                x, y, z = v
            y = y * breathe + lift
            x, z = x * cyw + z * syw, -x * syw + z * cyw
            y, z = y * cp - z * sp, y * sp + z * cp
            out.append((x, y, z))
        proj = []
        for x, y, z in out:
            k = ppu * D / max(0.5, D - z)
            proj.append((cx + x * k, cy - y * k))
        for idx, color, flags in part.f:
            a = out[idx[0]]
            b = out[idx[1]]
            c = out[idx[2]]
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            if nx * -a[0] + ny * -a[1] + nz * (D - a[2]) <= 0:
                if not flags & DOUBLE:
                    continue
                nx, ny, nz = -nx, -ny, -nz
            if flags & EMIT:
                col = color
            else:
                nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                d1 = (nx * lx + ny * ly + nz * lz) / nl
                d2 = (nx * rx_ + ny * ry_ + nz * rz_) / nl
                k = (0.30 + 0.80 * (d1 if d1 > 0 else 0)) * bright
                e = (d2 if d2 > 0 else 0) * 0.55 * bright
                col = (min(255, int(color[0] * k + rim[0] * e)), min(255, int(color[1] * k + rim[1] * e)),
                       min(255, int(color[2] * k + rim[2] * e)))
            depth = 0.0
            for i in idx:
                depth += out[i][2]
            polys.append((depth / len(idx), [proj[i] for i in idx], col))
        for a, b, color, size in part.glows:
            if out[b][2] > out[a][2]:            # parıltı kameraya bakıyorsa
                k = ppu * D / max(0.5, D - out[a][2])
                glows.append((proj[a][0], proj[a][1], color, size * k))
    polys.sort(key=lambda p: p[0])
    draw_poly = pygame.draw.polygon
    for _, pts, col in polys:
        draw_poly(surf, col, pts)
    return glows


# =================================================================== insansı gövde

def _arm_anim(side, lift=2.0, swing=0.12, base=0.12):
    return lambda t, r: (-swing * sin(t * 1.4 + side) - lift * r, 0, side * (base + 0.35 * r))


def humanoid(b, skin, top, legs, shoes, h=1.0, bulk=1.0, head_r=0.22, robe=None, arm_r=0.085, leg_r=0.11,
             eye=None, eye_r=0.035, head_shape=(1.0, 1.1, 1.0), sleeves=None, hands=None, arm_lift=2.0, neck=True,
             torso_shape=(1.0, 1.0), eye_glow=True):
    """Ayakta duran insansı beden. Baş ve kollar ayrı parçalardır (dönerler). Konumları döndürür."""
    W = bulk
    hip_y = 0.95 * h
    sh_y = 1.6 * h
    head_y = sh_y + 0.1 * h + head_r * head_shape[1]
    body = b.cur
    if robe:
        b.tube((0, sh_y - 0.1, 0), (0, 0.02, 0), 0.28 * W, 0.5 * W, robe, seg=10)
        b.ellipsoid((0, 0.04, 0), (0.5 * W, 0.04, 0.5 * W), robe, seg=10, rings=3)
    else:
        for s in (-1, 1):
            b.tube((s * 0.17 * W, hip_y, 0), (s * 0.19 * W, 0.12, 0.02), leg_r * W, leg_r * 0.8 * W, legs)
            b.box((s * 0.19 * W, 0.06, 0.07), (0.18 * W, 0.12, 0.32), shoes)
        b.ellipsoid((0, hip_y, 0), (0.3 * W, 0.17, 0.19 * W), legs, seg=10, rings=5)
    b.ellipsoid((0, (hip_y + sh_y) / 2 + 0.06, 0), (0.35 * W * torso_shape[0], (sh_y - hip_y) / 2 + 0.14, 0.22 * W * torso_shape[1]),
                top, seg=12, rings=7)
    if neck:
        b.tube((0, sh_y, 0), (0, sh_y + 0.14 * h, 0), 0.08 * W, 0.075 * W, skin, seg=6)
    head = b.part((0, sh_y + 0.1 * h, 0), lambda t, r: (-0.35 * r + 0.04 * sin(t * 1.3), 0.18 * sin(t * 0.6), 0.05 * sin(t * 0.9)))
    b.ellipsoid((0, head_y, 0), (head_r * head_shape[0], head_r * head_shape[1], head_r * head_shape[2]), skin, seg=10, rings=7)
    if eye:
        b.eyes(head_y + head_r * 0.12, head_r * head_shape[2] * 0.86, head_r * 0.38, eye_r, eye, glow=eye_glow)
    arms = []
    hand_pos = []
    for s in (-1, 1):
        sx = s * 0.42 * W
        arm = b.part((sx, sh_y, 0), _arm_anim(s, arm_lift))
        b.sphere((sx, sh_y, 0), arm_r * W * 1.25, sleeves or top, 7, 4)
        hx, hy, hz = sx + s * 0.09 * W, sh_y - 0.7 * h, 0.07
        b.tube((sx, sh_y, 0), (hx, hy + 0.05, hz), arm_r * W, arm_r * 0.8 * W, sleeves or top)
        b.sphere((hx, hy, hz), 0.075 * W, hands or skin, 7, 4)
        arms.append(arm)
        hand_pos.append((hx, hy, hz))
    b.use(body)
    return {"body": body, "head": head, "arms": arms, "hands": hand_pos, "head_y": head_y, "head_r": head_r,
            "sh_y": sh_y, "hip_y": hip_y, "W": W, "hs": head_shape}


def _in(b, part):
    b.use(part)
    return b


def _sword(b, hand, color=(200, 205, 215), length=1.0, guard=(150, 120, 60)):
    hx, hy, hz = hand
    tip = (hx, hy + 0.35 * length, hz + 1.0 * length)
    b.box((hx, hy, hz + 0.02), (0.06, 0.06, 0.2), (70, 50, 30))
    b.box((hx, hy + 0.02, hz + 0.13), (0.3, 0.05, 0.05), guard)
    b.tube((hx, hy + 0.03, hz + 0.15), tip, 0.045, 0.01, color, seg=4)


def _axe(b, hand, head=(160, 160, 170), handle=(90, 60, 35), big=1.0):
    hx, hy, hz = hand
    top = (hx, hy + 0.55 * big, hz + 0.55 * big)
    b.tube((hx, hy - 0.2, hz - 0.2), top, 0.035, 0.035, handle, seg=5)
    c = (hx, top[1] - 0.05, top[2] - 0.05)
    b.box(c, (0.05, 0.38 * big, 0.3 * big), head, rot=(-0.78, 0, 0))
    b.box((hx, c[1] + 0.12, c[2] - 0.12), (0.04, 0.12, 0.12), (120, 120, 130), rot=(-0.78, 0, 0))


def _staff(b, hand, orb=None, wood=(80, 55, 35), length=1.6):
    hx, hy, hz = hand
    b.tube((hx, hy - 0.6, hz), (hx, hy + length - 0.6, hz + 0.05), 0.035, 0.03, wood, seg=5)
    if orb:
        p = (hx, hy + length - 0.5, hz + 0.05)
        b.sphere(p, 0.11, orb, 8, 5, EMIT)
        b.glow((p[0], p[1], p[2] + 0.11), (0, 0, 1), orb, 0.45)


# =================================================================== canavarlar

def vampire():
    b = Builder()
    skin, suit, red, black = (226, 218, 212), (30, 26, 36), (150, 16, 28), (14, 12, 18)
    H = humanoid(b, skin, suit, (24, 22, 30), (12, 10, 12), h=1.05, eye=(255, 40, 30), head_shape=(0.92, 1.15, 0.95),
                 hands=skin, arm_lift=1.6)
    hy, hr = H["head_y"], H["head_r"]
    # gömlek, yelek, madalyon
    b.ellipsoid((0, H["sh_y"] - 0.2, 0.15), (0.12, 0.2, 0.08), (235, 232, 228), seg=8, rings=4)
    b.ellipsoid((0, H["sh_y"] - 0.42, 0.14), (0.2, 0.2, 0.09), red, seg=8, rings=4)
    b.sphere((0, H["sh_y"] - 0.3, 0.24), 0.05, (240, 200, 80), 6, 4, EMIT)
    b.glow((0, H["sh_y"] - 0.3, 0.29), (0, 0, 1), (255, 60, 40), 0.12)
    # yüksek yaka (içi kırmızı)
    sy = H["sh_y"] + 0.05
    for s in (-1, 1):
        pts = [(s * 0.1, sy, -0.05), (s * 0.36, sy - 0.02, -0.02), (s * 0.4, sy + 0.3, -0.16), (s * 0.14, sy + 0.36, -0.2)]
        b.poly(pts, red, hint=(0, sy, -1.0))
        b.poly([(x, y, z - 0.02) for x, y, z in pts], black, hint=(0, sy, 1.0))
    # pelerin
    cape = b.part((0, H["sh_y"], -0.1), lambda t, r: (0.06 * sin(t * 1.3) + 0.35 * r, 0, 0.03 * sin(t * 0.8)))
    rows = [(H["sh_y"], 0.42, -0.2), (H["sh_y"] - 0.6, 0.6, -0.34), (H["sh_y"] - 1.2, 0.72, -0.42), (0.06, 0.8, -0.45)]
    for i in range(len(rows) - 1):
        (y0, w0, z0), (y1, w1, z1) = rows[i], rows[i + 1]
        for k in range(4):
            xa, xb = -1 + k * 0.5, -1 + (k + 1) * 0.5
            za0 = z0 + 0.12 * (1 - abs(xa)) * 0.5
            zb0 = z0 + 0.12 * (1 - abs(xb)) * 0.5
            wave = 0.05 * ((k + i) % 2)
            pts = [(xa * w0, y0, za0), (xb * w0, y0, zb0), (xb * w1, y1, z1 - wave), (xa * w1, y1, z1 - wave)]
            b.poly(pts, black, hint=(0, y0, 1.0))
            b.poly([(x, y, z + 0.015) for x, y, z in pts], red, hint=(0, y0, -1.5))
    # saç ve sivri burun çizgisi
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.18, -hr * 0.12), (hr * 1.0, hr * 1.12, hr * 1.02), black, seg=10, rings=5, half=True)
    b.ellipsoid((0, hy - hr * 0.1, -hr * 0.45), (hr * 0.9, hr * 0.7, hr * 0.6), black, seg=8, rings=4)
    b.cone((0, hy + hr * 0.75, hr * 0.55), (0, hy + hr * 0.25, hr * 0.92), 0.06, black, seg=4)
    for s in (-1, 1):
        b.cone((s * hr * 0.85, hy + hr * 0.15, 0), (s * hr * 1.35, hy + hr * 0.55, -hr * 0.2), 0.06, skin, seg=4)
        b.box((s * hr * 0.4, hy + hr * 0.42, hr * 0.86), (0.13, 0.025, 0.03), black, rot=(0, 0, s * 0.35))
        b.cone((s * hr * 0.2, hy - hr * 0.48, hr * 0.84), (s * hr * 0.2, hy - hr * 0.78, hr * 0.84), 0.022, (250, 250, 250), seg=4)
    b.box((0, hy - hr * 0.42, hr * 0.86), (0.16, 0.035, 0.03), (90, 10, 20))
    b.cone((0, hy + hr * 0.05, hr * 0.9), (0, hy - hr * 0.2, hr * 1.12), 0.04, skin, seg=4)
    return b.model(size=0.62)


def _skeleton(b, bone=(225, 220, 200), eye=(120, 255, 120), h=1.0, cloth=None):
    """İskelet: ince kemikler, kaburgalar, kafatası."""
    hip_y, sh_y = 0.95 * h, 1.6 * h
    for s in (-1, 1):
        b.tube((s * 0.15, hip_y, 0), (s * 0.17, 0.5 * h, 0.03), 0.04, 0.035, bone, seg=5)
        b.tube((s * 0.17, 0.5 * h, 0.03), (s * 0.18, 0.06, 0), 0.035, 0.03, bone, seg=5)
        b.sphere((s * 0.17, 0.5 * h, 0.03), 0.055, bone, 6, 4)
        b.box((s * 0.18, 0.03, 0.06), (0.12, 0.05, 0.22), bone)
    b.ellipsoid((0, hip_y, 0), (0.22, 0.09, 0.12), bone, seg=8, rings=4)
    b.tube((0, hip_y, -0.04), (0, sh_y + 0.12, -0.04), 0.035, 0.035, bone, seg=5)
    for i in range(5):
        y = sh_y - 0.08 - i * 0.1
        w = 0.26 - abs(i - 1.5) * 0.025
        b.tube((-w, y, 0.0), (w, y, 0.0), 0.022, 0.022, bone, seg=4)
        for s in (-1, 1):
            b.tube((s * w, y, 0.0), (s * w * 0.6, y - 0.02, 0.13), 0.02, 0.02, bone, seg=4)
    if cloth:
        b.ellipsoid((0, hip_y + 0.05, 0), (0.26, 0.16, 0.16), cloth, seg=8, rings=4)
    head = b.part((0, sh_y + 0.1, 0), lambda t, r: (-0.35 * r + 0.05 * sin(t * 1.7), 0.25 * sin(t * 0.7), 0.08 * sin(t * 1.1)))
    hy = sh_y + 0.32 * h
    b.ellipsoid((0, hy, 0), (0.2, 0.22, 0.21), bone, seg=10, rings=6)
    b.box((0, hy - 0.2, 0.08), (0.22, 0.07, 0.14), bone)
    for s in (-1, 1):
        b.sphere((s * 0.075, hy + 0.01, 0.16), 0.055, (20, 16, 14), 6, 4)
    b.eyes(hy + 0.01, 0.2, 0.075, 0.022, eye)
    for i in range(4):
        b.box((-0.06 + i * 0.04, hy - 0.16, 0.15), (0.025, 0.04, 0.02), (245, 240, 225))
    arms = []
    hands = []
    for s in (-1, 1):
        sx = s * 0.3
        arm = b.part((sx, sh_y, 0), _arm_anim(s, 2.0, 0.25))
        b.sphere((sx, sh_y, 0), 0.06, bone, 6, 4)
        b.tube((sx, sh_y, 0), (sx + s * 0.05, sh_y - 0.36, 0.04), 0.03, 0.028, bone, seg=5)
        b.tube((sx + s * 0.05, sh_y - 0.36, 0.04), (sx + s * 0.08, sh_y - 0.68, 0.1), 0.028, 0.024, bone, seg=5)
        b.sphere((sx + s * 0.08, sh_y - 0.72, 0.1), 0.05, bone, 6, 4)
        arms.append(arm)
        hands.append((sx + s * 0.08, sh_y - 0.72, 0.1))
    b.use(b.parts[0])
    return {"head": head, "arms": arms, "hands": hands, "head_y": hy, "sh_y": sh_y}


def bag_of_bones():
    b = Builder()
    S = _skeleton(b, eye=(140, 255, 120), cloth=(110, 90, 60))
    # sırtında kemik dolu çuval
    b.ellipsoid((0.05, 1.35, -0.32), (0.3, 0.38, 0.22), (140, 112, 70), seg=9, rings=6)
    for i, (x, y) in enumerate(((-0.1, 1.78), (0.12, 1.8), (0.02, 1.85))):
        b.tube((x, y - 0.15, -0.32), (x + 0.05 * (i - 1), y + 0.12, -0.3), 0.03, 0.03, (230, 225, 205), seg=4)
        b.sphere((x + 0.05 * (i - 1), y + 0.14, -0.3), 0.045, (230, 225, 205), 5, 3)
    b.tube((-0.25, 1.6, 0.05), (0.2, 1.1, -0.2), 0.025, 0.025, (90, 70, 45), seg=4)
    return b.model(size=0.55)


def zombie_mailman():
    b = Builder()
    skin, uni = (128, 160, 104), (52, 72, 120)
    H = humanoid(b, skin, uni, (40, 52, 88), (30, 24, 20), eye=(230, 255, 120), head_shape=(1.0, 1.05, 1.0), arm_lift=0.6)
    for arm in H["arms"]:
        arm.anim = (lambda s: (lambda t, r: (-1.45 - 0.08 * sin(t * 1.6 + s) - 0.4 * r, 0, s * 0.08)))(1 if arm is H["arms"][1] else -1)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.55, 0), (hr * 1.05, hr * 0.45, hr * 1.05), uni, seg=10, rings=4, half=True)
    b.box((0, hy + hr * 0.6, hr * 0.85), (hr * 1.6, 0.03, hr * 0.8), (25, 30, 45))
    b.box((0, hy - hr * 0.45, hr * 0.85), (0.14, 0.04, 0.03), (60, 20, 20))
    b.sphere((hr * 0.5, hy + hr * 0.1, hr * 0.8), 0.04, (90, 110, 70), 5, 3)
    b.use(H["body"])
    # postacı çantası ve mektuplar
    b.tube((-0.3, 1.62, 0.12), (0.35, 0.95, 0.18), 0.03, 0.03, (90, 60, 30), seg=4)
    b.box((0.4, 0.95, 0.12), (0.12, 0.32, 0.4), (120, 80, 40))
    b.box((0.4, 1.12, 0.18), (0.05, 0.12, 0.2), (240, 236, 220), rot=(0.2, 0, 0))
    b.box((-0.1, 1.2, 0.24), (0.12, 0.25, 0.05), (160, 60, 50))
    return b.model(size=0.58)


def goblin():
    b = Builder()
    skin = (110, 160, 70)
    H = humanoid(b, skin, (110, 70, 120), (70, 50, 40), (50, 35, 25), h=0.72, bulk=0.85, head_r=0.24,
                 eye=(255, 230, 60), head_shape=(1.1, 1.0, 1.0))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.cone((s * hr * 0.9, hy + hr * 0.1, 0), (s * hr * 2.2, hy + hr * 0.5, -hr * 0.3), 0.07, skin, seg=4)
    b.cone((0, hy, hr * 0.85), (0, hy - hr * 0.35, hr * 1.55), 0.06, skin, seg=5)
    # silindir şapka
    b.tube((0, hy + hr * 0.75, 0), (0, hy + hr * 0.82, 0), hr * 1.35, hr * 1.35, (25, 22, 28), seg=10)
    b.tube((0, hy + hr * 0.8, 0), (0, hy + hr * 2.3, 0), hr * 0.8, hr * 0.85, (25, 22, 28), seg=10)
    b.tube((0, hy + hr * 0.95, 0), (0, hy + hr * 1.15, 0), hr * 0.82, hr * 0.84, (160, 30, 40), seg=10, caps=False)
    # monokl
    b.tube((hr * 0.38, hy + hr * 0.12, hr * 0.95), (hr * 0.38, hy + hr * 0.12, hr * 1.0), 0.07, 0.07, (230, 190, 80), seg=8)
    b.box((-hr * 0.1, hy - hr * 0.45, hr * 0.85), (0.16, 0.03, 0.03), (40, 30, 20))
    # elinde vergi defteri ve tüy kalem
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.box((hx, hy2 + 0.05, hz + 0.1), (0.05, 0.36, 0.28), (150, 40, 40))
    b.box((hx + 0.03, hy2 + 0.05, hz + 0.1), (0.02, 0.32, 0.24), (240, 232, 210))
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.cone((hx, hy2 - 0.05, hz), (hx, hy2 + 0.35, hz + 0.15), 0.04, (240, 240, 245), seg=4)
    b.use(H["body"])
    b.ellipsoid((0, 0.62, 0.0), (0.27, 0.26, 0.2), (110, 70, 120), seg=10, rings=6)
    b.sphere((-0.22, 0.6, 0.12), 0.09, (230, 190, 70), 7, 4)
    b.box((-0.22, 0.6, 0.21), (0.08, 0.02, 0.02), (90, 60, 20))
    return b.model(size=0.45)


def mud_golem():
    b = Builder()
    mud, dark = (112, 82, 52), (80, 58, 38)
    H = humanoid(b, mud, mud, dark, dark, h=1.05, bulk=1.6, head_r=0.2, arm_r=0.12, leg_r=0.14,
                 eye=(255, 170, 40), eye_r=0.04, hands=dark)
    b.use(H["body"])
    for x, y, z, r in ((-0.3, 1.5, 0.25, 0.14), (0.35, 1.3, 0.22, 0.12), (0.0, 1.05, 0.3, 0.12), (0.25, 1.75, 0.1, 0.13),
                       (-0.4, 1.1, 0.1, 0.12), (0.1, 1.55, 0.32, 0.08)):
        b.sphere((x, y, z), r, dark if (x > 0) else (128, 96, 62), 7, 4)
    for x, y in ((-0.15, 1.3), (0.2, 1.6)):
        b.box((x, y, 0.34), (0.03, 0.18, 0.02), (255, 140, 40), rot=(0, 0, 0.4), flags=EMIT)
    for arm, hand in zip(H["arms"], H["hands"]):
        b.use(arm)
        b.sphere(hand, 0.17, dark, 7, 4)
    b.use(H["head"])
    hy, hr = H["head_y"], H["head_r"]
    b.sphere((0.1, hy + hr * 0.6, 0), hr * 0.6, (128, 96, 62), 7, 4)
    b.cone((-0.05, hy + hr * 0.6, 0.05), (-0.12, hy + hr * 1.8, 0), 0.04, (70, 110, 50), seg=4)
    return b.model(size=0.62)


def mummy():
    b = Builder()
    band, band2 = (214, 200, 168), (180, 164, 130)
    stripes = lambda i, j: band if i % 2 else band2
    hip_y, sh_y = 0.95, 1.55
    for s in (-1, 1):
        b.tube((s * 0.16, hip_y, 0), (s * 0.18, 0.08, 0.02), 0.11, 0.09, band2, seg=7)
        for k in range(4):
            y = 0.15 + k * 0.2
            b.tube((s * 0.17, y, 0.01), (s * 0.17, y + 0.06, 0.01), 0.115 - k * 0.004 + 0.01, 0.115 - k * 0.004 + 0.01, band, seg=7, caps=False)
    b.ellipsoid((0, (hip_y + sh_y) / 2 + 0.05, 0), (0.34, 0.48, 0.22), band, seg=12, rings=9, color_fn=stripes)
    b.tube((0, 0.95, 0), (0, 0.4, 0.02), 0.3, 0.38, (190, 172, 138), seg=10)   # etek gibi sargı
    b.tube((0, 0.78, 0.0), (0, 0.84, 0.0), 0.33, 0.35, band, seg=10, caps=False)
    b.tube((0, 0.55, 0.0), (0, 0.61, 0.0), 0.36, 0.37, band2, seg=10, caps=False)
    head = b.part((0, sh_y + 0.1, 0), lambda t, r: (-0.3 * r + 0.06 * sin(t * 1.2), 0.2 * sin(t * 0.5), 0.1 * sin(t * 0.8)))
    hy = sh_y + 0.36
    b.ellipsoid((0, hy, 0), (0.21, 0.24, 0.21), band, seg=10, rings=8, color_fn=lambda i, j: band if (i + j // 3) % 2 else band2)
    b.ellipsoid((0, hy + 0.2, -0.08), (0.16, 0.13, 0.16), band2, seg=8, rings=5)     # topuz (teyze!)
    b.box((0, hy + 0.02, 0.17), (0.3, 0.07, 0.08), (40, 30, 24))
    b.eyes(hy + 0.02, 0.21, 0.07, 0.028, (255, 220, 90))
    b.box((0.12, hy - 0.03, 0.2), (0.14, 0.12, 0.02), (180, 30, 140), rot=(0, 0, 0.3))  # gözlük/ruj süsü
    b.sphere((-0.17, hy - 0.04, 0.12), 0.035, (240, 220, 120), 5, 3)
    for s in (-1, 1):
        sx = s * 0.4
        b.part((sx, sh_y, 0), (lambda s: lambda t, r: (-1.5 - 0.1 * sin(t * 1.3 + s) - 0.4 * r, 0, s * 0.1))(s))
        b.sphere((sx, sh_y, 0), 0.1, band, 7, 4)
        b.tube((sx, sh_y, 0), (sx + s * 0.06, sh_y - 0.68, 0.06), 0.085, 0.07, band, seg=7)
        b.tube((sx + s * 0.06, sh_y - 0.5, 0.05), (sx + s * 0.08, sh_y - 0.85, 0.06), 0.03, 0.01, band2, seg=4)   # sarkan bez
        b.sphere((sx + s * 0.07, sh_y - 0.74, 0.07), 0.07, band2, 6, 4)
    return b.model(size=0.58)


def swamp_witch():
    b = Builder()
    skin, robe = (130, 170, 100), (42, 54, 40)
    H = humanoid(b, skin, robe, robe, (30, 26, 22), robe=robe, eye=(255, 230, 60), head_shape=(0.95, 1.05, 1.0))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.cone((0, hy, hr * 0.8), (0, hy - hr * 0.6, hr * 1.9), 0.06, skin, seg=5)
    b.sphere((0.03, hy - hr * 0.25, hr * 1.5), 0.03, (90, 120, 60), 5, 3)
    b.tube((0, hy + hr * 0.55, 0), (0, hy + hr * 0.62, 0), hr * 2.2, hr * 2.2, (24, 26, 24), seg=12)
    b.tube((0, hy + hr * 0.6, 0), (0.15, hy + hr * 3.4, -0.2), hr * 1.05, 0.0, (24, 26, 24), seg=10)
    b.tube((0, hy + hr * 0.7, 0), (0, hy + hr * 0.95, 0), hr * 1.0, hr * 0.95, (120, 60, 160), seg=10, caps=False)
    for s in (-1, 1):
        b.tube((s * hr * 0.9, hy + hr * 0.4, -0.05), (s * hr * 1.3, hy - hr * 1.8, -0.15), 0.05, 0.02, (60, 64, 60), seg=4)
    b.use(H["arms"][1])
    _staff(b, H["hands"][1], orb=(120, 255, 90), wood=(70, 50, 30))
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.tube((hx, hy2 - 0.1, hz + 0.05), (hx, hy2 - 0.05, hz + 0.1), 0.02, 0.02, (90, 70, 40))
    b.use(H["body"])
    # kazan
    b.ellipsoid((0.55, 0.22, 0.45), (0.28, 0.22, 0.28), (40, 40, 44), seg=10, rings=5)
    b.ellipsoid((0.55, 0.42, 0.45), (0.24, 0.03, 0.24), (110, 230, 70), seg=10, rings=2, flags=EMIT)
    b.glow((0.55, 0.45, 0.5), (0, 1, 0.4), (110, 230, 70), 0.4)
    return b.model(size=0.6)


def spider(body=(46, 36, 34), legs=(36, 28, 26), eye=(255, 40, 30), crystals=None, crown=False, big=1.0):
    b = Builder()
    k = big
    b.ellipsoid((0, 0.62 * k, -0.55 * k), (0.55 * k, 0.45 * k, 0.6 * k), body, seg=12, rings=7,
                color_fn=(lambda i, j: body if (j % 4) else tuple(min(255, c + 30) for c in body)))
    b.ellipsoid((0, 0.55 * k, 0.15 * k), (0.32 * k, 0.24 * k, 0.32 * k), body, seg=10, rings=6)
    for i, (x, y) in enumerate(((-0.12, 0.66), (0.12, 0.66), (-0.06, 0.72), (0.06, 0.72), (-0.17, 0.6), (0.17, 0.6))):
        b.sphere((x * k, y * k, 0.42 * k), (0.05 if i < 2 else 0.032) * k, eye, 6, 4, EMIT)
        if i < 2:
            b.glow((x * k, y * k, 0.47 * k), (0, 0, 1), eye, 0.14 * k)
    for s in (-1, 1):
        b.cone((s * 0.08 * k, 0.45 * k, 0.4 * k), (s * 0.05 * k, 0.25 * k, 0.5 * k), 0.05 * k, (20, 16, 14), seg=4)
    if crystals:
        for x, y, z, h in ((0, 1.05, -0.5, 0.5), (-0.25, 0.95, -0.7, 0.4), (0.28, 0.95, -0.45, 0.42), (0.05, 0.9, -0.95, 0.35), (-0.3, 0.8, -0.3, 0.3)):
            b.cone((x * k, y * k - 0.1, z * k), (x * k * 1.3, (y + h) * k, z * k * 1.05), 0.1 * k, crystals, seg=5, flags=EMIT)
        b.glow((0, 1.4 * k, -0.4 * k), (0, 0.3, 1), crystals, 0.6 * k)
    if crown:
        for i in range(5):
            a = -0.9 + i * 0.45
            b.cone((sin(a) * 0.18 * k, 0.76 * k, 0.15 * k + cos(a) * 0.12 * k), (sin(a) * 0.2 * k, 0.98 * k, 0.15 * k + cos(a) * 0.14 * k),
                   0.04 * k, (240, 200, 80), seg=4)
    for s in (-1, 1):
        for i in range(4):
            z = (0.32 - i * 0.2) * k
            ph = i * 1.3 + (0 if s > 0 else 0.65)
            b.part((s * 0.25 * k, 0.55 * k, z), (lambda ph, s: lambda t, r: (0.12 * sin(t * 5 + ph), 0.1 * sin(t * 5 + ph + 1), s * (0.08 * sin(t * 5 + ph) - 0.35 * r)))(ph, s))
            knee = (s * (0.85 + 0.05 * i) * k, 1.0 * k, z + (0.25 - i * 0.12) * k)
            foot = (s * (1.25 + 0.05 * i) * k, 0.0, z + (0.45 - i * 0.3) * k)
            b.tube((s * 0.25 * k, 0.55 * k, z), knee, 0.06 * k, 0.05 * k, legs, seg=5)
            b.sphere(knee, 0.06 * k, legs, 5, 3)
            b.tube(knee, foot, 0.05 * k, 0.015 * k, legs, seg=5)
            if crystals:
                b.cone(knee, (knee[0], knee[1] + 0.2 * k, knee[2]), 0.04 * k, crystals, seg=4, flags=EMIT)
    return b.model(size=0.45 if big <= 1 else 0.5)


def dragon(scale=1.0, skin=(160, 30, 24), belly=(220, 150, 70), wing=(110, 20, 20), horn=(230, 210, 170),
           eye=(255, 210, 60), sleeping=False):
    b = Builder()
    k = scale
    # gövde, karın
    b.ellipsoid((0, 0.85 * k, -0.2 * k), (0.55 * k, 0.5 * k, 0.8 * k), skin, seg=12, rings=7)
    b.ellipsoid((0, 0.72 * k, 0.05 * k), (0.42 * k, 0.38 * k, 0.6 * k), belly, seg=10, rings=6)
    for i in range(6):
        z = (0.35 - i * 0.22) * k
        b.cone((0, 1.3 * k - abs(i - 1.5) * 0.04 * k, z), (0, 1.55 * k - abs(i - 1.5) * 0.06 * k, z - 0.08 * k), 0.07 * k, horn, seg=4)
    # bacaklar
    for s in (-1, 1):
        for zf in (0.3, -0.6):
            hip = (s * 0.42 * k, 0.8 * k, zf * k)
            foot = (s * 0.5 * k, 0.05, (zf + 0.15) * k)
            b.tube(hip, foot, 0.17 * k, 0.1 * k, skin, seg=7)
            b.ellipsoid((foot[0], 0.07 * k, foot[2] + 0.08 * k), (0.13 * k, 0.07 * k, 0.18 * k), skin, seg=7, rings=3)
            for c in (-1, 0, 1):
                b.cone((foot[0] + c * 0.06 * k, 0.06 * k, foot[2] + 0.22 * k), (foot[0] + c * 0.07 * k, 0.0, foot[2] + 0.34 * k), 0.025 * k, horn, seg=4)
    # kuyruk
    tail = b.part((0, 0.8 * k, -0.9 * k), lambda t, r: (0, 0.25 * sin(t * 1.4), 0))
    pts = [(0, 0.8 * k, -0.9 * k), (0.15 * k, 0.55 * k, -1.4 * k), (0.45 * k, 0.3 * k, -1.8 * k), (0.9 * k, 0.2 * k, -1.9 * k), (1.3 * k, 0.25 * k, -1.7 * k)]
    b.chain(pts, [0.3 * k, 0.22 * k, 0.15 * k, 0.09 * k, 0.04 * k], skin, seg=7)
    b.cone(pts[-1], (1.55 * k, 0.3 * k, -1.55 * k), 0.12 * k, horn, seg=4)
    # kanatlar
    for s in (-1, 1):
        flap = (lambda s: lambda t, r: (0, 0, s * (0.35 * sin(t * (1.2 if sleeping else 2.6)) * (0.2 if sleeping else 1) + 0.25 - 0.55 * r)))(s)
        b.part((s * 0.35 * k, 1.2 * k, 0.0), flap)
        sh = (s * 0.35 * k, 1.2 * k, 0.0)
        if sleeping:
            elbow = (s * 0.75 * k, 1.35 * k, -0.35 * k)
            tip = (s * 0.7 * k, 1.0 * k, -1.0 * k)
        else:
            elbow = (s * 1.1 * k, 1.9 * k, -0.2 * k)
            tip = (s * 2.2 * k, 2.3 * k, -0.5 * k)
        b.tube(sh, elbow, 0.08 * k, 0.06 * k, skin, seg=5)
        b.tube(elbow, tip, 0.06 * k, 0.02 * k, skin, seg=5)
        b.cone(elbow, (elbow[0], elbow[1] + 0.2 * k, elbow[2]), 0.04 * k, horn, seg=4)
        lows = [(s * 0.4 * k, 0.95 * k, -0.6 * k), (s * 1.0 * k, 0.9 * k, -0.8 * k) if not sleeping else (s * 0.75 * k, 0.9 * k, -0.9 * k),
                (s * 1.7 * k, 1.2 * k, -0.8 * k) if not sleeping else (s * 0.72 * k, 0.95 * k, -1.0 * k)]
        b.poly([sh, elbow, lows[1], lows[0]], wing)
        b.poly([elbow, tip, lows[2], lows[1]], wing)
    # boyun ve baş
    nb = (0, 1.05 * k, 0.45 * k)
    if sleeping:
        neck = [nb, (0.25 * k, 0.6 * k, 0.75 * k), (0.5 * k, 0.3 * k, 0.75 * k)]
    else:
        neck = [nb, (0, 1.45 * k, 0.75 * k), (0, 1.85 * k, 0.85 * k)]
    b.part(nb, lambda t, r: (-0.15 * r + 0.04 * sin(t * 1.1), 0.12 * sin(t * 0.7), 0))
    b.chain(neck, [0.24 * k, 0.18 * k, 0.15 * k], skin, seg=8)
    hx, hy, hz = neck[-1]
    hd = 1 if not sleeping else 0
    hp = (hx, hy + 0.08 * k * hd, hz + 0.12 * k)
    b.ellipsoid(hp, (0.2 * k, 0.18 * k, 0.26 * k), skin, seg=10, rings=6)
    snout = (hx, hy + 0.02 * k * hd, hz + 0.42 * k)
    b.ellipsoid(snout, (0.13 * k, 0.1 * k, 0.22 * k), skin, seg=8, rings=5)
    for s in (-1, 1):
        b.sphere((hx + s * 0.06 * k, snout[1] + 0.07 * k, snout[2] + 0.17 * k), 0.025 * k, (40, 10, 8), 5, 3)
        b.cone((hx + s * 0.12 * k, hp[1] + 0.12 * k, hp[2] - 0.08 * k), (hx + s * 0.22 * k, hp[1] + 0.45 * k, hp[2] - 0.45 * k), 0.06 * k, horn, seg=5)
        b.cone((hx + s * 0.16 * k, hp[1] - 0.02 * k, hp[2] - 0.1 * k), (hx + s * 0.32 * k, hp[1] + 0.05 * k, hp[2] - 0.3 * k), 0.035 * k, horn, seg=4)
    if sleeping:
        for s in (-1, 1):
            b.box((hx + s * 0.11 * k, hp[1] + 0.06 * k, hp[2] + 0.17 * k), (0.08 * k, 0.015 * k, 0.02 * k), (40, 10, 8))
    else:
        b.eyes(hp[1] + 0.07 * k, hp[2] + 0.18 * k, 0.11 * k, 0.035 * k, eye, x0=hx)
    # alt çene (kükreyince açılır)
    b.part((hx, hy - 0.05 * k, hz + 0.1 * k), lambda t, r: (0.55 * r + 0.03 * sin(t * 2), 0, 0))
    jaw = (hx, snout[1] - 0.1 * k, snout[2] - 0.02 * k)
    b.ellipsoid(jaw, (0.11 * k, 0.05 * k, 0.2 * k), belly, seg=8, rings=4)
    if not sleeping:
        for s in (-1, 1):
            for zz in (0.05, 0.13):
                b.cone((hx + s * 0.07 * k, jaw[1] + 0.03 * k, jaw[2] + zz * k), (hx + s * 0.07 * k, jaw[1] + 0.1 * k, jaw[2] + zz * k), 0.018 * k, (250, 245, 230), seg=3)
        b.ellipsoid((hx, jaw[1] + 0.05 * k, jaw[2] + 0.02 * k), (0.07 * k, 0.03 * k, 0.12 * k), (255, 120, 30), seg=6, rings=3, flags=EMIT)
        b.glow((hx, jaw[1] + 0.06 * k, jaw[2] + 0.2 * k), (0, 0, 1), (255, 120, 30), 0.25 * k)
    b.use(b.parts[0])
    return b.model(size=0.55 if scale < 1 else 0.62, sleeping=sleeping)


def ghoul_pirate():
    b = Builder()
    skin = (130, 150, 120)
    H = humanoid(b, skin, (110, 30, 30), (50, 44, 40), (30, 24, 20), eye=(120, 255, 200), head_shape=(0.95, 1.08, 1.0))
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy + hr * 0.5, 0), (hr * 1.6, hr * 0.12, hr * 1.4), (24, 20, 20), seg=3, rings=2)   # üç köşeli şapka
    b.ellipsoid((0, hy + hr * 0.62, 0), (hr * 1.0, hr * 0.55, hr * 0.95), (24, 20, 20), seg=10, rings=4, half=True)
    b.box((0, hy + hr * 0.95, hr * 0.55), (0.12, 0.1, 0.02), (240, 236, 220))
    b.box((-hr * 0.38, hy + hr * 0.14, hr * 0.95), (0.12, 0.1, 0.03), (10, 10, 10))
    b.tube((-hr * 0.95, hy + hr * 0.4, 0), (hr * 0.9, hy - hr * 0.1, hr * 0.5), 0.012, 0.012, (10, 10, 10), seg=3, caps=False)
    for i in range(6):
        b.tube((-0.1 + i * 0.04, hy - hr * 0.6, hr * 0.7), (-0.1 + i * 0.04, hy - hr * 1.25, hr * 0.55), 0.02, 0.01, (120, 110, 100), seg=3)
    b.use(H["body"])
    b.ellipsoid((0, 1.0, 0.02), (0.33, 0.07, 0.24), (40, 34, 30), seg=10, rings=3)
    b.box((0.0, 1.0, 0.22), (0.1, 0.1, 0.02), (230, 190, 70))
    # tahta bacak
    b.tube((0.19, 0.5, 0.02), (0.19, 0.02, 0.02), 0.06, 0.045, (120, 84, 50), seg=6)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.box((hx, hy2, hz + 0.05), (0.06, 0.06, 0.16), (60, 40, 20))
    b.tube((hx, hy2 + 0.02, hz + 0.12), (hx, hy2 + 0.4, hz + 0.75), 0.05, 0.03, (200, 205, 215), seg=4)
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.cone((hx, hy2, hz), (hx, hy2 + 0.1, hz + 0.22), 0.05, (200, 200, 210), seg=4)   # kanca
    return b.model(size=0.6)


def cursed_knight():
    b = Builder()
    armor, dark = (70, 68, 82), (40, 38, 48)
    H = humanoid(b, armor, armor, dark, dark, h=1.05, bulk=1.15, head_r=0.23, eye=None, head_shape=(1.0, 1.1, 1.0),
                 hands=dark, sleeves=armor)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.box((0, hy + 0.02, hr * 0.92), (hr * 1.4, 0.05, 0.03), (190, 90, 255), flags=EMIT)
    b.glow((-hr * 0.35, hy + 0.02, hr), (0, 0, 1), (190, 90, 255), 0.12)
    b.glow((hr * 0.35, hy + 0.02, hr), (0, 0, 1), (190, 90, 255), 0.12)
    b.tube((0, hy + hr * 0.9, 0), (0, hy + hr * 1.6, -0.1), 0.04, 0.0, (130, 30, 40), seg=4)
    for s in (-1, 1):
        b.cone((s * hr * 0.8, hy + hr * 0.4, 0), (s * hr * 1.5, hy + hr * 1.3, -0.05), 0.07, (30, 28, 34), seg=5)
    b.use(H["body"])
    for s in (-1, 1):
        b.ellipsoid((s * 0.45, H["sh_y"] + 0.05, 0), (0.2, 0.13, 0.2), dark, seg=8, rings=4, half=True)
        b.cone((s * 0.45, H["sh_y"] + 0.12, 0), (s * 0.55, H["sh_y"] + 0.42, 0), 0.05, (30, 28, 34), seg=4)
    b.box((0, 1.3, 0.22), (0.05, 0.4, 0.02), (190, 90, 255), flags=EMIT)
    cape = b.part((0, H["sh_y"], -0.15), lambda t, r: (0.08 * sin(t * 1.2) + 0.3 * r, 0, 0))
    for k in range(5):
        xa, xb = -0.45 + k * 0.18, -0.45 + (k + 1) * 0.18
        bot = 0.15 + 0.15 * (k % 2)
        b.poly([(xa, H["sh_y"], -0.2), (xb, H["sh_y"], -0.2), (xb * 1.25, bot, -0.42), (xa * 1.25, bot + 0.1, -0.42)], (70, 14, 30))
    b.use(H["arms"][1])
    _sword(b, H["hands"][1], color=(150, 140, 170), length=1.25, guard=(60, 50, 70))
    b.use(H["arms"][0])
    hx, hy2, hz = H["hands"][0]
    b.box((hx - 0.08, hy2 + 0.2, hz + 0.08), (0.06, 0.6, 0.42), dark)
    b.box((hx - 0.12, hy2 + 0.2, hz + 0.08), (0.02, 0.3, 0.06), (190, 90, 255), flags=EMIT)
    return b.model(size=0.62)


def stone_troll():
    b = Builder()
    stone, dark = (120, 124, 120), (88, 90, 88)
    H = humanoid(b, stone, stone, dark, dark, h=1.1, bulk=1.75, head_r=0.23, arm_r=0.13, leg_r=0.15,
                 eye=(255, 200, 60), eye_r=0.035, torso_shape=(1.0, 1.1), hands=dark)
    b.use(H["body"])
    for x, y, z, r in ((-0.42, 1.72, -0.15, 0.22), (0.4, 1.75, -0.17, 0.2), (0.0, 1.7, -0.35, 0.24), (0.0, 1.35, 0.3, 0.15)):
        b.sphere((x, y, z), r, dark, 7, 4)
    for x, y, z in ((-0.1, 1.9, -0.45), (0.25, 1.88, -0.4)):
        b.cone((x, y, z), (x, y + 0.25, z - 0.1), 0.06, (100, 140, 80), seg=4)
    b.use(H["head"])
    hy, hr = H["head_y"], H["head_r"]
    b.box((0, hy + hr * 0.4, hr * 0.7), (hr * 1.8, 0.06, 0.1), dark)
    b.ellipsoid((0, hy - hr * 0.1, hr * 0.85), (hr * 0.4, hr * 0.3, hr * 0.35), dark, seg=6, rings=4)
    for s in (-1, 1):
        b.cone((s * hr * 0.4, hy - hr * 0.6, hr * 0.8), (s * hr * 0.45, hy - hr * 0.05, hr * 0.95), 0.03, (230, 225, 200), seg=4)
    b.use(H["arms"][1])
    hx, hy2, hz = H["hands"][1]
    b.tube((hx, hy2 - 0.1, hz - 0.1), (hx, hy2 + 0.4, hz + 0.9), 0.07, 0.17, (100, 72, 46), seg=7)
    for d in ((0.1, 0.38, 0.8), (-0.1, 0.42, 0.75), (0.0, 0.5, 0.88)):
        b.cone((hx + d[0], hy2 + d[1], hz + d[2]), (hx + d[0] * 2.2, hy2 + d[1] + 0.12, hz + d[2] + 0.05), 0.03, (200, 200, 190), seg=4)
    return b.model(size=0.64)


def orc_warlord():
    b = Builder()
    skin, armor = (96, 140, 70), (80, 70, 64)
    H = humanoid(b, skin, (70, 50, 40), (60, 44, 36), (40, 30, 24), h=1.05, bulk=1.45, head_r=0.22, arm_r=0.11, leg_r=0.13,
                 eye=(255, 60, 30), head_shape=(1.05, 1.0, 1.0), sleeves=skin)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.cone((s * hr * 0.4, hy - hr * 0.55, hr * 0.75), (s * hr * 0.5, hy + hr * 0.05, hr * 1.0), 0.045, (240, 235, 210), seg=4)
        b.cone((s * hr * 0.8, hy + hr * 0.5, 0), (s * hr * 1.9, hy + hr * 1.5, -0.1), 0.07, (230, 220, 190), seg=5)
        b.box((s * hr * 0.42, hy + hr * 0.38, hr * 0.85), (0.12, 0.03, 0.04), (30, 40, 20), rot=(0, 0, -s * 0.4))
    b.ellipsoid((0, hy + hr * 0.3, 0), (hr * 1.05, hr * 0.75, hr * 1.05), armor, seg=10, rings=4, half=True)
    b.box((0, hy + hr * 0.3, hr * 0.95), (0.06, 0.16, 0.05), armor)
    b.use(H["body"])
    for s in (-1, 1):
        b.ellipsoid((s * 0.58, H["sh_y"] + 0.05, 0), (0.26, 0.16, 0.26), armor, seg=8, rings=4, half=True)
        for k in range(3):
            b.cone((s * (0.5 + k * 0.08), H["sh_y"] + 0.15, -0.05 + k * 0.05), (s * (0.55 + k * 0.1), H["sh_y"] + 0.45, -0.05 + k * 0.05), 0.04, (210, 200, 180), seg=4)
    b.ellipsoid((0, 1.35, 0.12), (0.36, 0.35, 0.18), armor, seg=10, rings=5)
    b.box((0, 1.0, 0.28), (0.18, 0.14, 0.04), (200, 170, 60))
    b.use(H["arms"][1])
    _axe(b, H["hands"][1], big=1.35)
    return b.model(size=0.62)


def minotaur():
    b = Builder()
    fur, dark = (120, 74, 44), (80, 48, 30)
    H = humanoid(b, fur, fur, dark, (40, 30, 24), h=1.1, bulk=1.6, head_r=0.25, arm_r=0.12, leg_r=0.14,
                 eye=(255, 40, 30), head_shape=(0.95, 1.0, 1.1), torso_shape=(1.05, 1.0), hands=dark)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    b.ellipsoid((0, hy - hr * 0.25, hr * 0.85), (hr * 0.62, hr * 0.5, hr * 0.6), (170, 120, 90), seg=8, rings=5)
    for s in (-1, 1):
        b.sphere((s * hr * 0.22, hy - hr * 0.25, hr * 1.4), 0.04, (40, 20, 15), 5, 3)
        b.chain([(s * hr * 0.8, hy + hr * 0.5, 0), (s * hr * 1.9, hy + hr * 0.75, 0.0), (s * hr * 2.5, hy + hr * 1.6, 0.1)],
                [0.09, 0.06, 0.01], (235, 225, 200), seg=6)
        b.ellipsoid((s * hr * 1.05, hy + hr * 0.2, -0.05), (0.1, 0.05, 0.08), fur, seg=6, rings=3)
    b.tube((0, hy - hr * 0.55, hr * 1.38), (0, hy - hr * 0.52, hr * 1.42), 0.07, 0.07, (240, 200, 80), seg=8)
    b.use(H["body"])
    b.ellipsoid((0, 1.0, 0.02), (0.42, 0.12, 0.3), (60, 40, 30), seg=10, rings=3)
    b.ellipsoid((0, 1.55, 0.2), (0.34, 0.25, 0.14), (140, 90, 58), seg=10, rings=5)
    b.use(H["arms"][1])
    _axe(b, H["hands"][1], big=1.6, head=(170, 170, 180))
    b.use(H["arms"][0])
    _axe(b, H["hands"][0], big=1.0, head=(150, 150, 160))
    return b.model(size=0.64)


def lich():
    b = Builder()
    robe, bone = (44, 24, 64), (220, 214, 196)
    S = None
    hip_y, sh_y = 0.95, 1.6
    b.tube((0, sh_y - 0.05, 0), (0, 0.15, 0), 0.3, 0.6, robe, seg=12)
    for k in range(10):                     # yırtık etek
        a = 2 * pi * k / 10
        b.cone((cos(a) * 0.5, 0.25, sin(a) * 0.5), (cos(a) * 0.62, -0.15 - 0.1 * (k % 2), sin(a) * 0.62), 0.12, robe, seg=3)
    b.ellipsoid((0, sh_y - 0.05, 0), (0.42, 0.18, 0.28), robe, seg=10, rings=4, half=True)
    b.tube((0, sh_y + 0.02, -0.1), (0, sh_y + 0.45, -0.2), 0.36, 0.3, (30, 16, 44), seg=10, caps=False)   # başlık
    b.box((0, 1.2, 0.3), (0.1, 0.5, 0.02), (200, 120, 255), flags=EMIT)
    head = b.part((0, sh_y + 0.1, 0), lambda t, r: (-0.3 * r + 0.05 * sin(t * 1.2), 0.2 * sin(t * 0.6), 0))
    hy = sh_y + 0.32
    b.ellipsoid((0, hy, 0), (0.19, 0.21, 0.2), bone, seg=10, rings=6)
    b.box((0, hy - 0.19, 0.07), (0.2, 0.07, 0.13), bone)
    for s in (-1, 1):
        b.sphere((s * 0.07, hy + 0.01, 0.15), 0.05, (14, 10, 18), 6, 4)
    b.eyes(hy + 0.01, 0.19, 0.07, 0.025, (160, 120, 255))
    for i in range(7):                       # taç
        a = -1.2 + i * 0.4
        b.cone((sin(a) * 0.18, hy + 0.14, cos(a) * 0.16), (sin(a) * 0.2, hy + 0.38 - 0.08 * (i % 2), cos(a) * 0.18), 0.04, (230, 190, 70), seg=4)
    b.tube((0, hy + 0.12, 0), (0, hy + 0.17, 0), 0.2, 0.2, (230, 190, 70), seg=10, caps=False)
    b.sphere((0, hy + 0.2, 0.19), 0.04, (120, 255, 160), 5, 3, EMIT)
    for s in (-1, 1):
        sx = s * 0.42
        b.part((sx, sh_y, 0), _arm_anim(s, 2.2, 0.2))
        b.tube((sx, sh_y, 0), (sx + s * 0.1, sh_y - 0.55, 0.1), 0.1, 0.16, robe, seg=7)
        b.tube((sx + s * 0.1, sh_y - 0.55, 0.1), (sx + s * 0.11, sh_y - 0.72, 0.12), 0.03, 0.03, bone, seg=4)
        for f in (-1, 0, 1):
            b.tube((sx + s * 0.11, sh_y - 0.72, 0.12), (sx + s * 0.11 + f * 0.04, sh_y - 0.85, 0.16), 0.012, 0.008, bone, seg=3)
        if s > 0:
            _staff(b, (sx + s * 0.11, sh_y - 0.72, 0.12), orb=(150, 90, 255), wood=(40, 30, 40), length=2.0)
    return b.model(size=0.62, float_h=0.18, bob=0.08)


def chaos_lord():
    b = Builder()
    armor, dark, fire = (46, 30, 44), (26, 16, 26), (255, 80, 30)
    H = humanoid(b, armor, armor, dark, dark, h=1.15, bulk=1.55, head_r=0.24, arm_r=0.12, leg_r=0.14, eye=(255, 120, 30),
                 eye_r=0.04, sleeves=armor, hands=dark)
    hy, hr = H["head_y"], H["head_r"]
    b.use(H["head"])
    for s in (-1, 1):
        b.chain([(s * hr * 0.7, hy + hr * 0.6, 0), (s * hr * 1.8, hy + hr * 1.3, -0.1), (s * hr * 2.0, hy + hr * 2.6, 0.1)],
                [0.1, 0.07, 0.01], (30, 20, 26), seg=6)
    b.box((0, hy - hr * 0.3, hr * 0.85), (hr * 1.2, 0.05, 0.03), fire, flags=EMIT)
    b.use(H["body"])
    for x, y in ((-0.2, 1.4), (0.15, 1.2), (0.0, 1.65), (0.25, 1.55), (-0.15, 1.05)):
        b.box((x, y, 0.27), (0.03, 0.2, 0.02), fire, rot=(0, 0, x * 3), flags=EMIT)
    b.glow((0, 1.4, 0.32), (0, 0, 1), fire, 0.5)
    for s in (-1, 1):
        b.ellipsoid((s * 0.6, H["sh_y"] + 0.08, 0), (0.28, 0.18, 0.28), dark, seg=8, rings=4, half=True)
        for k in range(4):
            b.cone((s * (0.5 + k * 0.08), H["sh_y"] + 0.18, -0.1 + k * 0.07), (s * (0.6 + k * 0.12), H["sh_y"] + 0.6, -0.1 + k * 0.07), 0.05, (20, 12, 20), seg=4)
    for k in range(5):
        b.cone((0, 1.0 + k * 0.18, -0.25), (0, 1.1 + k * 0.18, -0.55), 0.07, (20, 12, 20), seg=4)
    cape = b.part((0, H["sh_y"], -0.2), lambda t, r: (0.1 * sin(t * 1.4) + 0.3 * r, 0, 0.04 * sin(t)))
    for k in range(6):
        xa, xb = -0.6 + k * 0.2, -0.6 + (k + 1) * 0.2
        b.poly([(xa, H["sh_y"], -0.25), (xb, H["sh_y"], -0.25), (xb * 1.3, 0.1 + 0.15 * (k % 2), -0.55), (xa * 1.3, 0.2, -0.55)], (90, 10, 20))
    for i, arm in enumerate(H["arms"]):
        b.use(arm)
        _sword(b, H["hands"][i], color=(255, 90, 40), length=1.4, guard=(30, 20, 30))
        hx, hy2, hz = H["hands"][i]
        b.glow((hx, hy2 + 0.25, hz + 0.75), (0, 0, 1), fire, 0.35)
    return b.model(size=0.66)


def armor_ghost():
    b = Builder()
    rust, dark = (150, 92, 52), (100, 60, 36)
    ghost = (120, 220, 230)
    b.tube((0, 1.0, 0), (0, 0.15, 0.0), 0.3, 0.02, ghost, seg=10, flags=EMIT)        # hayalet kuyruğu
    b.glow((0, 0.6, 0.2), (0, 0, 1), ghost, 0.6)
    b.ellipsoid((0, 1.3, 0), (0.36, 0.38, 0.24), rust, seg=12, rings=7, color_fn=lambda i, j: rust if j % 3 else dark)
    b.ellipsoid((0, 0.95, 0), (0.34, 0.12, 0.24), dark, seg=10, rings=3)
    for s in (-1, 1):
        b.ellipsoid((s * 0.45, 1.6, 0), (0.2, 0.14, 0.2), rust, seg=8, rings=4, half=True)
    head = b.part((0, 1.7, 0), lambda t, r: (-0.3 * r + 0.08 * sin(t * 1.5), 0.25 * sin(t * 0.8), 0.1 * sin(t * 1.1)))
    b.tube((0, 1.72, 0), (0, 2.12, 0), 0.2, 0.19, rust, seg=10)
    b.ellipsoid((0, 2.12, 0), (0.19, 0.12, 0.19), dark, seg=10, rings=4, half=True)
    b.box((0, 1.98, 0.19), (0.26, 0.05, 0.03), (20, 16, 14))
    b.eyes(1.98, 0.2, 0.07, 0.03, ghost)
    b.tube((0, 2.2, 0), (0, 2.42, -0.15), 0.03, 0.0, (140, 40, 40), seg=4)
    for s in (-1, 1):
        sx = s * 0.48
        b.part((sx, 1.6, 0), (lambda s: lambda t, r: (-1.0 - 0.2 * sin(t * 1.5 + s) - 0.8 * r, 0, s * 0.25, 0, 0.05 * sin(t * 2 + s), 0))(s))
        b.tube((sx, 1.55, 0), (sx + s * 0.08, 0.95, 0.05), 0.09, 0.07, rust, seg=6)
        b.box((sx + s * 0.09, 0.88, 0.07), (0.14, 0.14, 0.12), dark)
        if s > 0:
            _sword(b, (sx + s * 0.09, 0.88, 0.07), color=(170, 110, 70), length=1.1, guard=dark)
    return b.model(size=0.58, float_h=0.15, bob=0.1)


def chicken():
    b = Builder()
    white, yellow, red = (240, 236, 226), (240, 170, 40), (220, 40, 40)
    for s in (-1, 1):
        b.tube((s * 0.15, 0.55, 0), (s * 0.15, 0.05, 0.05), 0.035, 0.03, yellow, seg=5)
        for a in (-0.5, 0, 0.5):
            b.cone((s * 0.15, 0.03, 0.05), (s * 0.15 + sin(a) * 0.15, 0.0, 0.05 + cos(a) * 0.15), 0.025, yellow, seg=3)
    b.ellipsoid((0, 0.82, 0), (0.42, 0.38, 0.5), white, seg=12, rings=7)
    b.cone((0, 0.9, -0.4), (0, 1.25, -0.75), 0.22, white, seg=7)
    for s in (-1, 1):
        b.part((s * 0.38, 0.95, 0), (lambda s: lambda t, r: (0, 0, s * (0.25 * abs(sin(t * 7)) + 0.6 * r)))(s))
        b.ellipsoid((s * 0.46, 0.8, -0.05), (0.08, 0.26, 0.36), (225, 220, 210), seg=7, rings=5)
    head = b.part((0, 1.1, 0.3), lambda t, r: (-0.3 * r + 0.15 * sin(t * 3), 0.3 * sin(t * 1.3), 0))
    b.sphere((0, 1.3, 0.38), 0.24, white, 10, 6)
    b.cone((0, 1.27, 0.58), (0, 1.22, 0.85), 0.08, yellow, seg=5)
    b.ellipsoid((0, 1.12, 0.6), (0.04, 0.07, 0.04), red, seg=6, rings=3)
    for i in range(3):
        b.sphere((0, 1.55 + 0.02 * (i == 1), 0.28 + i * 0.1), 0.07, red, 6, 4)
    b.eyes(1.36, 0.56, 0.11, 0.04, (20, 20, 20), glow=False)
    for s in (-1, 1):
        b.box((s * 0.11, 1.44, 0.57), (0.13, 0.03, 0.03), (60, 30, 20), rot=(0, 0, s * 0.45))
    return b.model(size=0.36)


def rat():
    b = Builder()
    fur, pink = (120, 112, 108), (230, 160, 170)
    b.ellipsoid((0, 0.35, -0.1), (0.3, 0.28, 0.55), fur, seg=10, rings=6)
    for s in (-1, 1):
        for z in (0.2, -0.4):
            b.tube((s * 0.18, 0.25, z), (s * 0.2, 0.03, z + 0.05), 0.06, 0.04, fur, seg=5)
            b.ellipsoid((s * 0.2, 0.03, z + 0.1), (0.05, 0.03, 0.08), pink, seg=5, rings=3)
    tail = b.part((0, 0.3, -0.6), lambda t, r: (0, 0.4 * sin(t * 2.5), 0.1 * sin(t * 1.7)))
    b.chain([(0, 0.3, -0.6), (0.1, 0.2, -0.95), (0.3, 0.25, -1.25), (0.5, 0.45, -1.4)], [0.05, 0.035, 0.025, 0.01], pink, seg=5)
    head = b.part((0, 0.45, 0.35), lambda t, r: (-0.25 * r + 0.06 * sin(t * 6), 0.2 * sin(t * 1.2), 0))
    b.ellipsoid((0, 0.47, 0.45), (0.2, 0.18, 0.26), fur, seg=9, rings=5)
    b.cone((0, 0.44, 0.6), (0, 0.4, 0.9), 0.12, fur, seg=7)
    b.sphere((0, 0.4, 0.9), 0.035, pink, 5, 3)
    for s in (-1, 1):
        b.ellipsoid((s * 0.15, 0.68, 0.38), (0.11, 0.12, 0.03), pink, seg=8, rings=4)
        for k in (-1, 1):
            b.tube((s * 0.04, 0.41, 0.85), (s * 0.3, 0.42 + k * 0.05, 0.8), 0.004, 0.002, (40, 36, 34), seg=3, caps=False)
    b.eyes(0.53, 0.63, 0.1, 0.035, (255, 40, 40))
    b.box((0, 0.33, 0.83), (0.06, 0.06, 0.02), (245, 240, 220))
    return b.model(size=0.3)


def mushroom():
    b = Builder()
    stem, cap = (232, 220, 196), (200, 40, 36)
    b.tube((0, 0.0, 0), (0, 0.8, 0), 0.3, 0.24, stem, seg=10)
    b.ellipsoid((0, 0.06, 0), (0.33, 0.06, 0.33), stem, seg=10, rings=2)
    top = b.part((0, 0.8, 0), lambda t, r: (0.05 * sin(t * 1.4) - 0.15 * r, 0, 0.06 * sin(t * 1.1)))
    b.ellipsoid((0, 0.78, 0), (0.62, 0.48, 0.62), cap, seg=14, rings=6, half=True)
    for x, y, z, r in ((0.0, 1.25, 0.0, 0.09), (0.3, 1.08, 0.25, 0.08), (-0.3, 1.1, 0.2, 0.07), (0.1, 1.0, -0.42, 0.08),
                       (-0.4, 0.95, -0.2, 0.07), (0.45, 0.9, -0.15, 0.06), (0.05, 0.98, 0.45, 0.07)):
        b.ellipsoid((x, y, z), (r, r * 0.5, r), (250, 246, 236), seg=6, rings=3)
    b.use(b.parts[0])
    b.eyes(0.55, 0.27, 0.1, 0.05, (30, 20, 20), glow=False)
    for s in (-1, 1):
        b.box((s * 0.1, 0.66, 0.27), (0.14, 0.03, 0.03), (60, 30, 20), rot=(0, 0, s * 0.5))
    b.box((0, 0.38, 0.28), (0.14, 0.04, 0.02), (90, 30, 30))
    for s in (-1, 1):
        b.part((s * 0.25, 0.45, 0), _arm_anim(s, 1.8, 0.3))
        b.tube((s * 0.25, 0.45, 0), (s * 0.42, 0.22, 0.08), 0.04, 0.035, stem, seg=5)
        b.sphere((s * 0.43, 0.2, 0.09), 0.05, stem, 5, 3)
    return b.model(size=0.36)


def snail():
    b = Builder()
    slime, shell = (140, 190, 110), (170, 110, 60)
    b.ellipsoid((0, 0.14, 0.1), (0.2, 0.14, 0.65), slime, seg=10, rings=5)
    b.ellipsoid((0, 0.04, 0.1), (0.24, 0.04, 0.72), (160, 210, 130), seg=10, rings=2, flags=0)
    head = b.part((0, 0.2, 0.55), lambda t, r: (-0.2 * r + 0.08 * sin(t * 1.5), 0.25 * sin(t * 0.8), 0))
    b.sphere((0, 0.27, 0.7), 0.15, slime, 9, 5)
    for s in (-1, 1):
        tip = (s * 0.12, 0.65 + 0.03 * s, 0.78)
        b.tube((s * 0.06, 0.35, 0.72), tip, 0.03, 0.02, slime, seg=5)
        b.sphere(tip, 0.055, (250, 250, 240), 6, 4)
        b.sphere((tip[0], tip[1], tip[2] + 0.045), 0.025, (20, 20, 20), 5, 3)
    b.box((0, 0.22, 0.84), (0.1, 0.02, 0.02), (60, 90, 50))
    b.use(b.parts[0])
    for i in range(4):                       # sarmal kabuk
        r = 0.42 - i * 0.09
        a = i * 1.6
        col = tuple(min(255, c + i * 18) for c in shell)
        b.ellipsoid((sin(a) * 0.04 + i * 0.03, 0.5 - i * 0.02 + cos(a) * 0.05, -0.15 + i * 0.05 + cos(a) * 0.04), (0.22 - i * 0.03, r, r),
                    col, seg=10, rings=6, color_fn=(lambda col: lambda k, j: col if k % 2 else tuple(int(c * 0.72) for c in col))(col))
    return b.model(size=0.32)


def bats():
    b = Builder()
    fur, wing = (60, 44, 56), (44, 30, 42)
    for n in range(6):
        ph = n * 1.05
        rad = 0.55 + 0.25 * (n % 2)
        hgt = 0.9 + 0.35 * ((n * 37) % 5) / 4
        orbit = (lambda ph, rad, hgt: lambda t: (sin(t * 1.3 + ph) * rad, hgt + 0.15 * sin(t * 2.3 + ph * 2), cos(t * 1.3 + ph) * rad * 0.5))(ph, rad, hgt)

        def body_anim(t, r, orbit=orbit):
            x, y, z = orbit(t)
            return (0, 0, 0, x, y, z)
        b.part((0, 0, 0), body_anim)
        b.ellipsoid((0, 0, 0), (0.09, 0.11, 0.09), fur, seg=7, rings=4)
        b.sphere((0, 0.13, 0.03), 0.075, fur, 7, 4)
        for s in (-1, 1):
            b.cone((s * 0.04, 0.17, 0.02), (s * 0.07, 0.3, 0.0), 0.03, fur, seg=3)
        b.eyes(0.15, 0.09, 0.03, 0.016, (255, 60, 40))
        for s in (-1, 1):
            def wing_anim(t, r, orbit=orbit, s=s, ph=ph):
                x, y, z = orbit(t)
                return (0, 0, s * 0.9 * sin(t * 14 + ph), x, y, z)
            b.part((s * 0.06, 0.03, 0), wing_anim)
            b.poly([(s * 0.06, 0.08, 0), (s * 0.3, 0.12, 0), (s * 0.42, -0.02, 0), (s * 0.28, -0.04, 0), (s * 0.18, -0.1, 0), (s * 0.06, -0.06, 0)], wing)
    m = b.model(size=0.55)
    m.height = 2.0
    m.width = 2.0
    return m


def cookie():
    b = Builder()
    dough, chip = (196, 140, 76), (66, 40, 24)
    body = b.part((0, 0.75, 0), lambda t, r: (0.05 * sin(t * 2), 0, 0.12 * sin(t * 1.6) - 0.1 * r))
    b.tube((0, 0.75, -0.08), (0, 0.75, 0.08), 0.55, 0.55, dough, seg=16)
    b.tube((0, 0.75, 0.08), (0, 0.75, 0.1), 0.53, 0.5, (210, 156, 90), seg=16)
    for x, y in ((-0.3, 0.95), (0.28, 1.0), (0.35, 0.55), (-0.25, 0.45), (0.0, 0.3), (0.05, 1.15), (-0.4, 0.75)):
        b.ellipsoid((x, y, 0.1), (0.06, 0.05, 0.03), chip, seg=6, rings=3)
    b.eyes(0.85, 0.12, 0.14, 0.05, (250, 250, 245), glow=False)
    for s in (-1, 1):
        b.sphere((s * 0.14, 0.84, 0.16), 0.025, (20, 14, 10), 5, 3)
        b.box((s * 0.15, 0.97, 0.14), (0.16, 0.035, 0.03), chip, rot=(0, 0, s * 0.5))
    b.ellipsoid((0, 0.58, 0.11), (0.14, 0.05, 0.02), (110, 30, 30), seg=8, rings=3)
    b.use(b.parts[0])
    for s in (-1, 1):
        b.tube((s * 0.2, 0.3, 0), (s * 0.24, 0.04, 0.02), 0.04, 0.035, (180, 120, 60), seg=5)
        b.ellipsoid((s * 0.24, 0.03, 0.07), (0.07, 0.04, 0.1), (240, 240, 245), seg=6, rings=3)
        b.part((s * 0.5, 0.8, 0), _arm_anim(s, 1.8, 0.4, 0.5))
        b.tube((s * 0.5, 0.8, 0), (s * 0.75, 0.5, 0.1), 0.04, 0.035, (180, 120, 60), seg=5)
        b.sphere((s * 0.77, 0.48, 0.11), 0.06, (240, 240, 245), 6, 3)
    return b.model(size=0.42)


def hedgehog():
    b = Builder()
    spines, face = (92, 66, 46), (200, 160, 120)
    b.ellipsoid((0, 0.32, 0), (0.42, 0.32, 0.5), (150, 110, 80), seg=10, rings=6)
    import random as _r
    rng = _r.Random(7)
    for _ in range(46):
        th, ph = rng.uniform(0, 2 * pi), rng.uniform(0.15, 1.35)
        d = (sin(ph) * cos(th), cos(ph), sin(ph) * sin(th) - 0.25)
        d = _norm(d)
        if d[2] > 0.55:
            continue
        base = (d[0] * 0.38, 0.32 + d[1] * 0.28, d[2] * 0.45)
        b.cone(base, _add(base, _mul(d, 0.32)), 0.05, spines, seg=3)
    head = b.part((0, 0.3, 0.4), lambda t, r: (-0.2 * r + 0.08 * sin(t * 4), 0.2 * sin(t * 1.4), 0))
    b.ellipsoid((0, 0.28, 0.5), (0.2, 0.17, 0.2), face, seg=8, rings=5)
    b.cone((0, 0.25, 0.62), (0, 0.2, 0.85), 0.1, face, seg=6)
    b.sphere((0, 0.2, 0.86), 0.04, (20, 16, 14), 5, 3)
    b.eyes(0.35, 0.66, 0.09, 0.03, (255, 40, 30))
    for x, y in ((-0.06, 0.12), (0.05, 0.1), (0.0, 0.14)):
        b.sphere((x, y, 0.74), 0.035, (250, 250, 250), 5, 3)   # köpük
    for s in (-1, 1):
        for z in (0.25, -0.25):
            b.tube((s * 0.22, 0.15, z), (s * 0.24, 0.02, z + 0.04), 0.045, 0.035, face, seg=4)
    return b.model(size=0.3)


def owl():
    b = Builder()
    brown, light = (120, 86, 56), (200, 170, 130)
    b.ellipsoid((0, 0.8, 0), (0.42, 0.55, 0.38), brown, seg=12, rings=7)
    b.ellipsoid((0, 0.72, 0.18), (0.3, 0.4, 0.22), light, seg=10, rings=6, color_fn=lambda i, j: light if (i + j) % 3 else (180, 150, 110))
    for s in (-1, 1):
        b.tube((s * 0.15, 0.3, 0.05), (s * 0.15, 0.05, 0.1), 0.04, 0.03, (220, 180, 60), seg=4)
        for a in (-0.4, 0, 0.4):
            b.cone((s * 0.15, 0.04, 0.1), (s * 0.15 + sin(a) * 0.1, 0.0, 0.1 + cos(a) * 0.12), 0.02, (40, 30, 20), seg=3)
    head = b.part((0, 1.25, 0), lambda t, r: (-0.2 * r, 0.6 * sin(t * 0.7) if r < 0.2 else 0, 0.05 * sin(t)))
    b.ellipsoid((0, 1.45, 0), (0.4, 0.33, 0.33), brown, seg=12, rings=6)
    for s in (-1, 1):
        b.ellipsoid((s * 0.16, 1.46, 0.25), (0.15, 0.15, 0.06), light, seg=10, rings=4)
        b.sphere((s * 0.16, 1.46, 0.3), 0.08, (255, 210, 40), 8, 5, EMIT)
        b.sphere((s * 0.16, 1.46, 0.37), 0.04, (14, 10, 8), 6, 4)
        b.glow((s * 0.16, 1.46, 0.38), (0, 0, 1), (255, 210, 40), 0.25)
        b.cone((s * 0.25, 1.68, 0), (s * 0.35, 1.95, -0.05), 0.08, brown, seg=4)
    b.cone((0, 1.38, 0.3), (0, 1.25, 0.42), 0.05, (200, 160, 60), seg=4)
    for s in (-1, 1):
        b.part((s * 0.38, 1.1, 0), (lambda s: lambda t, r: (0, 0, s * (0.08 * sin(t * 2) + 1.2 * r)))(s))
        b.ellipsoid((s * 0.42, 0.78, -0.02), (0.09, 0.42, 0.3), (100, 70, 46), seg=8, rings=5)
    return b.model(size=0.42)


def generic(color=(120, 80, 90)):
    b = Builder()
    b.ellipsoid((0, 0.6, 0), (0.6, 0.6, 0.55), color, seg=12, rings=8)
    b.eyes(0.8, 0.5, 0.18, 0.08, (255, 60, 40))
    for s in (-1, 1):
        b.cone((s * 0.35, 1.05, 0), (s * 0.6, 1.5, -0.1), 0.1, (230, 220, 200), seg=5)
    return b.model(size=0.4)


RECIPES = {
    "Huysuz Tavuk": chicken,
    "Bodrum Faresi": rat,
    "Hırçın Mantar": mushroom,
    "Sümüklü Salyangoz": snail,
    "Kemik Torbası": bag_of_bones,
    "Kör Yarasa Sürüsü": bats,
    "Zombi Postacı": zombie_mailman,
    "Kızgın Kurabiye": cookie,
    "Kuduz Kirpi": hedgehog,
    "Paslı Zırh Hayaleti": armor_ghost,
    "Gece Baykuşu": owl,
    "Vergi Memuru Goblin": goblin,
    "Çamur Golemi": mud_golem,
    "Mumya Teyze": mummy,
    "Bataklık Cadısı": swamp_witch,
    "Dev Örümcek": lambda: spider(),
    "Uyuyan Ejder Yavrusu": lambda: dragon(0.62, skin=(70, 140, 90), belly=(200, 210, 140), wing=(50, 110, 70), sleeping=True),
    "Hortlak Korsan": ghoul_pirate,
    "Lanetli Şövalye": cursed_knight,
    "Taş Trol": stone_troll,
    "Ork Savaş Reisi": orc_warlord,
    "Vampir Kont": vampire,
    "Kristal Örümcek Kraliçe": lambda: spider(body=(60, 50, 90), legs=(50, 40, 80), eye=(120, 240, 255), crystals=(140, 230, 255), crown=True, big=1.2),
    "Kükreyen Minotor": minotaur,
    "Gölge Lich": lich,
    "Kadim Kızıl Ejder": lambda: dragon(1.0),
    "Kaos Lordu": chaos_lord,
}

_cache = {}


def build(name, fallback=True):
    """Kart adından modeli döndürür (önbellekli). Canavarlar burada ve monsters3d.py'de, ırk, sınıf, lanet ve diğer kapı
    kartları cards3d.py'de. Tanınmayan kartta fallback=True ise genel bir yaratık, değilse None."""
    m = _cache.get(name)
    if m is None:
        from .cards3d import RECIPES as MORE
        from .monsters3d import RECIPES as MONSTERS
        recipe = RECIPES.get(name) or MONSTERS.get(name) or MORE.get(name) or (generic if fallback else None)
        if recipe is None:
            return None
        m = _cache[name] = recipe()
    return m
