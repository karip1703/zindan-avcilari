"""GitHub Releases üzerinden güncelleme (C# sürümündeki Updater ile aynı yol).

En son sürümü kontrol eder. Yeni bir sürüm varsa ZindanAvcilari.exe'yi indirir, çalışan exe'nin yerine koyar
ve programı yeniden başlatır. Windows çalışan bir exe'nin silinmesine izin vermez ama yeniden adlandırılmasına
izin verir: eski exe ".old" olur, yenisi asıl adı alır. Eski dosya bir sonraki açılışta silinir.

Sadece paketlenmiş exe'de (PyInstaller) çalışır; kaynak koddan çalışırken güncelleme git ile yapılır.
"""

import json
import os
import subprocess
import sys
import urllib.request

from . import __version__
from .lang import B

REPO_ID = 1483501579                 # deponun GitHub numarası (depo adı değişse de çalışır)
ASSET_NAME = "ZindanAvcilari.exe"
LATEST_API = f"https://api.github.com/repositories/{REPO_ID}/releases/latest"


def parse_version(text):
    """'v1.6.0' → (1, 6, 0). Okunamazsa None."""
    try:
        parts = [int(x) for x in text.strip().lstrip("vV").split(".")]
    except ValueError:
        return None
    return tuple((parts + [0, 0, 0])[:3])


CURRENT = parse_version(__version__)
CURRENT_TEXT = "v" + __version__


def is_frozen():
    """Paketlenmiş exe olarak mı çalışıyor?"""
    return bool(getattr(sys, "frozen", False))


def _request(url, accept=None, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": f"ZindanAvcilari-Guncelleyici/{__version__}"})
    if accept:
        req.add_header("Accept", accept)
    return urllib.request.urlopen(req, timeout=timeout)


class Release:
    def __init__(self, version, tag, url):
        self.version, self.tag, self.url = version, tag, url

    @property
    def is_newer(self):
        return self.version > CURRENT


def get_latest():
    """En son yayınlanan sürüm. Bağlantı yoksa ya da sürüm okunamazsa hata fırlatır (iki dilli metin)."""
    with _request(LATEST_API, "application/vnd.github+json") as r:
        data = json.load(r)
    tag = data.get("tag_name") or ""
    version = parse_version(tag)
    if version is None:
        raise ValueError(B("Sürüm numarası okunamadı: " + tag, "Couldn't read the version number: " + tag))
    url = next((a.get("browser_download_url") for a in data.get("assets") or []
                if (a.get("name") or "").lower() == ASSET_NAME.lower()), None)
    if not url:
        raise ValueError(B("Sürümde indirilecek exe bulunamadı.", "The release has no exe to download."))
    return Release(version, tag, url)


def download_and_restart(release, progress=None):
    """Yeni exe'yi indirir, çalışan exe ile yer değiştirir ve yenisini başlatır. progress(yüzde ya da -1)."""
    exe = sys.executable
    folder = os.path.dirname(exe)
    new_path = os.path.join(folder, os.path.splitext(os.path.basename(exe))[0] + ".new")
    old_path = exe + ".old"

    with _request(release.url, timeout=60) as r, open(new_path, "wb") as f:
        total = int(r.headers.get("Content-Length") or -1)
        done, last = 0, None
        while True:
            chunk = r.read(81920)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            pct = done * 100 // total if total > 0 else -1
            if progress and pct != last:
                last = pct
                progress(pct)
    if os.path.getsize(new_path) < 1_000_000:
        os.remove(new_path)
        raise ValueError(B("İndirilen dosya eksik görünüyor, güncelleme iptal edildi.",
                           "The downloaded file looks incomplete; the update was cancelled."))

    if os.path.exists(old_path):
        os.remove(old_path)
    os.rename(exe, old_path)
    try:
        os.rename(new_path, exe)
    except OSError:
        os.rename(old_path, exe)      # olmazsa eski exe'yi geri koy
        raise
    # yeni exe, bu programın açtığı geçici klasörü değil kendi dosyalarını kullansın
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([exe], env=env, close_fds=True,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))


def cleanup_old():
    """Önceki güncellemeden kalan eski exe'yi siler (açılışta çağrılır)."""
    if not is_frozen():
        return
    try:
        old = sys.executable + ".old"
        if os.path.exists(old):
            os.remove(old)
    except OSError:
        pass   # eski süreç hâlâ kapanıyor olabilir; bir sonraki açılışta silinir
