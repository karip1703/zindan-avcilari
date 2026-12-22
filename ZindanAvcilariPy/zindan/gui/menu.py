"""Ana menü: ad, oda kur, odaya katıl, tek bilgisayar, kurallar, dil, güncelleme ve çıkış."""

import math
import queue
import random
import threading

import pygame

from .. import lang, prefs, updater
from ..lang import T, pick
from ..net.room import CODE_CHARS, NetSession, new_code
from . import assets, core, dialogs, draw
from . import theme as th
from .widgets import Button, NumberBox, TextInput, dispatch

MENU_W, MENU_H = 780, 560


class Torch:
    """Duvardaki meşalenin titreyen alevi, çevresine yaydığı ışık ve yükselen kıvılcımlar."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.t = random.random() * 10
        self.sparks = []

    def update(self, dt):
        self.t += dt * 4.4
        if random.random() < dt * 9:
            self.sparks.append([self.x + random.uniform(-6, 6), self.y - 26, random.uniform(-8, 8), 1.0])
        alive = []
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] -= 22 * dt
            s[3] -= dt * 0.8
            if s[3] > 0:
                alive.append(s)
        self.sparks = alive

    def draw(self, surf):
        x, y, t = self.x, self.y, self.t
        flick = math.sin(t * 2.3) * 0.5 + math.sin(t * 3.7 + 1) * 0.35 + random.uniform(-0.15, 0.15)
        # duvara vuran ışık
        g = draw.glow(110, th.TORCH, round(0.20 + 0.03 * flick, 2))
        surf.blit(g, (x - 110, y - 128))
        # üç katlı alev
        for scale, color in ((1.0, (184, 52, 14)), (0.72, (240, 122, 28)), (0.42, (255, 216, 106))):
            h = (34 + flick * 6) * scale
            w = 11 * scale + 1
            lean = math.sin(t * 1.7) * 3 * scale
            pts = _smooth([(x - w, y), (x - w * 0.9, y - h * 0.45), (x + lean - w * 0.3, y - h * 0.8), (x + lean, y - h),
                           (x + lean + w * 0.35, y - h * 0.75), (x + w * 0.9, y - h * 0.4), (x + w, y), (x, y + 4 * scale)])
            pygame.draw.polygon(surf, color, pts)
        for sx, sy, _, life in self.sparks:
            c = th.mix((58, 34, 12), (255, 192, 74), life)
            pygame.draw.circle(surf, c, (int(sx), int(sy)), 1 if life < 0.5 else 2)


def _smooth(pts, steps=4):
    """Köşeli çokgeni yumuşatır (Chaikin yöntemi)."""
    for _ in range(2):
        out = []
        n = len(pts)
        for i in range(n):
            (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
            out += [(x1 * 0.75 + x2 * 0.25, y1 * 0.75 + y2 * 0.25), (x1 * 0.25 + x2 * 0.75, y1 * 0.25 + y2 * 0.75)]
        pts = out
    return pts


class StartView(core.View):
    size = (MENU_W, MENU_H)
    resizable = False

    def __init__(self):
        self.title = T("Zindan Avcıları — Ana Menü", "Dungeon Hunters — Main Menu")
        app = core.app
        self.bg = assets.image("menu-arka-plan")
        self.widgets = []
        add = self.widgets.append

        self.name = TextInput(prefs.data.get("name") or T("Oyuncu 1", "Player 1"), (372, 144, 200, 30), th.body(15),
                              max_len=20, on_enter=self.host_room)
        add(self.name)
        self.seats = NumberBox(4, 3, 6, (195, 276, 110, 30))
        add(self.seats)
        add(Button(T("⚔ Oda Kur", "⚔ Host Room"), th.ACCENT_GOLD, self.host_room, (72, 362, 286, 58), th.serif(19, True)))

        def code_filter(s):
            return "".join(ch for ch in s.upper() if ch.isalnum())[:6]
        self.code = TextInput("", (515, 274, 150, 36), th.mono(22), max_len=6, filter=code_filter, on_enter=self.join_room,
                              style="glow", align="center")
        add(self.code)
        add(Button(T("🚪 Katıl", "🚪 Join"), th.ACCENT_TURN, self.join_room, (422, 362, 286, 58), th.serif(19, True)))

        for i, (text, accent, cmd) in enumerate((
                (T("📜 Nasıl Oynanır?", "📜 How to Play"), th.ACCENT_TURN, dialogs.show_rules),
                (T("🖥 Tek Bilgisayar", "🖥 Single PC"), th.ACCENT_PLAY, self.local_game),
                (T("✕ Çıkış", "✕ Exit"), th.ACCENT_DANGER, self.exit))):
            add(Button(text, accent, cmd, (MENU_W // 2 - 264 + i * 180, 466, 168, 40)))
        add(Button("🌐 English" if not lang.is_en() else "🌐 Türkçe", th.ACCENT_MAGIC, self.switch_language,
                   (676, 522, 94, 28), th.body(12)))
        self.b_update = Button(T("⟳ Güncelle", "⟳ Update"), th.ACCENT_MAGIC, self.update_game, (568, 522, 100, 28), th.body(12))
        add(self.b_update)
        self.version_text = T(f"Sürüm {updater.CURRENT_TEXT} · Online oyun için internet bağlantısı yeterli.",
                              f"Version {updater.CURRENT_TEXT} · An internet connection is all you need to play online.")
        self.version_color = th.TEXT_DIM
        self.torches = [Torch(48, 112), Torch(732, 112)]
        if not hasattr(app, "latest"):
            app.latest = None          # en son sürüm bilgisi (False = kontrol edilemedi)
            app.update_queue = None
        self._check_for_update()

    # ------------------------------------------------------------ döngü

    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_TAB:
            (self.code if core.app.focus is self.name else self.name).focus()
            return
        dispatch(self.widgets, e)

    def update(self, dt):
        for w in self.widgets:
            w.update(dt)
        for t in self.torches:
            t.update(dt)
        self._poll_update()

    def draw(self, surf):
        if self.bg is not None:
            surf.blit(self.bg, (0, 0))
        for t in self.torches:
            t.draw(surf)
        draw.title_text(surf, MENU_W // 2, 61, T("ZİNDAN AVCILARI", "DUNGEON HUNTERS"), th.serif(38, True))
        draw.blit_text(surf, T("Kapıları tekmele, canavarları yen, bitiş seviyesine ilk sen ulaş!",
                               "Kick doors, slay monsters, reach the winning level first!"),
                       th.serif(15, italic=True), th.TEXT_DIM, (MENU_W // 2, 111), "center", shadow=(0, 0, 0))
        draw.blit_text(surf, T("Kahramanının adı:", "Your hero's name:"), th.serif(15, True), th.GOLD, (362, 159), "midright", shadow=(0, 0, 0))

        self._group(surf, 50, 192, T("⚔ ODA KUR", "⚔ HOST A ROOM"))
        self._para(surf, 72, 232, T("Yeni bir oda aç, kodu arkadaşlarına gönder.", "Open a new room and send the code to your friends."), 13)
        draw.blit_text(surf, T("Oyuncu sayısı:", "Players:"), th.serif(14, True), th.TEXT, (72, 291), "midleft")
        self._para(surf, 72, 322, T("Boş kalan koltuklara bilgisayar oturur.", "The computer takes any empty seats."), 12)

        self._group(surf, 400, 192, T("🚪 ODAYA KATIL", "🚪 JOIN A ROOM"))
        self._para(surf, 422, 232, T("Arkadaşının verdiği 6 harfli oda kodunu yaz.", "Type the 6-letter room code your friend gave you."), 13)
        draw.blit_text(surf, T("Oda kodu:", "Room code:"), th.serif(14, True), th.TEXT, (422, 291), "midleft")
        self._para(surf, 422, 322, T("Odayı kuran oyunu başlatınca masaya oturursun.", "You'll sit at the table when the host starts the game."), 12)

        draw.blit_text(surf, self.version_text, th.body(11), self.version_color, (16, 536), "midleft", shadow=(0, 0, 0))
        for w in self.widgets:
            w.draw(surf)

    def _para(self, surf, x, y, text, size):
        draw.text_lines(surf, th.wrap(text, th.body(size), 286), th.body(size), th.TEXT_DIM, x, y)

    def _group(self, surf, x, y, title):
        """Pirinç çerçeveli grup kutusu."""
        w, h = 330, 250
        surf.blit(draw.soft_shadow(w, h, 10, 10, 170), (x - 8, y - 4))
        draw.rrect(surf, (*th.GROUP_BG, 235), (x, y, w, h), 10)
        draw.rrect(surf, th.GOLD_DARK, (x, y, w, h), 10, 2)
        draw.rrect(surf, th.darken(th.GOLD_DARK, 0.45), (x + 5, y + 5, w - 10, h - 10), 7, 1)
        for cx, cy in ((x + 9, y + 9), (x + w - 9, y + 9), (x + 9, y + h - 9), (x + w - 9, y + h - 9)):
            pygame.draw.circle(surf, th.GOLD, (cx, cy), 3)
        draw.blit_text(surf, title, th.serif(17, True), th.GOLD_BRIGHT, (x + w // 2, y + 20), "center", shadow=(0, 0, 0))
        draw.divider(surf, x + 30, x + w - 30, y + 36, diamond_at=(w - 60) / 2)

    # ------------------------------------------------------------ güncelleme

    def _check_for_update(self):
        """Açılışta arka planda yeni sürüm var mı bakar (uygulama başına bir kez); varsa düğme parlar."""
        app = core.app
        if app.latest is not None:
            self._show_latest(app.latest)
            return
        if app.update_queue is None:
            app.update_queue = queue.Queue()

            def work():
                try:
                    app.update_queue.put(updater.get_latest())
                except Exception:   # noqa: BLE001 — internet yoksa sessizce geç
                    app.update_queue.put(False)
            threading.Thread(target=work, daemon=True).start()

    def _poll_update(self):
        app = core.app
        if app.latest is not None or app.update_queue is None:
            return
        try:
            r = app.update_queue.get_nowait()
        except queue.Empty:
            return
        app.latest = r
        self._show_latest(r)

    def _show_latest(self, r):
        if r and r.is_newer:
            self.b_update.pulse = True
            self.b_update.accent = th.TORCH
            self.b_update.text = T("⟳ Güncelle ✦", "⟳ Update ✦")
            self.version_color = th.GOLD_BRIGHT
            self.version_text = T(f"Sürüm {updater.CURRENT_TEXT} · Yeni sürüm hazır: {r.tag} — 'Güncelle' düğmesine bas.",
                                  f"Version {updater.CURRENT_TEXT} · New version available: {r.tag} — press 'Update'.")

    def update_game(self):
        ok, r = dialogs.ProgressDialog(T("Güncelleme", "Update"), T("Yeni sürüm kontrol ediliyor...", "Checking for a new version..."),
                                       lambda progress: updater.get_latest()).run() or (False, None)
        if not ok:
            if r is not None:
                dialogs.message(T("Güncelleme kontrol edilemedi:\n", "Couldn't check for updates:\n") + pick(str(r)),
                                T("Güncelleme Başarısız", "Update Failed"), dialogs.ERROR)
            return
        core.app.latest = r
        self._show_latest(r)
        if not r.is_newer:
            dialogs.message(T(f"En güncel sürümü kullanıyorsun ({updater.CURRENT_TEXT}).",
                              f"You're using the latest version ({updater.CURRENT_TEXT})."), T("Güncelleme", "Update"))
            return
        if not updater.is_frozen():
            dialogs.message(T(f"Yeni sürüm hazır: {r.tag}\nŞu anki sürüm: {updater.CURRENT_TEXT}\n\nOyunu kaynak koddan (python main.py) çalıştırıyorsun; "
                              "güncellemek için proje klasöründe 'git pull' yap ya da Releases sayfasından exe'yi indir.",
                              f"New version available: {r.tag}\nCurrent version: {updater.CURRENT_TEXT}\n\nYou're running the game from source (python main.py); "
                              "to update, run 'git pull' in the project folder or download the exe from the Releases page."),
                            T("Güncelleme Var", "Update Available"))
            return
        if not dialogs.ask(T(f"Yeni sürüm hazır: {r.tag}\nŞu anki sürüm: {updater.CURRENT_TEXT}\n\nİndirilip program yeniden başlatılsın mı?",
                             f"New version available: {r.tag}\nCurrent version: {updater.CURRENT_TEXT}\n\nDownload it and restart the game?"),
                           T("Güncelleme Var", "Update Available"), dialogs.QUESTION, T("Güncelle", "Update"), T("Sonra", "Later")):
            return
        ok, err = dialogs.ProgressDialog(T("Güncelleme", "Update"), T(f"{r.tag} indiriliyor...", f"Downloading {r.tag}..."),
                                         lambda progress: updater.download_and_restart(r, progress), cancellable=False).run() or (False, None)
        if not ok:
            dialogs.message(T("Güncelleme yapılamadı:\n", "Update failed:\n") + pick(str(err)),
                            T("Güncelleme Başarısız", "Update Failed"), dialogs.ERROR)
            return
        core.app.running = False     # yeni sürüm açıldı; bu pencere kapanır

    # ------------------------------------------------------------ hamleler

    def my_name(self):
        name = self.name.text.strip() or T("Oyuncu 1", "Player 1")
        prefs.data["name"] = self.name.text.strip()
        prefs.save()
        return name[:20]

    def local_game(self):
        result = core.app.modal(dialogs.SetupDialog(self.my_name()))
        if result:
            players, settings = result
            show_game({"mode": "local", "players": players, "settings": settings})

    def host_room(self):
        self._enter_lobby(NetSession(new_code(), self.my_name(), True), self.seats.value)

    def join_room(self):
        code = self.code.text.strip().upper()
        if len(code) != 6 or any(ch not in CODE_CHARS for ch in code):
            dialogs.message(T("Oda kodu 6 karakterden oluşur (ör. K7MRX2). Arkadaşından kodu tekrar iste.",
                              "A room code has 6 characters (e.g. K7MRX2). Ask your friend for the code again."),
                            T("Oda Kodu", "Room Code"), dialogs.WARNING)
            self.code.focus()
            return
        self._enter_lobby(NetSession(code, self.my_name(), False), 0)

    def _enter_lobby(self, session, seats):
        from .lobby import LobbyDialog
        result = core.app.modal(LobbyDialog(session, seats))
        if not result:
            return
        if result[0] == "host":
            _, session, seating, settings = result
            show_game({"mode": "host", "session": session, "seating": seating, "settings": settings})
        else:
            _, session, state = result
            show_game({"mode": "client", "session": session, "state": state})

    def switch_language(self):
        prefs.data["name"] = self.name.text.strip()
        lang.set_language(lang.ENGLISH if not lang.is_en() else lang.TURKISH)
        prefs.save()
        show_menu()

    def exit(self):
        core.app.quit_requested = True


def show_menu():
    core.app.set_view(StartView())


def show_game(launch):
    from .table import GameView
    core.app.set_view(GameView(launch))
