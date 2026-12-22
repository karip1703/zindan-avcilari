"""Online bekleme salonu. Odayı kuran oyunu başlatır; katılanlar bekler."""

import pygame

from ..lang import B, T, pick
from ..net import protocol
from . import core, dialogs, draw
from . import theme as th
from .dialogs import Dialog, DungeonPicker
from .widgets import Button, ListBox


class LobbyDialog(Dialog):
    """Sonuç (odayı kuran): ("host", oturum, koltuklar, ayarlar) · (katılan): ("join", oturum, ilk_durum) · vazgeçilirse None."""

    def __init__(self, session, seats):
        super().__init__(T("Oda Kuruldu — Oyuncular Bekleniyor", "Room Created — Waiting for Players") if session.is_host
                         else T("Odaya Katılınıyor", "Joining the Room"), 760, 530)
        self.session = session
        self.seats = seats
        self.joined = []          # [(ad, istemci kimliği)]
        self.connected = False
        self.hello_interval = 2500
        self._hello_job = None
        self.status = T("Sunucuya bağlanılıyor...", "Connecting to the server...")

        self.b_copy = self.add(Button(T("Kopyala", "Copy"), th.ACCENT_GOLD, self.copy, (0, 0, 110, 30)), 145, 160)
        self.list = self.add(ListBox([], (0, 0, 340, 6 * 27 + 8), th.body(15), selectable=False), 30, 290)
        self.picker = DungeonPicker(self, 396, 110, read_only=not session.is_host, on_change=self._settings_changed)
        self.b_start = self.add(Button(T("⚔ Oyunu Başlat", "⚔ Start Game") if session.is_host
                                       else T("Kurucunun başlatması bekleniyor...", "Waiting for the host to start..."),
                                       th.ACCENT_GOLD, self.start_game, (0, 0, 340, 50), th.serif(16, True)), 396, 452)
        self.b_start.enabled = False
        self.default = self.b_start

        session.on_connected = self._on_connected
        session.on_error = self._on_error
        session.on_message = self._on_message
        session.on_lost = self._on_lost
        session.connect_async()

    # ------------------------------------------------------------ döngü

    def update(self, dt):
        super().update(dt)
        if not self.done:
            self.session.poll()

    def handle(self, e):
        self.layout()
        if self.picker.handle(e):
            return True
        return super().handle(e)

    def draw_content(self, surf):
        r = self.rect
        cx = r.x + 200
        draw.blit_text(surf, T("ODA KODU", "ROOM CODE"), th.serif(15, True), th.GOLD, (cx, r.y + 62), "midtop", shadow=(0, 0, 0))
        panel = pygame.Rect(cx - 140, r.y + 88, 280, 62)
        draw.rrect(surf, th.rgb("#0E0C09"), panel, 8)
        draw.rrect(surf, th.GOLD_DARK, panel, 8, 2)
        f = th.mono(40)
        surf.blit(draw.glow_rect(panel.w, panel.h, 8, th.TORCH, 12, 120), (panel.x - 12, panel.y - 12))
        for k, c in ((3, th.darken(th.TORCH, 0.75)), (2, th.darken(th.TORCH, 0.6)), (1, th.darken(th.TORCH, 0.4))):
            for dx, dy in ((-k, 0), (k, 0), (0, -k), (0, k)):
                draw.blit_text(surf, self.session.code, f, c, (panel.centerx + dx, panel.centery + dy), "center")
        draw.blit_text(surf, self.session.code, f, th.lighten(th.GOLD_BRIGHT, 0.25), panel.center, "center")
        draw.text_lines(surf, th.wrap(self.status, th.body(13), 340), th.body(13), th.TEXT, r.x + 30, r.y + 200)
        pygame.draw.line(surf, th.darken(th.GOLD_DARK, 0.3), (r.x + 376, r.y + 70), (r.x + 376, r.y + 500))
        f2 = th.serif(15, True)
        draw.blit_text(surf, T("ZİNDAN SEÇ", "CHOOSE A DUNGEON") if self.session.is_host else T("ZİNDAN (kurucu seçer)", "DUNGEON (host's choice)"),
                       f2, th.GOLD, (r.x + 396, r.y + 72), shadow=(0, 0, 0))
        draw.divider(surf, r.x + 396, r.right - 24, r.y + 74 + f2.height)
        self.picker.draw(surf)

    # ------------------------------------------------------------ olaylar

    def finish(self, result):
        core.app.cancel(self._hello_job)
        super().finish(result)

    def cancel(self):
        self.session.close(goodbye={"T": "bye"} if self.connected and not self.session.is_host else None)
        self.finish(None)

    def copy(self):
        core.clipboard_set(self.session.code)
        self.b_copy.text = T("Kopyalandı", "Copied")

    def _on_connected(self):
        self.connected = True
        if self.session.is_host:
            self.status = T("Arkadaşlarına oda kodunu gönder. Gelenler aşağıda görünecek.\nİstediğin an başlatabilirsin; boş koltuklara bilgisayar oturur.",
                            "Send the room code to your friends; they'll appear below as they join.\nStart whenever you like; the computer takes any empty seats.")
            self.b_start.enabled = True
            self._update_list()
        else:
            self.status = T("Bağlandı. Odayı kuran oyuncu aranıyor...", "Connected. Looking for the host...")
            self._send_hello()

    def _send_hello(self):
        if self.done:
            return
        self.session.send({"T": "hello", "Name": self.session.my_name})
        self._hello_job = core.app.after(self.hello_interval, self._send_hello)

    def _on_error(self, reason):
        self.session.close()
        self.finish(None)
        dialogs.message(T("Sunucuya bağlanılamadı:\n", "Couldn't connect to the server:\n") + pick(reason),
                        T("Bağlantı Hatası", "Connection Error"), dialogs.ERROR)

    def _on_lost(self, reason):
        self.session.close()
        self.finish(None)
        dialogs.message(T("Bağlantı koptu: ", "Connection lost: ") + pick(reason), T("Bağlantı", "Connection"), dialogs.ERROR)

    def _update_list(self):
        items = [T(f"👑 {self.session.my_name} (oda kurucu)", f"👑 {self.session.my_name} (host)")]
        items += [f"🙂 {name}" for name, _ in self.joined]
        items += [T("🤖 (boş — bilgisayar oynayacak)", "🤖 (empty — the computer will play)")] * max(0, self.seats - len(self.joined) - 1)
        self.list.items = items

    def _broadcast_lobby(self):
        self.session.send({"T": "lobby", "Seats": self.seats, "Names": [self.session.my_name] + [n for n, _ in self.joined],
                           "Settings": protocol.settings_to_json(self.picker.settings)})

    def _settings_changed(self):
        if self.connected and self.session.is_host:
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
                self.status = T(f"Odadasın! Oyuncular ({len(names)}/{seats}):", f"You're in the room! Players ({len(names)}/{seats}):")
                self.list.items = [("👑 " if i == 0 else "🙂 ") + n for i, n in enumerate(names)] + \
                    [T("🤖 (boş — bilgisayar oynayacak)", "🤖 (empty — the computer will play)")] * max(0, seats - len(names))
            elif t == "notice":
                text = m.get("Text") or ""
                full = text.startswith("Oda dolu.")
                if full:
                    self.session.close()
                    self.finish(None)
                dialogs.message(text, T("Oda", "Room"), dialogs.WARNING)
            elif t == "state" and (m.get("State") or {}).get("Players"):
                if any(p.get("ClientId") == self.session.client_id for p in m["State"]["Players"]):
                    self.finish(("join", self.session, m["State"]))
            elif t == "bye" and m.get("Text"):
                self.session.close()
                self.finish(None)
                dialogs.message(m["Text"], T("Oda", "Room"), dialogs.WARNING)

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
