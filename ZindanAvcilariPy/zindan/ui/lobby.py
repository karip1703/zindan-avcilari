"""Online bekleme salonu. Odayı kuran oyunu başlatır; katılanlar bekler."""

import tkinter as tk

from ..lang import B, T, pick
from ..net import protocol
from . import dialogs
from . import theme as th
from .dialogs import Dialog, DungeonPicker
from .widgets import DButton, header, rounded_rect


class CodePanel(tk.Canvas):
    """Oda kodu: koyu panel üstünde parlayan altın harfler."""

    def __init__(self, master, code):
        super().__init__(master, width=280, height=58, highlightthickness=0, bg=master.cget("bg"))
        rounded_rect(self, 2, 2, 277, 55, 8, fill="#0E0C09", outline=th.GOLD_DARK, width=2)
        font = ("Consolas", 30, "bold")
        for r, color in ((3, th.darken(th.TORCH, 0.75)), (2, th.darken(th.TORCH, 0.6)), (1, th.darken(th.TORCH, 0.4))):
            for dx, dy in ((-r, 0), (r, 0), (0, -r), (0, r)):
                self.create_text(140 + dx, 29 + dy, text=code, font=font, fill=color)
        self.create_text(140, 29, text=code, font=font, fill=th.lighten(th.GOLD_BRIGHT, 0.25))


class LobbyDialog(Dialog):
    """Sonuç (odayı kuran): ("host", oturum, koltuklar, ayarlar) · (katılan): ("join", oturum, ilk_durum) · vazgeçilirse None."""

    def __init__(self, parent, session, seats):
        super().__init__(parent, T("Oda Kuruldu — Oyuncular Bekleniyor", "Room Created — Waiting for Players") if session.is_host
                         else T("Odaya Katılınıyor", "Joining the Room"))
        self.session = session
        self.seats = seats
        self.joined = []          # [(ad, istemci kimliği)]
        self.connected = False
        self.hello_interval = 2500
        self._poll_job = self._hello_job = None

        header(self, T("ODA KODU", "ROOM CODE"), center=True, width=200).pack(pady=(8, 2))
        CodePanel(self, session.code).pack()
        self.b_copy = DButton(self, T("Kopyala", "Copy"), th.ACCENT_GOLD, self.copy, width=110, height=30)
        self.b_copy.pack(pady=4)
        self.status = tk.Label(self, text=T("Sunucuya bağlanılıyor...", "Connecting to the server..."), bg=th.STONE, fg=th.TEXT,
                               font=th.body(9), wraplength=380, justify="left", anchor="w", height=2)
        self.status.pack(fill="x", padx=20)
        self.list = tk.Listbox(self, height=6, width=40, bg=th.PARCHMENT_LIGHT, fg=th.INK, font=th.body(11),
                               activestyle="none", selectbackground=th.PARCHMENT_LIGHT, selectforeground=th.INK, highlightthickness=0)
        self.list.pack(padx=20, pady=4, fill="x")
        header(self, T("ZİNDAN SEÇ", "CHOOSE A DUNGEON") if session.is_host else T("ZİNDAN (odayı kuran seçer)", "DUNGEON (chosen by the host)"),
               width=380).pack(padx=20, pady=(8, 2))
        self.picker = DungeonPicker(self, read_only=not session.is_host, on_change=self._settings_changed)
        self.picker.pack(fill="x", padx=20)
        self.b_start = DButton(self, T("⚔ Oyunu Başlat", "⚔ Start Game") if session.is_host
                               else T("Odayı kuranın başlatması bekleniyor...", "Waiting for the host to start..."),
                               th.ACCENT_GOLD, self.start_game, width=380, height=46, font=th.serif(12, "bold"))
        self.b_start.set_enabled(False)
        self.b_start.pack(pady=12)

        session.on_connected = self._on_connected
        session.on_error = self._on_error
        session.on_message = self._on_message
        session.on_lost = self._on_lost
        session.connect_async()
        self._poll()

    # ------------------------------------------------------------ olaylar

    def _poll(self):
        self.session.poll()
        if self.winfo_exists():
            self._poll_job = self.after(50, self._poll)

    def finish(self, result):
        for job in (self._poll_job, self._hello_job):
            if job:
                self.after_cancel(job)
        super().finish(result)

    def cancel(self):
        self.session.close(goodbye={"T": "bye"} if self.connected and not self.session.is_host else None)
        self.finish(None)

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.session.code)
        self.b_copy.set_text(T("Kopyalandı", "Copied"))

    def _on_connected(self):
        self.connected = True
        if self.session.is_host:
            self.status.configure(text=T("Arkadaşlarına oda kodunu gönder. Gelenler aşağıda görünecek.\nİstediğin an başlatabilirsin; boş koltuklara bilgisayar oturur.",
                                         "Send the room code to your friends; they'll appear below as they join.\nStart whenever you like; the computer takes any empty seats."))
            self.b_start.set_enabled(True)
            self._update_list()
        else:
            self.status.configure(text=T("Bağlandı. Odayı kuran oyuncu aranıyor...", "Connected. Looking for the host..."))
            self._send_hello()

    def _send_hello(self):
        self.session.send({"T": "hello", "Name": self.session.my_name})
        self._hello_job = self.after(self.hello_interval, self._send_hello)

    def _on_error(self, reason):
        dialogs.message(self, T("Sunucuya bağlanılamadı:\n", "Couldn't connect to the server:\n") + pick(reason),
                        T("Bağlantı Hatası", "Connection Error"), dialogs.ERROR)
        self.session.close()
        self.finish(None)

    def _on_lost(self, reason):
        dialogs.message(self, T("Bağlantı koptu: ", "Connection lost: ") + pick(reason), T("Bağlantı", "Connection"), dialogs.ERROR)
        self.session.close()
        self.finish(None)

    def _update_list(self):
        self.list.delete(0, "end")
        self.list.insert("end", T(f"👑 {self.session.my_name} (oda kurucu)", f"👑 {self.session.my_name} (host)"))
        for name, _ in self.joined:
            self.list.insert("end", f"🙂 {name}")
        for _ in range(len(self.joined) + 1, self.seats):
            self.list.insert("end", T("🤖 (boş — bilgisayar oynayacak)", "🤖 (empty — the computer will play)"))

    def _broadcast_lobby(self):
        self.session.send({"T": "lobby", "Seats": self.seats, "Names": [self.session.my_name] + [n for n, _ in self.joined],
                           "Settings": protocol.settings_to_json(self.picker.settings)})

    def _settings_changed(self):
        if getattr(self, "connected", False) and self.session.is_host:
            self._broadcast_lobby()

    def _on_message(self, m):
        t = m.get("T")
        if self.session.is_host:
            if t == "hello":
                sender = m.get("From")
                if not any(cid == sender for _, cid in self.joined):
                    if len(self.joined) + 1 >= self.seats:
                        self.session.send({"T": "notice", "To": sender, "Text": B("Oda dolu.", "Room is full.")})
                        return
                    name = (m.get("Name") or "").strip() or T("Oyuncu", "Player")
                    unique, k = name, 2
                    while unique == self.session.my_name or any(n == unique for n, _ in self.joined):
                        unique, k = f"{name} {k}", k + 1
                    self.joined.append((unique, sender))
                    self._update_list()
                self._broadcast_lobby()
            elif t == "bye":
                self.joined = [j for j in self.joined if j[1] != m.get("From")]
                self._update_list()
                self._broadcast_lobby()
        else:
            if t == "lobby":
                self.hello_interval = 8000      # odayı kuran bulundu, daha seyrek haber ver
                if m.get("Settings"):
                    self.picker.set_settings(protocol.settings_from_json(m["Settings"]))
                names = m.get("Names") or []
                seats = m.get("Seats", 0)
                self.status.configure(text=T(f"Odadasın! Oyuncular ({len(names)}/{seats}):", f"You're in the room! Players ({len(names)}/{seats}):"))
                self.list.delete(0, "end")
                for i, n in enumerate(names):
                    self.list.insert("end", ("👑 " if i == 0 else "🙂 ") + n)
                for _ in range(len(names), seats):
                    self.list.insert("end", T("🤖 (boş — bilgisayar oynayacak)", "🤖 (empty — the computer will play)"))
            elif t == "notice":
                text = m.get("Text") or ""
                dialogs.message(self, text, T("Oda", "Room"), dialogs.WARNING)
                if text.startswith("Oda dolu."):
                    self.session.close()
                    self.finish(None)
            elif t == "state" and (m.get("State") or {}).get("Players"):
                if any(p.get("ClientId") == self.session.client_id for p in m["State"]["Players"]):
                    self.finish(("join", self.session, m["State"]))
            elif t == "bye" and m.get("Text"):
                dialogs.message(self, m["Text"], T("Oda", "Room"), dialogs.WARNING)
                self.session.close()
                self.finish(None)

    def start_game(self):
        bots = [T("Bilge Bot", "Wise Bot"), T("Cesur Bot", "Brave Bot"), T("Kurnaz Bot", "Sly Bot"),
                T("Şanslı Bot", "Lucky Bot"), T("Huysuz Bot", "Grumpy Bot")]
        seating = [(self.session.my_name, self.session.client_id, False)]
        seating += [(n, cid, False) for n, cid in self.joined]
        b = 0
        while len(seating) < self.seats:
            seating.append((bots[b], None, True))
            b += 1
        self.finish(("host", self.session, seating, self.picker.settings))
