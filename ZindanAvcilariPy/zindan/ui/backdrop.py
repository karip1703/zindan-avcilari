"""Arka plan dokuları ve "sahte saydamlık".

Tkinter'de bir pencere parçası (çerçeve, yazı, düğme) saydam olamaz; her zaman kendi düz rengini boyar.
Oyun masasında duvar dokusunun her yerden görünmesi için şu yol izlenir:

- Dokuyu taşıyan parçaya (ör. oyun masası) bir "sahip" denir; dokuları ``make_holder`` ile verilir.
- Sahibin içindeki her tuval (Canvas) önce kendi altına dokunun tam kendi arkasına düşen parçasını çizer
  (``paint_under``). Böylece düğmenin köşeleri, yazıların arkası ve boşluklar duvarla kesintisiz görünür.
- Pencere büyüyüp küçüldükçe ya da parçalar yer değiştirdikçe doku parçalarının yeri güncellenir.

Dokular C# sürümünün tema kodu ile çizilmiş PNG resimleridir (resimler/ klasörü). Köşe süsleri saydam PNG'dir;
Tk saydam pikselleri alttaki duvarla karıştırarak çizer.
"""

import os
import tkinter as tk

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "resimler")
_images = {}


def image(name):
    """resimler/ klasöründen bir PNG (önbellekli). Bulunamazsa None."""
    if name not in _images:
        try:
            _images[name] = tk.PhotoImage(file=os.path.join(FOLDER, name + ".png"))
        except tk.TclError:
            _images[name] = None
    return _images[name]


def make_holder(widget, layers):
    """widget'ı doku sahibi yapar. layers: [(resim_adı, yerleşim)] — yerleşim: center / nw / ne."""
    widget._bd_layers = [(image(n), a) for n, a in layers if image(n) is not None]
    widget._bd_job = None
    widget.bind("<Configure>", lambda e: schedule(widget), add="+")
    return bool(widget._bd_layers)


def holder_of(w):
    """w'nun içinde durduğu en yakın doku sahibi (iletişim pencerelerinde aranmaz)."""
    while w is not None:
        if getattr(w, "_bd_layers", None):
            return w
        if isinstance(w, (tk.Toplevel, tk.Tk)):
            return None
        w = w.master
    return None


def _origins(holder):
    """Her katmanın sol üst köşesinin ekran koordinatı."""
    rx, ry = holder.winfo_rootx(), holder.winfo_rooty()
    w, h = holder.winfo_width(), holder.winfo_height()
    out = []
    for img, anchor in holder._bd_layers:
        iw, ih = img.width(), img.height()
        if anchor == "center":
            out.append((rx + (w - iw) // 2, ry + (h - ih) // 2))
        elif anchor == "ne":
            out.append((rx + w - iw, ry))
        else:
            out.append((rx, ry))
    return out


def _place(c, holder, origins=None):
    origins = origins or _origins(holder)
    rx, ry = c.winfo_rootx(), c.winfo_rooty()
    for i, (ox, oy) in enumerate(origins):
        c.coords(f"under{i}", c.canvasx(ox - rx), c.canvasy(oy - ry))


def paint_under(c):
    """Tuvalin en altına dokunun ona düşen parçasını çizer. Doku sahibi yoksa False döner."""
    c.delete("under")
    holder = holder_of(c)
    if holder is None:
        return False
    for i, (img, _) in enumerate(holder._bd_layers):
        c.create_image(0, 0, image=img, anchor="nw", tags=("under", f"under{i}"))
    c.tag_lower("under")
    _place(c, holder)
    if not getattr(c, "_bd_bound", False):
        c._bd_bound = True
        c.bind("<Configure>", lambda e: schedule(holder_of(c)), add="+")
    return True


def schedule(holder):
    """Doku parçalarının yerini kısa bir süre sonra (bir kez) günceller."""
    if holder is None or holder._bd_job is not None:
        return
    holder._bd_job = holder.after_idle(lambda: refresh(holder))


def refresh(holder):
    holder._bd_job = None
    if not holder.winfo_exists():
        return
    origins = _origins(holder)
    stack = [holder]
    while stack:
        w = stack.pop()
        if isinstance(w, tk.Canvas) and w.find_withtag("under0"):
            _place(w, holder, origins)
        for ch in w.winfo_children():
            if isinstance(ch, tk.Toplevel) or getattr(ch, "_bd_layers", None):
                continue          # iletişim penceresi ya da kendi dokusu olan iç sahip
            stack.append(ch)


class WallFrame(tk.Canvas):
    """İçine başka parçalar yerleştirilen, arkasında dokunun göründüğü çerçeve (tk.Frame yerine)."""

    def __init__(self, master, bg, **kw):
        kw.setdefault("width", 1)
        kw.setdefault("height", 1)
        super().__init__(master, bg=bg, highlightthickness=kw.pop("highlightthickness", 0), bd=0, **kw)
        paint_under(self)


class WallLabel(tk.Canvas):
    """Doku üstünde gölgeli yazı (tk.Label yerine). configure(text=..., fg=...) ile güncellenir."""

    def __init__(self, master, text="", fg="#E9DDC0", font=None, anchor="w", width=None, bg="#1B1813", lines=1):
        self._text, self._fg, self._font = text, fg, font
        self._anchor = anchor
        self._fixed_width = width
        self._min_lines = lines
        super().__init__(master, bg=bg, highlightthickness=0, bd=0, width=1, height=1)
        self._resize()
        self.bind("<Configure>", lambda e: self.draw(), add="+")
        self.draw()

    def configure(self, cnf=None, **kw):
        changed = False
        for key in ("text", "fg", "font"):
            if key in kw:
                setattr(self, "_" + key, kw.pop(key))
                changed = True
        result = super().configure(cnf, **kw) if (cnf or kw) else None
        if changed:
            self._resize()
            self.draw()
        return result

    config = configure

    def cget(self, key):
        if key in ("text", "fg", "font"):
            return getattr(self, "_" + key)
        return super().cget(key)

    def _resize(self):
        lines = (self._text or "").split("\n")
        h = max(self._min_lines, len(lines)) * self._font.metrics("linespace") + 6
        w = self._fixed_width or max(self._font.measure(s) for s in lines) + 10
        super().configure(width=w, height=h)

    def draw(self):
        self.delete("all")
        paint_under(self)
        if not self._text:
            return
        w = self.winfo_width() if self.winfo_width() > 1 else int(super().cget("width"))
        h = self.winfo_height() if self.winfo_height() > 1 else int(super().cget("height"))
        if self._anchor == "e":
            x, anchor, justify = w - 4, "e", "right"
        elif self._anchor == "center":
            x, anchor, justify = w / 2, "center", "center"
        else:
            x, anchor, justify = 4, "w", "left"
        self.create_text(x + 1, h / 2 + 1, text=self._text, font=self._font, fill="#000000", anchor=anchor, justify=justify)
        self.create_text(x, h / 2, text=self._text, font=self._font, fill=self._fg, anchor=anchor, justify=justify)
