"""Sadece Python'un kendi kütüphanesiyle yazılmış küçük bir WebSocket istemcisi (RFC 6455).

Oyunun ihtiyacı kadarını yapar: güvenli (wss://) bağlantı, metin mesajı gönderme/alma,
sunucunun ping'ine cevap verme ve bağlantıyı kapatma.
"""

import base64
import hashlib
import os
import socket
import ssl
import struct
import threading
from urllib.parse import urlsplit

_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


class WebSocketClosed(Exception):
    pass


class WebSocket:
    def __init__(self, url, timeout=15):
        u = urlsplit(url)
        host = u.hostname
        port = u.port or (443 if u.scheme == "wss" else 80)
        raw = socket.create_connection((host, port), timeout=timeout)
        if u.scheme == "wss":
            raw = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
        self.sock = raw
        self._buf = b""
        self._send_lock = threading.Lock()
        self.closed = False

        # --- el sıkışma (HTTP Upgrade)
        key = base64.b64encode(os.urandom(16)).decode()
        path = (u.path or "/") + ("?" + u.query if u.query else "")
        request = (f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                   f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(request.encode())
        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise WebSocketClosed("handshake")
            self._buf += chunk
        head, self._buf = self._buf.split(b"\r\n\r\n", 1)
        lines = head.decode("latin-1").split("\r\n")
        if " 101 " not in lines[0] + " ":
            raise WebSocketClosed(lines[0])
        expected = base64.b64encode(hashlib.sha1((key + _GUID).encode()).digest()).decode()
        headers = {k.strip().lower(): v.strip() for k, v in (ln.split(":", 1) for ln in lines[1:] if ":" in ln)}
        if headers.get("sec-websocket-accept") != expected:
            raise WebSocketClosed("bad accept key")
        self.sock.settimeout(None)

    # ------------------------------------------------------------ gönderme

    def _send_frame(self, opcode, payload):
        header = bytearray([0x80 | opcode])      # FIN + işlem kodu
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)              # istemciden giden çerçeveler maskelenir
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        mask = os.urandom(4)
        header += mask
        with self._send_lock:
            self.sock.sendall(bytes(header) + _apply_mask(payload, mask))

    def send(self, text):
        if self.closed:
            raise WebSocketClosed("closed")
        self._send_frame(0x1, text.encode("utf-8"))

    # ------------------------------------------------------------ alma

    def _read(self, n):
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise WebSocketClosed("connection lost")
            self._buf += chunk
        data, self._buf = self._buf[:n], self._buf[n:]
        return data

    def recv(self):
        """Bir sonraki metin mesajını bekler. Bağlantı kapanırsa WebSocketClosed fırlatır."""
        parts = []
        while True:
            b1, b2 = self._read(2)
            fin, opcode = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = _apply_mask(payload, mask)
            if opcode == 0x8:                    # kapat
                self.closed = True
                raise WebSocketClosed("closed by server")
            if opcode == 0x9:                    # ping → pong
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:                    # pong
                continue
            parts.append(payload)
            if fin:
                return b"".join(parts).decode("utf-8")

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self._send_frame(0x8, b"")
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def _apply_mask(data, mask):
    if not data:
        return data
    n = len(data)
    key = (mask * (n // 4 + 1))[:n]
    return (int.from_bytes(data, "big") ^ int.from_bytes(key, "big")).to_bytes(n, "big")
