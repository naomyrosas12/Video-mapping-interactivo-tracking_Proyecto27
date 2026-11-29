"""Texto con acentos y ñ (Pillow), con caché para que no cueste tiempo en cada cuadro."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config import ASSETS


class Texto:
    def __init__(self):
        d = ASSETS / "fonts"
        self.rutas = {False: d / "DejaVuSans.ttf", True: d / "DejaVuSans-Bold.ttf"}
        self.f, self.cache = {}, {}

    def fuente(self, tam, neg=False):
        k = (int(tam), neg)
        if k not in self.f:
            try:
                self.f[k] = ImageFont.truetype(str(self.rutas[neg]), int(tam))
            except Exception:  # noqa: BLE001
                self.f[k] = ImageFont.load_default()
        return self.f[k]

    def ancho(self, txt, tam, neg=False):
        return self.fuente(tam, neg).getlength(txt)

    def lineas(self, txt, tam, ancho, neg=False):
        out = []
        for par in txt.split("\n"):
            act = ""
            for w in par.split(" "):
                prueba = (act + " " + w).strip()
                if not act or self.ancho(prueba, tam, neg) <= ancho:
                    act = prueba
                else:
                    out.append(act)
                    act = w
            out.append(act)
        return out

    def _mask(self, txt, tam, neg):
        k = (txt, int(tam), neg)
        m = self.cache.get(k)
        if m is None:
            f = self.fuente(tam, neg)
            _, _, r, b = f.getbbox(txt)
            im = Image.new("L", (int(r) + 3, int(b) + 3), 0)
            ImageDraw.Draw(im).text((0, 0), txt, font=f, fill=255)
            m = np.asarray(im, np.float32) / 255.0
            if len(self.cache) > 900:
                self.cache.clear()
            self.cache[k] = m
        return m

    def poner(self, img, txt, x, y, tam=22, color=(255, 255, 255), neg=False, ancla="i", alpha=1.0):
        """Dibuja txt con su esquina superior izquierda en (x, y). ancla: i=izquierda, c=centro, d=derecha."""
        if not txt:
            return 0
        m = self._mask(txt, tam, neg)
        h, w = m.shape
        x = int(x - (w // 2 if ancla == "c" else w if ancla == "d" else 0))
        y = int(y)
        x0, y0, x1, y1 = max(0, x), max(0, y), min(img.shape[1], x + w), min(img.shape[0], y + h)
        if x1 <= x0 or y1 <= y0:
            return w
        a = m[y0 - y:y1 - y, x0 - x:x1 - x][:, :, None] * alpha
        roi = img[y0:y1, x0:x1]
        roi[:] = (roi * (1 - a) + np.array(color, np.float32) * a).astype(np.uint8)
        return w
