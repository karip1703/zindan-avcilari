"""Uygulama penceresi: ana menü ile oyun masası arasında geçiş yapar."""

import math
import os
import queue
import random
import threading
import tkinter as tk
from tkinter import ttk

from .. import lang, prefs, updater
from ..lang import T, pick
from ..net.room import NetSession, new_code, CODE_CHARS
from . import dialogs
from . import theme as th
from .game_view import GameView
from .lobby import LobbyDialog
from .widgets import DButton, divider, rounded_rect, title_text

BACKDROP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "resimler", "menu-arka-plan.png")
ICON = os.path.join(os.path.dirname(BACKDROP), "simge.ico")
MENU_W, MENU_H = 780, 560
GROUP_BG = "#191612"


def set_icon(root):
    """Pencere ve görev çubuğu simgesini ayarlar (açılacak diğer pencereler için de geçerli olur)."""
    if not updater.is_frozen():
        # "python main.py" ile çalışınca Windows görev çubuğunda Python'un simgesini göstermesin
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ZindanAvcilari.Python")
        except (ImportError, AttributeError, OSError):
            pass
    try:
        root.iconbitmap(default=ICON)
        return True
    except tk.TclError:
        return False   # simge bulunamadı ya da işletim sistemi .ico desteklemiyor: varsayılan simge kalır


class Torch:
    """Duvardaki meşalenin titreyen alevi (her karede yeniden çizilir)."""

    def __init__(self, canvas, x, y):
        self.c, self.x, self.y = canvas, x, y
        self.t = random.random() * 10
        self.tag = f"flame{x}"
        self.sparks = []

    def step(self):
        c, x, y = self.c, self.x, self.y
        self.t += 0.35
        c.delete(self.tag)
        flick = math.sin(self.t * 2.3) * 0.5 + math.sin(self.t * 3.7 + 1) * 0.35 + random.uniform(-0.25, 0.25)
        # üç katlı alev
        for scale, color in ((1.0, "#B8340E"), (0.72, "#F07A1C"), (0.42, "#FFD86A")):
            h = (34 + flick * 6) * scale
            w = 11 * scale + 1
            lean = math.sin(self.t * 1.7) * 3 * scale
            pts = [x - w, y, x - w * 0.9, y - h * 0.45, x + lean - w * 0.3, y - h * 0.8, x + lean, y - h,
                   x + lean + w * 0.35, y - h * 0.75, x + w * 0.9, y - h * 0.4, x + w, y, x, y + 4 * scale]
            c.create_polygon(pts, smooth=True, fill=color, outline="", tags=self.tag)
        # kıvılcımlar
        if random.random() < 0.35:
            self.sparks.append([x + random.uniform(-6, 6), y - 26, random.uniform(-0.6, 0.6), 1.0])
        alive = []
        for s in self.sparks:
            s[0] += s[2]
            s[1] -= 1.6
            s[3] -= 0.06
            if s[3] > 0:
                alive.append(s)
                color = th.mix("#3A220C", "#FFC04A", s[3])
                c.create_oval(s[0] - 1, s[1] - 1, s[0] + 1.5, s[1] + 1.5, fill=color, outline="", tags=self.tag)
        self.sparks = alive


class ProgressDialog(dialogs.Dialog):
    """İşi arka planda yapar, bu sırada ilerleme çubuğu gösterir. Sonuç: (True, değer) ya da (False, hata) / vazgeçilirse None."""

    def __init__(self, parent, title, text, work, cancellable=True):
        super().__init__(parent, title)
        self.cancellable = cancellable
        tk.Label(self, text=text, bg=th.STONE, fg=th.TEXT, font=th.body(10)).pack(padx=24, pady=(18, 8))
        self.bar = tk.Canvas(self, width=320, height=16, bg=th.STONE, highlightthickness=0)
        self.bar.pack(padx=24, pady=(0, 6))
        self.pct = tk.Label(self, text="", bg=th.STONE, fg=th.TEXT_DIM, font=th.body(9))
        self.pct.pack(pady=(0, 14))
        self.q = queue.Queue()
        self.progress = -1
        self.tick = 0

        def run():
            try:
                self.q.put((True, work(lambda p: setattr(self, "progress", p))))
            except Exception as ex:   # noqa: BLE001 — hata kullanıcıya gösterilir
                self.q.put((False, ex))
        threading.Thread(target=run, daemon=True).start()
        self._poll()

    def _poll(self):
        if not self.winfo_exists():
            return
        try:
            self.finish(self.q.get_nowait())
            return
        except queue.Empty:
            pass
        self.tick += 1
        b = self.bar
        b.delete("all")
        rounded_rect(b, 1, 1, 318, 14, 6, fill="#0E0C09", outline=th.GOLD_DARK)
        if self.progress >= 0:
            w = 4 + 310 * self.progress / 100
            rounded_rect(b, 3, 3, max(10, w), 12, 4, fill=th.GOLD, outline="")
            self.pct.configure(text=f"%{self.progress}" if not lang.is_en() else f"{self.progress}%")
        else:          # ne kadar süreceği bilinmiyor: gidip gelen parıltı
            x = 3 + (self.tick * 9) % 260
            rounded_rect(b, x, 3, x + 50, 12, 4, fill=th.GOLD, outline="")
        self.after(80, self._poll)

    def cancel(self):
        if self.cancellable:
            self.finish(None)


class StartView(tk.Canvas):
    """Ana menü (C# sürümündekiyle aynı düzen): ad, oda kur, odaya katıl, tek bilgisayar, kurallar, dil, çıkış."""

    def __init__(self, app):
        super().__init__(app.root, width=MENU_W, height=MENU_H, highlightthickness=0, bg=th.STONE_DARK)
        self.app = app
        app.root.title(T("Zindan Avcıları — Ana Menü", "Dungeon Hunters — Main Menu"))
        app.root.config(menu="")
        self._job = None
        try:
            self.bg_image = tk.PhotoImage(file=BACKDROP)
            self.create_image(0, 0, image=self.bg_image, anchor="nw")
        except tk.TclError:
            self.bg_image = None

        # başlık
        title_text(self, MENU_W / 2, 61, T("ZİNDAN AVCILARI", "DUNGEON HUNTERS"), th.serif(29, "bold"))
        self.create_text(MENU_W / 2, 111, text=T("Kapıları tekmele, canavarları yen, bitiş seviyesine ilk sen ulaş!",
                                                 "Kick doors, slay monsters, reach the winning level first!"),
                         fill=th.TEXT_DIM, font=th.serif(11, slant="italic"))

        # ad
        self.create_text(362, 158, text=T("Kahramanının adı:", "Your hero's name:"), fill=th.GOLD,
                         font=th.serif(11, "bold"), anchor="e")
        self.name = tk.Entry(self, font=th.body(11), bg=th.PARCHMENT_LIGHT, fg=th.INK, relief="flat",
                             highlightthickness=1, highlightbackground=th.GOLD_DARK, highlightcolor=th.GOLD)
        self.name.insert(0, prefs.data.get("name") or T("Oyuncu 1", "Player 1"))
        self.create_window(372, 144, window=self.name, anchor="nw", width=200, height=28)

        # oda kur
        self._group(50, 192, T("⚔ ODA KUR", "⚔ HOST A ROOM"))
        self.create_text(72, 232, anchor="nw", width=286, fill=th.TEXT_DIM, font=th.body(9),
                         text=T("Yeni bir oda aç, kodu arkadaşlarına gönder.", "Open a new room and send the code to your friends."))
        self.create_text(72, 290, text=T("Oyuncu sayısı:", "Players:"), fill=th.TEXT, font=th.serif(10, "bold"), anchor="w")
        self.seats = tk.Spinbox(self, from_=3, to=6, width=4, font=th.body(11), state="readonly", justify="center",
                                readonlybackground=th.PARCHMENT_LIGHT, fg=th.INK, relief="flat",
                                buttonbackground=th.GOLD_DARK)
        self.create_window(195, 276, window=self.seats, anchor="nw", width=70, height=28)
        self.create_text(72, 322, anchor="nw", width=286, fill=th.TEXT_DIM, font=th.body(8),
                         text=T("Boş kalan koltuklara bilgisayar oturur.", "The computer takes any empty seats."))
        b = DButton(self, T("⚔ Oda Kur", "⚔ Host Room"), th.ACCENT_GOLD, self.host_room, width=286, height=58,
                    font=th.serif(14, "bold"), bg=GROUP_BG)
        self.create_window(72, 362, window=b, anchor="nw")

        # odaya katıl
        self._group(400, 192, T("🚪 ODAYA KATIL", "🚪 JOIN A ROOM"))
        self.create_text(422, 232, anchor="nw", width=286, fill=th.TEXT_DIM, font=th.body(9),
                         text=T("Arkadaşının verdiği 6 harfli oda kodunu yaz.", "Type the 6-letter room code your friend gave you."))
        self.create_text(422, 290, text=T("Oda kodu:", "Room code:"), fill=th.TEXT, font=th.serif(10, "bold"), anchor="w")
        self.code_var = tk.StringVar()
        self.code_var.trace_add("write", self._code_changed)
        self.code = tk.Entry(self, textvariable=self.code_var, font=("Consolas", 16, "bold"), justify="center",
                             bg="#0E0C09", fg=th.GOLD_BRIGHT, insertbackground=th.GOLD_BRIGHT, relief="flat",
                             highlightthickness=1, highlightbackground=th.GOLD_DARK, highlightcolor=th.GOLD)
        self.create_window(515, 274, window=self.code, anchor="nw", width=150, height=34)
        self.create_text(422, 322, anchor="nw", width=286, fill=th.TEXT_DIM, font=th.body(8),
                         text=T("Odayı kuran oyunu başlatınca masaya oturursun.", "You'll sit at the table when the host starts the game."))
        b = DButton(self, T("🚪 Katıl", "🚪 Join"), th.ACCENT_TURN, self.join_room, width=286, height=58,
                    font=th.serif(14, "bold"), bg=GROUP_BG)
        self.create_window(422, 362, window=b, anchor="nw")

        # alt düğmeler
        wall = "#1A1714"
        for i, (text, accent, cmd) in enumerate((
                (T("📜 Nasıl Oynanır?", "📜 How to Play"), th.ACCENT_TURN, lambda: dialogs.show_rules(self)),
                (T("🖥 Tek Bilgisayar", "🖥 Single PC"), th.ACCENT_PLAY, self.local_game),
                (T("✕ Çıkış", "✕ Exit"), th.ACCENT_DANGER, app.quit))):
            b = DButton(self, text, accent, cmd, width=168, height=40, bg=wall)
            self.create_window(MENU_W / 2 - 264 + i * 180, 466, window=b, anchor="nw")
        b = DButton(self, "🌐 English" if not lang.is_en() else "🌐 Türkçe", th.ACCENT_MAGIC, self.switch_language,
                    width=94, height=28, font=th.body(9), bg="#0E0C0A")
        self.create_window(676, 522, window=b, anchor="nw")
        self.b_update = DButton(self, T("⟳ Güncelle", "⟳ Update"), th.ACCENT_MAGIC, self.update_game,
                                width=100, height=28, font=th.body(9), bg="#0E0C0A")
        self.create_window(568, 522, window=self.b_update, anchor="nw")
        self.version_text = self.create_text(16, 536, anchor="w", fill=th.TEXT_DIM, font=th.body(8),
                                             text=T(f"Sürüm {updater.CURRENT_TEXT} · Online oyun için internet bağlantısı yeterli.",
                                                    f"Version {updater.CURRENT_TEXT} · An internet connection is all you need to play online."))
        self._check_job = None
        self._check_for_update()

        self.torches = [Torch(self, 48, 112), Torch(self, 732, 112)]
        self._animate()
        self.name.bind("<Return>", lambda e: self.host_room())
        self.code.bind("<Return>", lambda e: self.join_room())
        self.bind("<Destroy>", self._on_destroy)

    def _group(self, x, y, title):
        """Pirinç çerçeveli grup kutusu."""
        w, h = 330, 250
        rounded_rect(self, x + 3, y + 4, x + w + 3, y + h + 4, 10, fill="#050403", outline="")
        rounded_rect(self, x, y, x + w, y + h, 10, fill=GROUP_BG, outline=th.GOLD_DARK, width=2)
        rounded_rect(self, x + 5, y + 5, x + w - 5, y + h - 5, 7, fill="", outline=th.darken(th.GOLD_DARK, 0.45))
        for cx, cy in ((x + 9, y + 9), (x + w - 9, y + 9), (x + 9, y + h - 9), (x + w - 9, y + h - 9)):
            self.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=th.GOLD, outline="#3A2A08")
        self.create_text(x + w / 2 + 1, y + 21, text=title, fill="#000000", font=th.serif(12, "bold"))
        self.create_text(x + w / 2, y + 20, text=title, fill=th.GOLD_BRIGHT, font=th.serif(12, "bold"))
        divider(self, x + 30, x + w - 30, y + 34)

    def _animate(self):
        for t in self.torches:
            t.step()
        self._job = self.after(80, self._animate)

    def _on_destroy(self, e):
        if e.widget is self:
            for job in (self._job, self._check_job):
                if job:
                    self.after_cancel(job)
            self._job = self._check_job = None

    # ------------------------------------------------------------ güncelleme

    def _check_for_update(self):
        """Açılışta arka planda yeni sürüm var mı bakar (uygulama başına bir kez); varsa düğme parlar."""
        app = self.app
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
        self._poll_update()

    def _poll_update(self):
        self._check_job = None
        try:
            r = self.app.update_queue.get_nowait()
        except queue.Empty:
            self._check_job = self.after(300, self._poll_update)
            return
        self.app.latest = r
        self._show_latest(r)

    def _show_latest(self, r):
        if r and r.is_newer:
            self.b_update.set_accent(th.TORCH)
            self.b_update.set_text(T("⟳ Güncelle ✦", "⟳ Update ✦"))
            self.itemconfigure(self.version_text, fill=th.GOLD_BRIGHT,
                               text=T(f"Sürüm {updater.CURRENT_TEXT} · Yeni sürüm hazır: {r.tag} — 'Güncelle' düğmesine bas.",
                                      f"Version {updater.CURRENT_TEXT} · New version available: {r.tag} — press 'Update'."))

    def update_game(self):
        ok, r = ProgressDialog(self, T("Güncelleme", "Update"), T("Yeni sürüm kontrol ediliyor...", "Checking for a new version..."),
                               lambda progress: updater.get_latest()).run() or (False, None)
        if not ok:
            if r is not None:
                dialogs.message(self, T("Güncelleme kontrol edilemedi:\n", "Couldn't check for updates:\n") + pick(str(r)),
                                T("Güncelleme Başarısız", "Update Failed"), dialogs.ERROR)
            return
        self.app.latest = r
        self._show_latest(r)
        if not r.is_newer:
            dialogs.message(self, T(f"En güncel sürümü kullanıyorsun ({updater.CURRENT_TEXT}).",
                                    f"You're using the latest version ({updater.CURRENT_TEXT})."), T("Güncelleme", "Update"))
            return
        if not updater.is_frozen():
            dialogs.message(self, T(f"Yeni sürüm hazır: {r.tag}\nŞu anki sürüm: {updater.CURRENT_TEXT}\n\nOyunu kaynak koddan (python main.py) çalıştırıyorsun; "
                                    "güncellemek için proje klasöründe 'git pull' yap ya da Releases sayfasından exe'yi indir.",
                                    f"New version available: {r.tag}\nCurrent version: {updater.CURRENT_TEXT}\n\nYou're running the game from source (python main.py); "
                                    "to update, run 'git pull' in the project folder or download the exe from the Releases page."),
                            T("Güncelleme Var", "Update Available"))
            return
        if not dialogs.ask(self, T(f"Yeni sürüm hazır: {r.tag}\nŞu anki sürüm: {updater.CURRENT_TEXT}\n\nİndirilip program yeniden başlatılsın mı?",
                                   f"New version available: {r.tag}\nCurrent version: {updater.CURRENT_TEXT}\n\nDownload it and restart the game?"),
                           T("Güncelleme Var", "Update Available"), dialogs.QUESTION, T("Güncelle", "Update"), T("Sonra", "Later")):
            return
        ok, err = ProgressDialog(self, T("Güncelleme", "Update"), T(f"{r.tag} indiriliyor...", f"Downloading {r.tag}..."),
                                 lambda progress: updater.download_and_restart(r, progress), cancellable=False).run() or (False, None)
        if not ok:
            dialogs.message(self, T("Güncelleme yapılamadı:\n", "Update failed:\n") + pick(str(err)),
                            T("Güncelleme Başarısız", "Update Failed"), dialogs.ERROR)
            return
        self.app.root.destroy()     # yeni sürüm açıldı; bu pencere kapanır

    def _code_changed(self, *_):
        s = "".join(ch for ch in self.code_var.get().upper() if ch.isalnum())[:6]
        if s != self.code_var.get():
            self.code_var.set(s)

    # ------------------------------------------------------------ hamleler

    def my_name(self):
        name = self.name.get().strip() or T("Oyuncu 1", "Player 1")
        prefs.data["name"] = self.name.get().strip()
        prefs.save()
        return name[:20]

    def local_game(self):
        result = dialogs.SetupDialog(self, self.my_name()).run()
        if result:
            players, settings = result
            self.app.show_game({"mode": "local", "players": players, "settings": settings})

    def host_room(self):
        session = NetSession(new_code(), self.my_name(), True)
        self._enter_lobby(session, int(self.seats.get()))

    def join_room(self):
        code = self.code_var.get().strip().upper()
        if len(code) != 6 or any(ch not in CODE_CHARS for ch in code):
            dialogs.message(self, T("Oda kodu 6 karakterden oluşur (ör. K7MRX2). Arkadaşından kodu tekrar iste.",
                                    "A room code has 6 characters (e.g. K7MRX2). Ask your friend for the code again."),
                            T("Oda Kodu", "Room Code"), dialogs.WARNING)
            self.code.focus_set()
            return
        self._enter_lobby(NetSession(code, self.my_name(), False), 0)

    def _enter_lobby(self, session, seats):
        result = LobbyDialog(self, session, seats).run()
        if not result:
            return
        if result[0] == "host":
            _, session, seating, settings = result
            self.app.show_game({"mode": "host", "session": session, "seating": seating, "settings": settings})
        else:
            _, session, state = result
            self.app.show_game({"mode": "client", "session": session, "state": state})

    def switch_language(self):
        prefs.data["name"] = self.name.get().strip()
        lang.set_language(lang.ENGLISH if not lang.is_en() else lang.TURKISH)
        prefs.save()
        self.app.show_menu()


class App:
    def __init__(self):
        prefs.load()
        if prefs.data.get("selection"):
            th.selection = prefs.data["selection"]
        self.root = tk.Tk()
        set_icon(self.root)
        self.root.configure(bg=th.STONE_DARK)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        style = ttk.Style(self.root)
        style.configure("TCombobox", fieldbackground=th.PARCHMENT_LIGHT, foreground=th.INK)
        self.view = None
        self.latest = None          # en son sürüm bilgisi (False = kontrol edilemedi)
        self.update_queue = None
        updater.cleanup_old()
        self.show_menu()

    def _swap(self, view):
        if self.view is not None:
            self.view.destroy()
        self.view = view
        view.pack(fill="both", expand=True)

    def _center(self, w, h):
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w, h = min(w, sw - 40), min(h, sh - 80)
        self.root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 20)}")

    def show_menu(self):
        self.root.minsize(1, 1)
        self.root.resizable(False, False)
        self._center(MENU_W, MENU_H)
        self._swap(StartView(self))

    def show_game(self, launch):
        """launch: {"mode": "local"|"host"|"client", ...} — StartView'dan gelir."""
        self.root.resizable(True, True)
        self._center(1440, 900)
        self.root.minsize(1200, 780)
        self._swap(GameView(self, launch))

    def quit(self):
        v = self.view
        if isinstance(v, GameView):
            if not v.game_over_shown and not v.confirm_leave():
                return
            v.leave_room()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
