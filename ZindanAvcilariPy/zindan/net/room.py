"""Supabase Realtime "broadcast" kanalı üzerinden online oda bağlantısı (Phoenix kanal protokolü).

Oyuncular aynı oda koduna sahip kanala katılır; birinin gönderdiği mesaj diğerlerine iletilir.
Sunucu sadece mesajları taşır; oyunun kurallarını odayı kuran oyuncunun bilgisayarı çalıştırır.

Ağ işleri arka plandaki iş parçacıklarında yapılır. Gelen her şey bir kuyruğa konur;
arayüz ``poll()`` ile kuyruğu boşaltır (Tkinter sadece ana iş parçacığından kullanılabilir).
"""

import itertools
import json
import queue
import random
import threading
import time
import uuid

from ..lang import B
from .websocket import WebSocket, WebSocketClosed

# Mesajları taşıyan Supabase projesi (C# sürümüyle aynı). Bu anahtar "publishable", yani herkese açık bir anahtardır.
ENDPOINT = "wss://addybsbajyvbdebibltc.supabase.co/realtime/v1/websocket"
API_KEY = "sb_publishable_lmkfMQuLEUhgQdfkx_xpIg_lCN3iWNw"

CODE_CHARS = "ABCDEFGHJKLMNPRSTUVYZ23456789"


def new_code():
    return "".join(random.choice(CODE_CHARS) for _ in range(6))


class NetSession:
    """Bir online oda oturumu."""

    def __init__(self, code, my_name, is_host, client_id=None):
        self.code = code.strip().upper()
        self.my_name = my_name
        self.is_host = is_host
        self.client_id = client_id or uuid.uuid4().hex[:12]
        self.events = queue.Queue()     # ("connected", None) / ("error", metin) / ("message", dict) / ("lost", metin)
        self.ws = None
        self._refs = itertools.count(1)
        self._join_ref = None
        self._stop = threading.Event()
        self.on_message = None          # f(mesaj sözlüğü)
        self.on_lost = None             # f(neden)
        self.on_connected = None        # f()
        self.on_error = None            # f(neden)

    @property
    def topic(self):
        return "realtime:zindan-" + self.code

    # ------------------------------------------------------------ bağlantı

    def connect_async(self):
        """Arka planda bağlanır; sonuç poll() ile on_connected ya da on_error olarak gelir."""
        threading.Thread(target=self._connect, daemon=True).start()

    def _connect(self):
        try:
            self.ws = WebSocket(f"{ENDPOINT}?apikey={API_KEY}&vsn=1.0.0")
            self._join_ref = str(next(self._refs))
            self._send_raw({
                "topic": self.topic, "event": "phx_join",
                "payload": {"config": {"broadcast": {"self": False, "ack": False}, "presence": {"key": ""}, "private": False}},
                "ref": self._join_ref, "join_ref": self._join_ref,
            })
            self.ws.sock.settimeout(15)
            while True:            # odaya giriş cevabını bekle
                msg = json.loads(self.ws.recv())
                if msg.get("event") == "phx_reply" and msg.get("ref") == self._join_ref:
                    status = msg.get("payload", {}).get("status")
                    if status != "ok":
                        raise ConnectionError(B("Sunucu odaya girişi reddetti: " + str(msg.get("payload")),
                                                "The server refused to let us into the room: " + str(msg.get("payload"))))
                    break
            self.ws.sock.settimeout(None)
        except Exception as ex:   # noqa: BLE001 — her türlü bağlantı hatası kullanıcıya gösterilir
            if self.ws:
                self.ws.close()
            if isinstance(ex, TimeoutError) or "timed out" in str(ex):
                ex = B("Sunucuya bağlanılamadı (zaman aşımı).", "Couldn't connect to the server (timed out).")
            self.events.put(("error", str(ex)))
            return
        self.events.put(("connected", None))
        threading.Thread(target=self._receive_loop, daemon=True).start()
        threading.Thread(target=self._heartbeat_loop, daemon=True).start()

    def _send_raw(self, frame):
        self.ws.send(json.dumps(frame, ensure_ascii=False, separators=(",", ":")))

    def send(self, message):
        """Odadaki herkese bir mesaj yayınlar (gönderenin kimliği eklenir)."""
        message = dict(message)
        message["From"] = self.client_id
        try:
            self._send_raw({"topic": self.topic, "event": "broadcast",
                            "payload": {"type": "broadcast", "event": "m", "payload": message},
                            "ref": str(next(self._refs)), "join_ref": self._join_ref})
        except (OSError, WebSocketClosed, AttributeError):
            pass   # kopma, alma döngüsünde fark edilir

    def _heartbeat_loop(self):
        while not self._stop.wait(25):
            try:
                self._send_raw({"topic": "phoenix", "event": "heartbeat", "payload": {}, "ref": str(next(self._refs))})
            except (OSError, WebSocketClosed):
                return

    def _receive_loop(self):
        reason = B("Bağlantı kapandı.", "The connection closed.")
        try:
            while not self._stop.is_set():
                msg = json.loads(self.ws.recv())
                ev = msg.get("event")
                if ev == "broadcast":
                    inner = msg.get("payload", {}).get("payload")
                    if isinstance(inner, dict) and inner.get("To") in (None, self.client_id):
                        self.events.put(("message", inner))
                elif ev in ("phx_error", "phx_close") and msg.get("topic") == self.topic:
                    reason = B("Oda kanalı kapandı.", "The room channel closed.")
                    break
        except WebSocketClosed:
            reason = B("Sunucu bağlantıyı kapattı.", "The server closed the connection.")
        except (OSError, ValueError) as ex:
            reason = B("Bağlantı hatası: " + str(ex), "Connection error: " + str(ex))
        if not self._stop.is_set():
            self.events.put(("lost", reason))

    # ------------------------------------------------------------ arayüz tarafı

    def poll(self):
        """Ana iş parçacığında düzenli çağrılır: kuyruktaki olayları ilgili fonksiyonlara iletir."""
        while True:
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                return
            handler = {"connected": self.on_connected, "error": self.on_error,
                       "message": self.on_message, "lost": self.on_lost}[kind]
            if handler:
                if kind == "connected":
                    handler()
                else:
                    handler(data)

    def close(self, goodbye=None):
        """Oturumu kapatır. goodbye verilirse önce odaya bir veda mesajı gönderilir."""
        if goodbye is not None and self.ws and not self.ws.closed:
            self.send(goodbye)
            time.sleep(0.15)   # son mesajın gitmesi için kısa bekleme
        self._stop.set()
        if self.ws:
            self.ws.close()
