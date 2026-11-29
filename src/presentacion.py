"""Presentación animada (6 diapositivas) basada en Sistema_Solar_Interactivo.pptx.
Explica qué hace el sistema. Se cambia de diapositiva deslizando la mano.
Cada diapositiva anima su contenido al aparecer (escalonado) y mantiene animaciones vivas mientras se muestra."""
import math
from collections import deque

import cv2
import numpy as np

from config import EQUIPO, INSTITUCION

AA = cv2.LINE_AA
# Colores en BGR (OpenCV)
BLANCO = (255, 255, 255)
TEXTO = (236, 228, 220)
GRIS = (212, 196, 180)
ORO = (70, 200, 255)
AZUL = (255, 196, 92)
VIOL = (255, 140, 140)
NAR = (60, 143, 247)
VERDE = (176, 224, 111)
ROJO = (110, 110, 240)
CARD = (78, 34, 22)
OSCURO = (40, 20, 14)


def _e(u):
    """Entrada suave (ease-out cúbico), u en 0..1."""
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def _back(u):
    """Entrada con pequeño rebote."""
    u = min(max(u, 0.0), 1.0)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def _ap(ts, delay, dur=0.55):
    return _e((ts - delay) / dur)


def _k(col, f):
    """Oscurece/aclara un color."""
    return tuple(int(min(255, max(0, c * f))) for c in col)


def _pt(x, y):
    return (int(round(x)), int(round(y)))


class Presentacion:
    N = 6

    def __init__(self, txt):
        self.txt = txt
        self._t0, self._vis = {}, {}
        self._masc, self._glow = {}, {}
        self.hist = {"fps": deque(maxlen=70), "lat": deque(maxlen=70)}
        self._ult_h = -1.0

    def dibujar(self, img, i, dx=0, info=None, t=0.0):
        # tiempo local de la diapositiva: se reinicia cada vez que vuelve a aparecer
        if i not in self._t0 or t - self._vis.get(i, -9.0) > 0.25:
            self._t0[i] = t
        self._vis[i] = t
        ts = max(0.0, t - self._t0[i])
        getattr(self, f"_s{i + 1}")(img, int(dx), info or {}, t, ts)

    # ======================================================================== ayudas de dibujo
    def _capa(self, img, caja, a, fn):
        """Dibuja fn() y lo mezcla con lo que había debajo con opacidad a (solo dentro de caja)."""
        if a <= 0.01:
            return
        x1, y1, x2, y2 = caja
        x1, y1, x2, y2 = max(0, int(x1)), max(0, int(y1)), min(img.shape[1], int(x2)), min(img.shape[0], int(y2))
        if x2 <= x1 or y2 <= y1:
            return
        if a >= 0.995:
            fn()
            return
        ref = img[y1:y2, x1:x2].copy()
        fn()
        roi = img[y1:y2, x1:x2]
        roi[:] = cv2.addWeighted(roi, a, ref, 1 - a, 0)

    def _mascaras(self, w, h, r):
        k = (w, h, r)
        m = self._masc.get(k)
        if m is None:
            s = 3

            def rr(inset):
                im = np.zeros((h * s, w * s), np.uint8)
                x0 = y0 = inset * s
                x1, y1 = w * s - 1 - inset * s, h * s - 1 - inset * s
                rad = max(1, (r - inset) * s)
                cv2.rectangle(im, (x0 + rad, y0), (x1 - rad, y1), 255, -1)
                cv2.rectangle(im, (x0, y0 + rad), (x1, y1 - rad), 255, -1)
                for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad), (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
                    cv2.circle(im, (cx, cy), rad, 255, -1)
                return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

            ext, inn = rr(0), rr(2)
            m = (ext[:, :, None], np.clip(ext - inn, 0, 1)[:, :, None])
            if len(self._masc) > 60:
                self._masc.clear()
            self._masc[k] = m
        return m

    def _tarjeta(self, img, x1, y1, x2, y2, borde, brillo=0.0, r=14, col=CARD, relleno=0.80):
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        w, h = x2 - x1, y2 - y1
        mf, mb = self._mascaras(w, h, r)
        ix1, iy1, ix2, iy2 = max(0, x1), max(0, y1), min(img.shape[1], x2), min(img.shape[0], y2)
        if ix2 <= ix1 or iy2 <= iy1:
            return
        sl = (slice(iy1 - y1, iy2 - y1), slice(ix1 - x1, ix2 - x1))
        mf, mb = mf[sl], mb[sl]
        roi = img[iy1:iy2, ix1:ix2].astype(np.float32)
        fill = np.array(col, np.float32) * (1 - 0.10 * brillo) + np.array(borde, np.float32) * (0.10 * brillo)
        roi = roi * (1 - relleno * mf) + fill * (relleno * mf)
        fb = 0.55 + 0.45 * brillo
        roi = roi * (1 - fb * mb) + np.array(borde, np.float32) * (fb * mb)
        img[iy1:iy2, ix1:ix2] = np.clip(roi, 0, 255).astype(np.uint8)

    def _brillo(self, img, cx, cy, R, col, k=1.0):
        g = self._glow.get(R)
        if g is None:
            yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
            g = np.exp(-(xx * xx + yy * yy) / (2 * (R / 2.4) ** 2))[:, :, None]
            self._glow[R] = g
        cx, cy = int(cx), int(cy)
        x1, y1, x2, y2 = cx - R, cy - R, cx + R + 1, cy + R + 1
        ix1, iy1, ix2, iy2 = max(0, x1), max(0, y1), min(img.shape[1], x2), min(img.shape[0], y2)
        if ix2 <= ix1 or iy2 <= iy1:
            return
        gs = g[iy1 - y1:iy2 - y1, ix1 - x1:ix2 - x1]
        roi = img[iy1:iy2, ix1:ix2].astype(np.float32)
        img[iy1:iy2, ix1:ix2] = np.clip(roi + gs * np.array(col, np.float32) * k, 0, 255).astype(np.uint8)

    def _titulo(self, img, texto, dx, ts, sub=None):
        e = _ap(ts, 0.05, 0.6)
        self.txt.poner(img, texto, 90 + dx - (1 - e) * 50, 48, 46, BLANCO, True, alpha=e)
        ancho = int(120 * _ap(ts, 0.3, 0.6))
        if ancho > 0:
            cv2.rectangle(img, (90 + dx, 112), (90 + dx + ancho, 116), ORO, -1)
        if sub:
            self.txt.poner(img, sub, 90 + dx, 128, 22, ORO, alpha=_ap(ts, 0.4, 0.6))

    def _num(self, img, cx, cy, n, col, t, ritmo=0.0, r=20, tam=20):
        ph = (t * 0.7 + ritmo) % 1.0                       # onda que se expande
        cv2.circle(img, _pt(cx, cy), int(r + 4 + 16 * ph), _k(col, (1 - ph) ** 1.5 * 0.9), 2, AA)
        cv2.circle(img, _pt(cx, cy), r, col, -1, AA)
        self.txt.poner(img, n, cx, cy - tam * 0.62, tam, OSCURO, True, "c")

    # ======================================================================== iconos animados
    def _icono(self, img, cx, cy, tipo, col, t, r=26, p=1.0):
        cx, cy = int(cx), int(cy)
        cv2.circle(img, (cx, cy), r, _k(col, 0.28), -1, AA)
        cv2.circle(img, (cx, cy), r, col, 2, AA)

        def P(x, y):
            return (cx + int(round(x)), cy + int(round(y)))

        def poly(pts, grosor=2, cerrado=False):
            cv2.polylines(img, [np.array([P(*q) for q in pts], np.int32)], cerrado, col, grosor, AA)

        def relleno(pts, c=col):
            cv2.fillPoly(img, [np.array([P(*q) for q in pts], np.int32)], c, AA)

        if tipo == "rayo":
            relleno([(3, -13), (-7, 2), (-1, 2), (-4, 13), (8, -3), (2, -3)])
        elif tipo == "camara":
            cv2.rectangle(img, P(-12, -7), P(4, 7), col, 2, AA)
            relleno([(4, 0), (12, -6), (12, 6)])
            cv2.circle(img, P(-6, 0), 3, _k(ROJO, 0.55 + 0.45 * math.sin(t * 5)), -1, AA)
        elif tipo == "regla":
            poly([(-10, -11), (-10, 10), (11, 10)])
            for q in (-4, 2, 8):
                cv2.line(img, P(-10, q), P(-6, q), col, 1, AA)
            cv2.circle(img, P(2, -2), int(3 + 2 * (0.5 + 0.5 * math.sin(t * 4))), col, 1, AA)
            cv2.circle(img, P(2, -2), 1, col, -1, AA)
        elif tipo == "onda":
            amp = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 1.4))
            poly([(x, 8 * amp * math.sin(x * 0.55 + t * 6)) for x in range(-12, 13)])
        elif tipo == "sol":
            cv2.circle(img, P(0, 0), 5, col, -1, AA)
            for k in range(8):
                a = k * math.pi / 4 + t * 0.9
                cv2.line(img, P(9 * math.cos(a), 9 * math.sin(a)), P(13 * math.cos(a), 13 * math.sin(a)), col, 2, AA)
        elif tipo == "laptop":
            cv2.rectangle(img, P(-11, -9), P(11, 3), col, 2, AA)
            cv2.line(img, P(-15, 8), P(15, 8), col, 2, AA)
            if int(t * 2) % 2 == 0:
                cv2.line(img, P(-5, -3), P(-1, -3), col, 2, AA)
        elif tipo == "nocara":
            cv2.circle(img, P(0, 0), 11, col, 2, AA)
            cv2.line(img, P(-9, -9), P(9, 9), col, 2, AA)
        elif tipo == "check":
            d = p * 28.0
            a, b, c = (-9, 1), (-3, 8), (10, -8)
            if d <= 9:
                f = d / 9.0
                cv2.line(img, P(*a), P(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), col, 3, AA)
            else:
                f = min(1.0, (d - 9) / 19.0)
                cv2.line(img, P(*a), P(*b), col, 3, AA)
                cv2.line(img, P(*b), P(b[0] + (c[0] - b[0]) * f, b[1] + (c[1] - b[1]) * f), col, 3, AA)
        elif tipo == "doc":
            poly([(-8, -11), (3, -11), (8, -6), (8, 11), (-8, 11)], 2, True)
            for q in (-2, 3, 7):
                cv2.line(img, P(-4, q), P(4, q), col, 1, AA)
        elif tipo == "puno":
            sx = 3 * math.sin(t * 3)
            for k in range(3):
                cv2.line(img, P(-17 + sx - k * 2, -5 + k * 5), P(-12 + sx, -5 + k * 5), _k(col, 0.5), 1, AA)
            cv2.circle(img, P(sx + 2, 0), 9, ORO, -1, AA)
            cv2.circle(img, P(sx + 2, 0), 13, BLANCO, 1, AA)
        elif tipo == "planeta":
            a = t * 2.2
            cv2.ellipse(img, P(0, 0), (13, 8), 0, 0, 360, _k(col, 0.5), 1, AA)
            cv2.circle(img, P(0, 0), 3, ORO, -1, AA)
            px, py = 13 * math.cos(a), 8 * math.sin(a)
            cv2.circle(img, P(px, py), 5, col, -1, AA)
            cv2.circle(img, P(px, py), 9, BLANCO, 1, AA)
        elif tipo == "reloj":
            ang = ((t % 3.0) / 3.0) * 360
            cv2.circle(img, P(0, 0), 13, _k(col, 0.45), 1, AA)
            cv2.ellipse(img, P(0, 0), (13, 13), 0, -90, -90 + ang, col, 3, AA)
            cv2.circle(img, P(0, 0), 2, col, -1, AA)
        elif tipo == "swipe":
            sx = 6 * math.sin(t * 3)
            cv2.arrowedLine(img, P(11 + sx, -5), P(-11 + sx, -5), col, 2, AA, tipLength=0.4)
            cv2.arrowedLine(img, P(-11 - sx, 6), P(11 - sx, 6), col, 2, AA, tipLength=0.4)
        elif tipo == "boton":
            ph = (t * 1.2) % 1.0
            cv2.circle(img, P(-3, -3), int(3 + 13 * ph), _k(col, (1 - ph) * 0.9), 1, AA)
            relleno([(-4, -10), (-4, 8), (0, 4), (4, 11), (7, 9), (3, 3), (9, 3)], BLANCO)

    def _mini(self, img, k, cx, cy, col, t):
        """Pequeñas animaciones de la diapositiva 2."""
        if k == 0:                                           # el cursor sigue a la mano
            for j in range(7, 0, -1):
                tt = t - j * 0.05
                x, y = cx + 22 * math.sin(tt * 1.7), cy + 14 * math.sin(tt * 2.3 + 1)
                cv2.circle(img, _pt(x, y), 4, _k(col, 0.5 * (1 - j / 8.0)), -1, AA)
            x, y = cx + 22 * math.sin(t * 1.7), cy + 14 * math.sin(t * 2.3 + 1)
            cv2.circle(img, _pt(x, y), 11, BLANCO, 2, AA)
            cv2.circle(img, _pt(x, y), 3, BLANCO, -1, AA)
        elif k == 1:                                         # planetas en órbita
            cv2.circle(img, (cx, cy), 28, _k(col, 0.4), 1, AA)
            cv2.circle(img, (cx, cy), 15, _k(col, 0.4), 1, AA)
            cv2.circle(img, (cx, cy), 6, col, -1, AA)
            for r, w, c in ((15, 2.2, BLANCO), (28, 1.2, AZUL)):
                cv2.circle(img, _pt(cx + r * math.cos(t * w), cy + r * math.sin(t * w)), 4, c, -1, AA)
        elif k == 2:                                         # el planeta cambia de órbita
            cv2.circle(img, (cx, cy), 28, _k(col, 0.35), 1, AA)
            cv2.circle(img, (cx, cy), 14, _k(col, 0.35), 1, AA)
            cv2.circle(img, (cx, cy), 4, ORO, -1, AA)
            u = 0.5 - 0.5 * math.cos(t * 1.1)
            r = 14 + 14 * u
            x, y = cx + r * math.cos(t * 1.8), cy + r * math.sin(t * 1.8)
            cv2.circle(img, _pt(x, y), 5, col, -1, AA)
            cv2.circle(img, _pt(x, y), 9, BLANCO, 1, AA)
        else:                                                # mano abierta 3 s
            ang = ((t % 3.0) / 3.0) * 360
            cv2.circle(img, (cx, cy), 24, _k(col, 0.4), 2, AA)
            cv2.ellipse(img, (cx, cy), (24, 24), 0, -90, -90 + ang, col, 4, AA)
            self.txt.poner(img, "3 s", cx, cy - 11, 18, BLANCO, True, "c")

    def _orbitas(self, img, cx, cy, ts, t, anillos, sol_r, demora=0.3, estela=16):
        """Sistema solar decorativo: órbitas que se dibujan, Sol que late, planetas con estela."""
        for n, (r, w, col, rad, fase) in enumerate(anillos):
            u = _e((ts - demora - 0.22 * n) / 0.9)
            if u > 0:
                cv2.ellipse(img, (cx, cy), (r, r), 0, -90, -90 + 360 * u, (175, 112, 92), 1, AA)
        e0 = _ap(ts, demora - 0.1, 0.8)
        pulso = 1 + 0.06 * math.sin(t * 2.2)
        if e0 > 0:
            self._brillo(img, cx, cy, int(sol_r * 4.2), (40, 150, 230), 0.55 * e0 * pulso)
            cv2.circle(img, (cx, cy), int(sol_r * 1.45 * e0 * pulso), (70, 110, 150), 2, AA)
            cv2.circle(img, (cx, cy), int(sol_r * _back((ts - demora + 0.1) / 0.8) * pulso), (90, 205, 255), -1, AA)
        for n, (r, w, col, rad, fase) in enumerate(anillos):
            u = _back((ts - demora - 0.7 - 0.2 * n) / 0.6)
            if u <= 0:
                continue
            a = t * w + fase
            da = 0.05 * (1.0 + 0.5 * w)
            for j in range(1, estela + 1):                  # estela que se desvanece
                a1, a2 = a - (j - 1) * da, a - j * da
                cv2.line(img, _pt(cx + r * math.cos(a1), cy + r * math.sin(a1)),
                         _pt(cx + r * math.cos(a2), cy + r * math.sin(a2)), _k(col, (1 - j / (estela + 1.0)) ** 1.8), 2, AA)
            px, py = cx + r * math.cos(a), cy + r * math.sin(a)
            self._brillo(img, px, py, int(rad * 3), col, 0.35 * min(1, u))
            cv2.circle(img, _pt(px, py), max(1, int(rad * u)), col, -1, AA)
            if n == 2 and u >= 1:                           # una luna
                cv2.circle(img, _pt(px + 17 * math.cos(t * 3.2), py + 17 * math.sin(t * 3.2)), 3, BLANCO, -1, AA)

    # ======================================================================== diapositivas
    def _s1(self, img, dx, info, t, ts):
        self._orbitas(img, 930 + dx, 380, ts, t, [
            (70, 0.9, (190, 190, 190), 5, 4.0), (130, 0.6, (140, 190, 236), 8, 2.2),
            (200, 0.4, (255, 190, 70), 9, 3.6), (280, 0.25, (60, 90, 220), 7, 0.4)], 30)
        # estrella fugaz cada 6 s
        u = (t % 6.0) / 0.9
        if u < 1 and ts > 1.0:
            hx, hy = 1250 - 430 * u + dx, 40 + 250 * u
            for j in range(10):
                f = j / 10.0
                cv2.line(img, _pt(hx + j * 11, hy - j * 6.4), _pt(hx + (j + 1) * 11, hy - (j + 1) * 6.4),
                         _k(BLANCO, (1 - f) * 0.9 * math.sin(math.pi * u)), 2, AA)
        # textos
        self.txt.poner(img, " ".join("PROYECTO #27"), 90 + dx, 146, 18, ORO, True, alpha=_ap(ts, 0.1))
        for txt_, y, col, t0 in (("Sistema solar", 190, BLANCO, 0.3), ("interactivo", 270, ORO, 1.1)):
            prog = min(1.0, max(0.0, (ts - t0) / 0.8))
            n = int(len(txt_) * prog)
            if n > 0:
                w = self.txt.poner(img, txt_[:n], 90 + dx, y, 70, col, True)
                if prog < 1.0 or (ts - t0 - 0.8) < 1.0:
                    if int(ts * 3) % 2 == 0 or prog < 1.0:
                        cv2.rectangle(img, (90 + dx + w, y + 8), (90 + dx + w + 5, y + 68), col, -1)
        self.txt.poner(img, "Un sistema que se controla con la mano", 90 + dx, 372 + (1 - _ap(ts, 1.9)) * 14, 26, TEXTO, alpha=_ap(ts, 1.9))
        for n, s in enumerate(("Proyecto #27 · Video mapping interactivo + tracking",
                               f"Fundamentos de Inteligencia Artificial · {INSTITUCION}")):
            self.txt.poner(img, s, 90 + dx, 430 + 32 * n, 22, GRIS, alpha=_ap(ts, 2.3 + 0.2 * n))
        nombres = ["Aguilar Bello Rogerio", "Marin Flor Julissa", "Rosas Toriz Erandy Naomy"]
        w_eq = self.txt.ancho("Equipo: ", 22)
        self.txt.poner(img, "Equipo:", 90 + dx, 498, 22, GRIS, alpha=_ap(ts, 2.7))
        for n, s in enumerate(nombres):
            self.txt.poner(img, s, 90 + dx + w_eq, 498 + 30 * n, 22, TEXTO, alpha=_ap(ts, 2.7 + 0.2 * n))

    def _s2(self, img, dx, info, t, ts):
        self._titulo(img, "¿Qué hace el sistema?", dx, ts)
        cards = [("1", "Sigue tu mano", "Una cámara convierte tu mano en un cursor sobre la proyección, sin tocar nada.", AZUL),
                 ("2", "Planetas en órbita", "El sistema solar está en movimiento: los planetas giran en sus órbitas alrededor del Sol.", ORO),
                 ("3", "Cambia su órbita", "Con el puño sostienes un planeta, lo llevas a otra órbita y ves cuánto duraría ahora su año.", NAR),
                 ("4", "Descubre más", "Con la mano abierta 3 segundos sobre un planeta, una estrella o una constelación aparece su información.", VERDE)]
        w, h = 540, 172
        for k, (n, tit, desc, col) in enumerate(cards):
            x, y = (90, 650)[k % 2] + dx, (165, 357)[k // 2]
            a = _ap(ts, 0.5 + 0.2 * k, 0.6)
            dy = int((1 - a) * 36)

            def dib(x=x, y=y + dy, n=n, tit=tit, desc=desc, col=col, k=k):
                self._tarjeta(img, x, y, x + w, y + h, col, 0.5 + 0.5 * math.sin(t * 1.6 + k * 1.3))
                self._num(img, x + 36, y + 38, n, col, t, k * 0.25)
                self.txt.poner(img, tit, x + 70, y + 22, 27, BLANCO, True)
                self._mini(img, k, x + w - 62, y + 42, col, t)
                yy = y + 76
                for ln in self.txt.lineas(desc, 19, w - 50):
                    self.txt.poner(img, ln, x + 24, yy, 19, TEXTO)
                    yy += 26
            self._capa(img, (x - 6, y - 6, x + w + 6, y + h + 44), a, dib)

    def _s3(self, img, dx, info, t, ts):
        self._titulo(img, "Cómo se usa", dx, ts, "Todo con una sola mano frente a la cámara")
        filas = [("puno", NAR, "Puño en el vacío", "Arrastrar el mapa: cierra el puño y mueve la mano"),
                 ("planeta", AZUL, "Puño sobre un planeta", "Sostenerlo y llevarlo a otra órbita; al abrir la mano se acomoda"),
                 ("reloj", ORO, "Mano abierta 3 segundos", "Ver la información de un planeta, estrella o constelación"),
                 ("swipe", VERDE, "Deslizar la mano", "Siguiente o anterior (izquierda o derecha), también en esta presentación"),
                 ("boton", VIOL, "Botones del mapa", "Vista general, Acomodar sistema y Presentación: mano abierta 1 segundo")]
        for k, (ic, col, tit, desc) in enumerate(filas):
            y = 176 + k * 84
            a = _ap(ts, 0.5 + 0.2 * k, 0.6)
            ox = int((1 - a) * 90)

            def dib(y=y, ic=ic, col=col, tit=tit, desc=desc, k=k, ox=ox):
                x = 130 + dx + ox
                self._icono(img, x, y + 24, ic, col, t + k * 0.4, 28)
                self.txt.poner(img, tit, 200 + dx + ox, y, 25, BLANCO, True)
                self.txt.poner(img, desc, 200 + dx + ox, y + 34, 20, GRIS)
                cv2.line(img, (200 + dx + ox, y + 70), (200 + dx + ox + int(900 * _ap(ts, 0.9 + 0.2 * k, 0.9)), y + 70), (90, 60, 45), 1, AA)
            self._capa(img, (60 + dx, y - 8, 1260 + dx, y + 80), a, dib)

    def _s4(self, img, dx, info, t, ts):
        self._titulo(img, "Cómo funciona", dx, ts, "De la cámara al proyector")
        cajas = [("Cámara", "640×480 a unos 30 cuadros por segundo", AZUL),
                 ("MediaPipe Hands", "Detecta 21 puntos de la mano (modelo entrenado por el equipo)", VIOL),
                 ("Palma y gesto", "Centro de la palma; puño o mano abierta", VERDE),
                 ("Calibración", "Homografía cámara → proyector, validada en cm", ORO),
                 ("Filtro One-Euro", "Quita el temblor sin retrasar el movimiento", NAR),
                 ("Escena", "Órbitas, 3 segundos, deslizar; en pantalla completa", ROJO)]
        w, h, gap, ys = 330, 118, 55, (180, 318)
        pos = [(90 + dx + (k % 3) * (w + gap), ys[k // 3]) for k in range(6)]
        cy = [p[1] + h // 2 for p in pos]
        ymid = (ys[0] + h + ys[1]) // 2

        # recorrido del dato (cuadros y tramos) y cuál se ilumina
        cx3, cx4 = pos[2][0] + w // 2, pos[3][0] + w // 2
        tramos = {0: [(pos[0][0] + w, cy[0]), (pos[1][0], cy[1])], 1: [(pos[1][0] + w, cy[1]), (pos[2][0], cy[2])],
                  2: [(cx3, ys[0] + h), (cx3, ymid), (cx4, ymid), (cx4, ys[1])],
                  3: [(pos[3][0] + w, cy[3]), (pos[4][0], cy[4])], 4: [(pos[4][0] + w, cy[4]), (pos[5][0], cy[5])]}
        sec = []
        for k in range(6):
            sec.append(("c", k, 0.55))
            if k < 5:
                sec.append(("g", k, 0.9 if k == 2 else 0.45))
        sec.append(("p", 0, 1.3))
        total = sum(s[2] for s in sec)
        brillo = [0.0] * 6
        paquete = None
        if ts > 2.2:
            ct = (ts - 2.2) % total
            for tipo, k, dur in sec:
                if ct < dur:
                    u = ct / dur
                    if tipo == "c":
                        brillo[k] = math.sin(math.pi * u)
                    elif tipo == "g":
                        paquete = (tramos[k], u)
                    break
                ct -= dur

        # conectores
        a_con = _ap(ts, 1.4, 0.8)
        if a_con > 0:
            for k in (0, 1, 3, 4):
                p0, p1 = tramos[k]
                cv2.line(img, _pt(*p0), _pt(*p1), _k(ORO, 0.35 * a_con), 2, AA)
                mx, my = (p0[0] + p1[0]) // 2, p0[1]
                cv2.polylines(img, [np.array([(mx - 4, my - 9), (mx + 5, my), (mx - 4, my + 9)], np.int32)], False, _k(ORO, a_con), 3, AA)
            pts = tramos[2]
            for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
                L = max(1.0, math.hypot(xb - xa, yb - ya))
                for q in range(0, int(L), 10):
                    f1, f2 = q / L, min(L, q + 5) / L
                    cv2.line(img, _pt(xa + (xb - xa) * f1, ya + (yb - ya) * f1), _pt(xa + (xb - xa) * f2, ya + (yb - ya) * f2),
                             _k(ORO, 0.35 * a_con), 2, AA)
        for k, (tit, desc, col) in enumerate(cajas):
            x, y = pos[k]
            a = _ap(ts, 0.5 + 0.17 * k, 0.55)
            dy = int((1 - a) * 30)

            def dib(x=x, y=y + dy, k=k, tit=tit, desc=desc, col=col):
                self._tarjeta(img, x, y, x + w, y + h, col, brillo[k])
                self._num(img, x + 28, y + 30, str(k + 1), col, t, k * 0.17, 16, 17)
                self.txt.poner(img, tit, x + 54, y + 17, 21, BLANCO, True)
                yy = y + 58
                for ln in self.txt.lineas(desc, 17, w - 32):
                    self.txt.poner(img, ln, x + 16, yy, 17, GRIS)
                    yy += 23
            self._capa(img, (x - 6, y - 6, x + w + 6, y + h + 36), a, dib)
        if paquete:                                         # el dato viaja por el tramo
            pts, u = paquete
            largos = [math.hypot(b[0] - a_[0], b[1] - a_[1]) for a_, b in zip(pts[:-1], pts[1:])]
            for off, f in ((0.0, 1.0), (0.04, 0.55), (0.08, 0.3), (0.12, 0.15)):
                d = max(0.0, u - off) * sum(largos)
                for (a_, b), L in zip(zip(pts[:-1], pts[1:]), largos):
                    if d <= L:
                        px, py = a_[0] + (b[0] - a_[0]) * d / L, a_[1] + (b[1] - a_[1]) * d / L
                        break
                    d -= L
                else:
                    px, py = pts[-1]
                if off == 0.0:
                    self._brillo(img, px, py, 22, ORO, 0.9)
                cv2.circle(img, _pt(px, py), 6 if off == 0.0 else 4, _k(BLANCO, f), -1, AA)

        # Sobre la IA
        a = _ap(ts, 1.7, 0.7)
        bx1, by1, bx2, by2 = 90 + dx, 462, 1190 + dx, 572

        def dib_ia():
            self._tarjeta(img, bx1, by1 + int((1 - a) * 24), bx2, by2 + int((1 - a) * 24), (140, 125, 110), 0.0, 14, (60, 40, 25), 0.6)
            yy = by1 + int((1 - a) * 24)
            self.txt.poner(img, "Sobre la IA", bx1 + 22, yy + 12, 20, ORO, True)
            for j, ln in enumerate(self.txt.lineas("MediaPipe Hands es un modelo de aprendizaje supervisado con datos etiquetados. "
                                                   "El equipo sí lo entrenó, además calibra el sistema y mide su desempeño.", 18, 850)):
                self.txt.poner(img, ln, bx1 + 22, yy + 44 + j * 25, 18, TEXTO)
            # mini red neuronal que se activa
            capas = [(bx2 - 150, 3), (bx2 - 98, 4), (bx2 - 46, 2)]
            nodos = [[(x, yy + 55 + (j - (n - 1) / 2.0) * 20) for j in range(n)] for x, n in capas]
            for c in range(2):
                for p0 in nodos[c]:
                    for p1 in nodos[c + 1]:
                        cv2.line(img, _pt(*p0), _pt(*p1), (120, 90, 70), 1, AA)
            for c, lista in enumerate(nodos):
                for j, (nx, ny) in enumerate(lista):
                    act = max(0.0, math.sin(t * 2.4 - c * 0.9 - j * 0.35)) ** 2
                    cv2.circle(img, _pt(nx, ny), 5, _k(AZUL, 0.35 + 0.65 * act), -1, AA)
        self._capa(img, (bx1 - 6, by1 - 6, bx2 + 6, by2 + 34), a, dib_ia)

    def _s5(self, img, dx, info, t, ts):
        self._titulo(img, "Qué medimos", dx, ts, "Los números son del equipo, medidos en el montaje")
        if t - self._ult_h > 0.12:
            self.hist["fps"].append(float(info.get("fps", 0)))
            self.hist["lat"].append(float(info.get("lat", 0)))
            self._ult_h = t
        items = [("rayo", AZUL, "Latencia de software", "De la captura a la pantalla (tecla m)"),
                 ("camara", VIOL, "Latencia física", "Video a 240 fps contando cuadros (latencia_video.py)"),
                 ("regla", NAR, "Error de calibración", "En cm: 4 puntos de validación y validación en vivo (tecla v)"),
                 ("onda", VERDE, "Jitter", "Prueba de quietud (tecla j), sin filtro y con filtro"),
                 ("sol", ORO, "Luz y personas", "Rondas con luz alta y baja, y personas distintas")]
        for k, (ic, col, tit, desc) in enumerate(items):
            y = 172 + k * 74
            a = _ap(ts, 0.5 + 0.18 * k, 0.6)
            ox = int((1 - a) * 70)

            def dib(y=y, ic=ic, col=col, tit=tit, desc=desc, k=k, ox=ox):
                self._icono(img, 128 + dx + ox, y + 24, ic, col, t + k * 0.3, 25)
                self.txt.poner(img, tit, 176 + dx + ox, y, 23, BLANCO, True)
                self.txt.poner(img, desc, 176 + dx + ox, y + 30, 17, GRIS)
            self._capa(img, (60 + dx, y - 6, 820 + dx, y + 62), a, dib)
        tarjetas = [("FPS", float(info.get("fps", 0)), "{:.0f}", ORO, "fps"),
                    ("Latencia (software)", float(info.get("lat", 0)), "{:.0f} ms", AZUL, "lat"),
                    ("Calibración", info.get("cal", "—"), None, VERDE, None)]
        for k, (tit, val, fmt, col, hk) in enumerate(tarjetas):
            x, y = 850 + dx, 172 + k * 118
            a = _ap(ts, 0.9 + 0.2 * k, 0.6)
            e = _ap(ts, 1.2 + 0.2 * k, 1.0)

            def dib(x=x, y=y + int((1 - a) * 30), tit=tit, val=val, fmt=fmt, col=col, hk=hk, k=k, e=e):
                self._tarjeta(img, x, y, x + 350, y + 104, col, 0.4 + 0.4 * math.sin(t * 1.8 + k))
                self.txt.poner(img, tit, x + 175, y + 9, 17, GRIS, False, "c")
                if fmt:
                    s, tam, yy = fmt.format(val * e), 38, y + 32
                else:
                    s = str(val)
                    tam = 38 if len(s) < 12 else 19
                    yy = y + (32 if tam == 38 else 44)
                self.txt.poner(img, s, x + 175, yy, tam, col, True, "c")
                if hk and len(self.hist[hk]) > 3:                 # mini gráfica en vivo
                    d = np.array(self.hist[hk], np.float32)
                    lo, hi = float(d.min()), float(d.max())
                    span = max(hi - lo, 1e-3, 0.15 * max(abs(hi), 1.0))
                    pts = [(x + 24 + 302 * j / (len(d) - 1.0), y + 96 - 14 * (v - lo) / span) for j, v in enumerate(d)]
                    cv2.polylines(img, [np.array([_pt(*q) for q in pts], np.int32)], False, _k(col, 0.8), 1, AA)
                    cv2.circle(img, _pt(*pts[-1]), 3, col, -1, AA)
            self._capa(img, (x - 6, y - 6, x + 356, y + 140), a, dib)
        a = _ap(ts, 1.9, 0.6)
        r = 4 + int(2 * (0.5 + 0.5 * math.sin(t * 4)))
        if a > 0:
            cv2.circle(img, (1002 + dx, 546), r, _k(ROJO, a), -1, AA)
            self.txt.poner(img, "en vivo", 1014 + dx, 537, 16, GRIS, alpha=a)
            self.txt.poner(img, "Se muestran durante la demostración", 1025 + dx, 561, 14, GRIS, False, "c", alpha=a * 0.8)

    def _s6(self, img, dx, info, t, ts):
        self._titulo(img, "Privacidad y ética", dx, ts)
        filas = [("laptop", VERDE, "Todo se procesa en esta computadora: no se envían imágenes a internet."),
                 ("nocara", VERDE, "Sin grabación activa no se guardan fotos ni video de las personas, y no se reconocen rostros."),
                 ("check", VERDE, "Participar es voluntario. Grabar solo con consentimiento y con el indicador rojo en pantalla."),
                 ("doc", VERDE, "El aviso completo está en AVISO_DE_PRIVACIDAD.md.")]
        for k, (ic, col, s) in enumerate(filas):
            y = 160 + k * 88
            d0 = 0.5 + 0.35 * k
            a = _ap(ts, d0, 0.6)
            ox = int((1 - a) * 70)

            def dib(y=y, ic=ic, col=col, s=s, k=k, ox=ox, d0=d0):
                self._icono(img, 128 + dx + ox, y + 24, ic, col, t + k * 0.5, 26, p=_e((ts - d0 - 0.4) / 0.6))
                yy = y
                for ln in self.txt.lineas(s, 24, 650):
                    self.txt.poner(img, ln, 186 + dx + ox, yy, 24, TEXTO)
                    yy += 32
            self._capa(img, (60 + dx, y - 8, 880 + dx, y + 80), a, dib)
        # sistema solar de adorno
        self._orbitas(img, 1040 + dx, 390, ts, t, [(60, 0.9, (190, 190, 190), 5, 1.0), (105, 0.55, (255, 190, 70), 8, 3.4),
                                                 (150, 0.35, (60, 90, 220), 7, 5.0)], 22, 0.6, 12)
        g = _back((ts - 2.2) / 0.7)
        if g > 0:
            self.txt.poner(img, "Gracias", 90 + dx, 506 + (1 - g) * 50, 52, ORO, True, alpha=min(1.0, g))
            w = self.txt.ancho("Gracias", 52, True)
            cv2.line(img, (90 + dx, 570), (90 + dx + int(w * _ap(ts, 2.6, 0.7)), 570), ORO, 3, AA)
            for j in range(5):                              # chispas junto a "Gracias"
                ph = (t * 0.9 + j * 0.37) % 1.0
                sx, sy = 90 + dx + w + 20 + 26 * j, 520 + 14 * math.sin(j * 2.1) - 18 * ph
                cv2.circle(img, _pt(sx, sy), 2, _k(ORO, math.sin(math.pi * ph)), -1, AA)
