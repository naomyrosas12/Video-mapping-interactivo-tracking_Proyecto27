"""Entrada: la mano (MediaPipe) o el ratón (para probar sin cámara). Las dos producen un objeto Mano.
El punto de la mano es el CENTRO DE LA PALMA, y se convierte a coordenadas del lienzo con un Mapeo:
 - espejo (sin calibrar): la cámara apunta a ti, la imagen se voltea y el centro de la cámara cubre toda la pantalla;
 - calibrado: homografía cámara -> proyector (la mano se ve donde está físicamente sobre la superficie proyectada)."""
import math
from dataclasses import dataclass

import cv2
import numpy as np

from config import *


@dataclass
class Mano:
    presente: bool = False
    x: float = 0.0          # posición en el lienzo (0..W)
    y: float = 0.0          # (0..H)
    cerrada: bool = False   # puño cerrado = "agarrar"
    cam_x: float = 0.0      # centro de la palma en píxeles de la cámara
    cam_y: float = 0.0
    siguiente: bool = False  # eventos de teclado (respaldo)
    anterior: bool = False
    regresar: bool = False
    aceptar: bool = False


class Mapeo:
    def __init__(self, M=None):
        self.M = M              # homografía 3x3 cámara -> lienzo (None = modo espejo)

    @property
    def calibrado(self):
        return self.M is not None

    def aplicar(self, px, py, w, h):
        if self.M is not None:
            p = cv2.perspectiveTransform(np.array([[[px, py]]], np.float32), self.M)[0][0]
            return float(min(max(p[0], 0), W)), float(min(max(p[1], 0), H))
        x = min(max((px / w - MARGEN_X) / (1 - 2 * MARGEN_X), 0), 1) * W
        y = min(max((py / h - MARGEN_Y) / (1 - 2 * MARGEN_Y), 0), 1) * H
        return x, y


class DetectorMano:
    """MediaPipe Hands: puño = pocos dedos extendidos (con histéresis)."""

    DEDOS = ((8, 6), (12, 10), (16, 14), (20, 18))

    def __init__(self, complejidad=1):
        import mediapipe as mp
        self.mp = mp
        self.hands = mp.solutions.hands.Hands(max_num_hands=1, min_detection_confidence=0.6,
                                              min_tracking_confidence=0.5, model_complexity=complejidad)
        self.cerrada, self.cuenta, self.ult = False, 0, None

    def _extendidos(self, lm, w, h):
        def d(a, b):
            return math.hypot((a.x - b.x) * w, (a.y - b.y) * h)
        muneca = lm[0]
        return sum(d(lm[t], muneca) > 1.12 * d(lm[p], muneca) for t, p in self.DEDOS)

    def _palma(self, frame):
        res = self.hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if not res.multi_hand_landmarks:
            self.ult = None
            return None
        self.ult = res.multi_hand_landmarks[0]
        lm = self.ult.landmark
        h, w = frame.shape[:2]
        return (sum(lm[i].x for i in (0, 5, 9, 13, 17)) / 5 * w, sum(lm[i].y for i in (0, 5, 9, 13, 17)) / 5 * h), lm, w, h

    def punto_palma(self, frame):
        """Para calibrar: centro de la palma en píxeles de la cámara, o None."""
        r = self._palma(frame)
        return None if r is None else r[0]

    def procesar(self, frame, mapeo):
        r = self._palma(frame)
        if r is None:
            self.cerrada, self.cuenta = False, 0
            return Mano()
        (px, py), lm, w, h = r
        ext = self._extendidos(lm, w, h)
        candidato = self.cerrada
        if ext <= 1:
            candidato = True
        elif ext >= 3:
            candidato = False
        if candidato != self.cerrada:        # histéresis: se necesitan 2 cuadros seguidos para cambiar
            self.cuenta += 1
            if self.cuenta >= 2:
                self.cerrada, self.cuenta = candidato, 0
        else:
            self.cuenta = 0
        x, y = mapeo.aplicar(px, py, w, h)
        return Mano(True, x, y, self.cerrada, px, py)

    def dibujar(self, frame):
        if self.ult is not None:
            self.mp.solutions.drawing_utils.draw_landmarks(frame, self.ult, self.mp.solutions.hands.HAND_CONNECTIONS)


class Raton:
    """Prueba sin cámara: ratón = mano abierta; botón izquierdo = puño (arrastrar)."""

    def __init__(self, ventana):
        self.ventana, self.x, self.y, self.abajo, self.visto = ventana, W / 2, H / 2, False, False
        cv2.setMouseCallback(ventana, self._cb)

    def _cb(self, ev, x, y, flags, _):
        try:
            _, _, ww, hh = cv2.getWindowImageRect(self.ventana)
            sx, sy = (W / ww, H / hh) if ww > 0 and hh > 0 else (1, 1)
        except Exception:  # noqa: BLE001
            sx = sy = 1
        self.x, self.y, self.visto = x * sx, y * sy, True
        if ev == cv2.EVENT_LBUTTONDOWN:
            self.abajo = True
        elif ev == cv2.EVENT_LBUTTONUP:
            self.abajo = False

    def leer(self):
        return Mano(self.visto, self.x, self.y, self.abajo, self.x, self.y)
