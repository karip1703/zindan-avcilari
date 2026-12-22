"""Uygulamanın kalbi: pencere, saniyede 60 kare çizen ana döngü, zamanlayıcılar ve iletişim pencereleri.

Pygame'de her şey tek bir döngüde olur: olayları (fare, klavye) oku → zamanlayıcıları çalıştır →
ekrandaki her şeyi güncelle → çiz → göster. Bu döngü saniyede 60 kez döner.

İletişim pencereleri (soru, seçim, bekleme salonu ...) ``modal()`` ile açılır ve kapanana kadar beklenir:
modal() kendi içinde aynı döngüyü çalıştırır. Bu sırada arkadaki ekran çizilmeye, zamanlayıcılar
(ağ mesajları, animasyonlar) çalışmaya devam eder; sadece fare ve klavye en üstteki pencereye gider.
"""

import itertools
import os
import sys
import time
import warnings

import pygame

from . import assets, draw
from . import theme as th

FPS = 60
app = None          # çalışan uygulama (tek örnek)


class View:
    """Ekranın tamamını kaplayan görünüm (ana menü, oyun masası)."""

    size = (1280, 800)
    resizable = False
    min_size = None
    title = ""

    def handle(self, e):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass

    def closed(self):
        """Görünüm kapatılırken çağrılır (zamanlayıcıları durdurmak için)."""

    def request_quit(self):
        """Pencerenin kapatma düğmesi: True dönerse uygulama kapanır."""
        return True


class Modal:
    """İletişim penceresi temeli. result ile kapanır (finish) ya da vazgeçilir (cancel → None)."""

    dim = True          # arkadaki ekran karartılsın mı

    def __init__(self):
        self.done = False
        self.result = None

    def finish(self, result):
        self.done = True
        self.result = result

    def cancel(self):
        self.finish(None)

    def handle(self, e):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass


class App:
    def __init__(self):
        global app
        app = self
        if sys.platform == "win32":
            try:   # "python main.py" ile çalışınca görev çubuğunda Python'un simgesi görünmesin
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ZindanAvcilari.Python")
            except (ImportError, AttributeError, OSError):
                pass
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.init()
        pygame.key.set_repeat(400, 35)
        icon = assets.icon()
        if icon is not None:
            pygame.display.set_icon(icon)
        self.screen = None
        self.window = None
        self.clock = pygame.time.Clock()
        self.view = None
        self.modals = []
        self.running = True
        self.quit_requested = False
        self.now = 0.0                  # saniye (animasyonlar için)
        self._timers = {}
        self._ids = itertools.count(1)
        self.hand_cursor = False        # bu karede fare tıklanabilir bir şeyin üstünde mi
        self._cursor_hand = None
        self.tooltip = None             # (anahtar, metin, alan) — fare bir kartın üstünde beklerse
        self._tip_key = None
        self._tip_since = 0.0
        self.mouse = (0, 0)
        self.focus = None               # klavyeden yazı alan kutu

    # ------------------------------------------------------------ pencere

    def set_view(self, view):
        """Ekranı değiştirir. Açık iletişim pencereleri kapanır."""
        for m in list(self.modals):
            m.cancel()
        if self.view is not None:
            self.view.closed()
        self.focus = None
        self.view = view
        self._open_window(view.size, view.resizable, view.min_size)
        pygame.display.set_caption(view.title)

    def _open_window(self, size, resizable, min_size):
        info = pygame.display.Info()
        if self.window is None and info.current_w > 0:
            size = (min(size[0], info.current_w - 40), min(size[1], info.current_h - 80))
        flags = pygame.RESIZABLE if resizable else 0
        if self.screen is None or self.screen.get_size() != tuple(size) or bool(self.screen.get_flags() & pygame.RESIZABLE) != resizable:
            self.screen = pygame.display.set_mode(size, flags)
        try:
            with warnings.catch_warnings():   # bu pygame-ce sürümünde pencereye başka erişim yolu yok
                warnings.simplefilter("ignore", DeprecationWarning)
                self.window = pygame.Window.from_display_module()
            self.window.resizable = resizable
            if min_size:
                self.window.minimum_size = min_size
            else:
                self.window.minimum_size = (1, 1)
            if os.environ.get("SDL_VIDEODRIVER") != "dummy":
                self.window.position = pygame.WINDOWPOS_CENTERED
        except (AttributeError, pygame.error):
            self.window = None

    def set_title(self, title):
        pygame.display.set_caption(title)

    @property
    def size(self):
        return self.screen.get_size()

    # ------------------------------------------------------------ zamanlayıcılar

    def after(self, ms, fn):
        """fn'yi ms milisaniye sonra bir kez çalıştırır; iptal için kimlik döndürür."""
        tid = next(self._ids)
        self._timers[tid] = (time.monotonic() + ms / 1000, fn)
        return tid

    def cancel(self, tid):
        if tid is not None:
            self._timers.pop(tid, None)

    def _run_timers(self):
        now = time.monotonic()
        due = sorted(((t, tid, fn) for tid, (t, fn) in self._timers.items() if t <= now), key=lambda x: x[0])
        for _, tid, fn in due:
            if self._timers.pop(tid, None) is not None:
                fn()

    # ------------------------------------------------------------ iletişim pencereleri

    def modal(self, m):
        """İletişim penceresini açar ve kapanana kadar bekler; sonucunu döndürür."""
        self.modals.append(m)
        self.focus = None
        try:
            while not m.done and self.running:
                self._frame()
        finally:
            if m in self.modals:
                self.modals.remove(m)
            self.focus = None
        return m.result

    # ------------------------------------------------------------ döngü

    def run(self):
        while self.running:
            self._frame()
            if self.quit_requested and not self.modals:
                self.quit_requested = False
                if self.view is None or self.view.request_quit():
                    self.running = False
        if self.view is not None:
            self.view.closed()
        pygame.quit()

    def _frame(self):
        dt = min(0.1, self.clock.tick(FPS) / 1000)
        self.now += dt
        self.hand_cursor = False
        target = self.modals[-1] if self.modals else self.view
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                if self.modals:
                    for m in list(self.modals):
                        m.cancel()
                self.quit_requested = True
                continue
            if e.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED):
                self.screen = pygame.display.get_surface()
                continue
            if e.type == pygame.MOUSEMOTION:
                self.mouse = e.pos
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEWHEEL, pygame.KEYDOWN):
                self.tooltip = None
                self._tip_key = None
            if target is not None:
                target.handle(e)
        self._run_timers()
        if self.view is not None:
            self.view.update(dt)
        for m in list(self.modals):
            m.update(dt)
        self._draw()

    def _draw(self):
        surf = self.screen
        surf.fill(th.STONE_DARK)
        if self.view is not None:
            self.view.draw(surf)
        for m in self.modals:
            if m.dim:
                shade = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                shade.fill((0, 0, 0, 120))
                surf.blit(shade, (0, 0))
            m.draw(surf)
        self._draw_tooltip(surf)
        want = self.hand_cursor
        if want != self._cursor_hand:
            self._cursor_hand = want
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if want else pygame.SYSTEM_CURSOR_ARROW)
            except pygame.error:
                pass
        pygame.display.flip()

    # ------------------------------------------------------------ ipucu balonu

    def show_tooltip(self, key, text_func, rect):
        """Bu karede fare bir şeyin üstündeyse çağrılır; 0,45 sn bekleyince balon açılır."""
        if key != self._tip_key:
            self._tip_key = key
            self._tip_since = self.now
            self.tooltip = None
        elif self.tooltip is None and self.now - self._tip_since > 0.45:
            self.tooltip = (key, text_func(), pygame.Rect(rect))
        elif self.tooltip is not None:
            self.tooltip = (key, self.tooltip[1], pygame.Rect(rect))
        self._tip_seen = True

    def _draw_tooltip(self, surf):
        if not getattr(self, "_tip_seen", False):
            self._tip_key = None
            self.tooltip = None
        self._tip_seen = False
        if self.tooltip is None:
            return
        _, text, anchor = self.tooltip
        f = th.body(13)
        lines = th.wrap(text, f, 330)
        w = max(f.measure(s) for s in lines) + 20
        h = len(lines) * f.height + 14
        sw, sh = surf.get_size()
        x = anchor.right + 6
        if x + w > sw - 4:
            x = anchor.left - w - 6
        y = max(4, min(anchor.top, sh - h - 4))
        surf.blit(draw.soft_shadow(w, h, 6, 6, 120), (x - 6, y - 4))
        draw.rrect(surf, th.PARCHMENT_LIGHT, (x, y, w, h), 6)
        draw.rrect(surf, th.GOLD_DARK, (x, y, w, h), 6, 1)
        draw.text_lines(surf, lines, f, th.INK, x + 10, y + 7)


def clipboard_set(text):
    try:
        pygame.scrap.put_text(text)
        return True
    except (pygame.error, AttributeError):
        pass
    try:
        import subprocess
        subprocess.run(["clip"], input=text.encode("utf-16-le"), check=False, creationflags=0x08000000)
        return True
    except OSError:
        return False


def clipboard_get():
    try:
        return pygame.scrap.get_text() or ""
    except (pygame.error, AttributeError):
        return ""
