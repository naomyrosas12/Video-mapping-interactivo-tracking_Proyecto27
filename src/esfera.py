"""Esferas con textura giratoria e iluminación, anillos de Saturno, resplandores y estrellas."""
import math

import cv2
import numpy as np

from texturas import TH, TW

LUZ = np.array([-0.55, -0.45, 0.70], np.float32)
LUZ /= np.linalg.norm(LUZ)
AA = cv2.LINE_AA


class Esfera:
    def __init__(self, tex, R, atm=None, propia=False, sentido=1):
        self.tex, self.R, self.sentido = tex, R, sentido
        D = int(2 * R + 4)
        self.D = D
        c = (D - 1) / 2
        ys, xs = np.mgrid[0:D, 0:D].astype(np.float32)
        X, Y = (xs - c) / R, (ys - c) / R
        r2 = X * X + Y * Y
        dentro = (r2 <= 1.0).astype(np.float32)
        Z = np.sqrt(np.clip(1 - r2, 0, 1))
        lat, lon = np.arcsin(np.clip(Y, -1, 1)), np.arctan2(X, np.maximum(Z, 1e-6))
        self.v = ((lat / math.pi + 0.5) * (TH - 1)).astype(np.float32)
        self.u0 = ((lon / (2 * math.pi)) * TW + TW / 2).astype(np.float32)
        diff = np.clip(X * LUZ[0] + Y * LUZ[1] + Z * LUZ[2], 0, 1)
        sh = (0.62 + 0.38 * np.sqrt(Z)) if propia else (0.13 + 0.87 * diff ** 0.85)
        sh8 = np.clip(sh * dentro * 255, 0, 255).astype(np.uint8)
        self.sh3 = cv2.merge([sh8, sh8, sh8])
        self.rim = None
        if atm is not None:
            k = ((1 - Z) ** 2.6 * 0.85 * (0.3 + 0.7 * diff) * dentro)[:, :, None]
            self.rim = np.clip(k * np.array(atm, np.float32), 0, 255).astype(np.uint8)
        self.alpha = (np.clip((1 - np.sqrt(r2)) * R / 1.5, 0, 1) * 255).astype(np.uint8)

    def render(self, rot):
        mx = (self.u0 - self.sentido * rot * TW / (2 * math.pi)) % TW
        sp = cv2.remap(self.tex, mx, self.v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        col = cv2.multiply(sp, self.sh3, scale=1 / 255.0)
        if self.rim is not None:
            col = cv2.add(col, self.rim)
        out = np.empty((self.D, self.D, 4), np.uint8)
        out[:, :, :3] = col
        out[:, :, 3] = self.alpha
        return out


def glow_sprite(R, color_bgr, fuerza=0.9, curva=2.2):
    """Halo radial suave (BGRA) de radio R."""
    D = int(2 * R)
    ys, xs = np.mgrid[0:D, 0:D].astype(np.float32)
    r = np.sqrt((xs - D / 2) ** 2 + (ys - D / 2) ** 2) / R
    a = np.clip(1 - r, 0, 1) ** curva * fuerza
    out = np.empty((D, D, 4), np.uint8)
    out[:, :, :3] = color_bgr
    out[:, :, 3] = (a * 255).astype(np.uint8)
    return out


def estrella_sprite(R, color_bgr):
    """Estrella brillante con núcleo blanco, halo de color y rayos de difracción (BGRA)."""
    D = int(2 * R)
    ys, xs = np.mgrid[0:D, 0:D].astype(np.float32)
    x, y = (xs - D / 2) / R, (ys - D / 2) / R
    r = np.sqrt(x * x + y * y)
    nucleo = np.exp(-(r / 0.09) ** 2)
    halo = np.exp(-(r / 0.30) ** 1.4) * 0.75
    rayos = (np.exp(-np.abs(x) / 0.55) * np.exp(-(y / 0.018) ** 2) + np.exp(-np.abs(y) / 0.55) * np.exp(-(x / 0.018) ** 2)) * 0.9
    rayos *= np.clip(1 - r, 0, 1)
    a = np.clip(nucleo + halo + rayos, 0, 1)
    col = np.array(color_bgr, np.float32)[None, None, :] * (1 - nucleo[:, :, None]) + 255 * nucleo[:, :, None]
    out = np.empty((D, D, 4), np.uint8)
    out[:, :, :3] = np.clip(col, 0, 255)
    out[:, :, 3] = (a * 255).astype(np.uint8)
    return out


def anillos(R, ang=-16):
    """Anillos de Saturno: devuelve (capa trasera, capa delantera) en BGRA, centradas."""
    w, h = int(R * 5.2), int(R * 2.8)
    atras, frente = np.zeros((h, w, 4), np.uint8), np.zeros((h, w, 4), np.uint8)
    c = (w // 2, h // 2)
    bandas = [(1.28, 1.52, (150, 176, 198), 0.55), (1.55, 1.90, (186, 212, 232), 0.92),
              (1.97, 2.24, (164, 190, 212), 0.78), (2.27, 2.31, (150, 168, 184), 0.45)]
    for r0, r1, col, al in bandas:
        for r in np.arange(r0, r1, 0.012):
            ax, by = int(r * R), int(r * R * 0.30)
            colr = tuple(int(v * (0.9 + 0.1 * math.sin(r * 90))) for v in col) + (int(255 * al),)
            cv2.ellipse(atras, c, (ax, by), 0, 180, 360, colr, 2, AA)
            cv2.ellipse(frente, c, (ax, by), 0, 0, 180, colr, 2, AA)
    M = cv2.getRotationMatrix2D(c, ang, 1.0)
    return (cv2.warpAffine(atras, M, (w, h), flags=cv2.INTER_LINEAR), cv2.warpAffine(frente, M, (w, h), flags=cv2.INTER_LINEAR))


def superponer(dest, spr, cx, cy, escala=1.0, alpha=1.0):
    """Mezcla spr (BGRA) sobre dest (BGR) centrado en (cx, cy), con recorte en los bordes."""
    nw, nh = max(int(spr.shape[1] * escala), 2), max(int(spr.shape[0] * escala), 2)
    s = spr if (nw == spr.shape[1] and nh == spr.shape[0]) else cv2.resize(
        spr, (nw, nh), interpolation=cv2.INTER_AREA if escala < 1 else cv2.INTER_LINEAR)
    x0, y0 = int(cx - nw / 2), int(cy - nh / 2)
    dx0, dy0 = max(0, -x0), max(0, -y0)
    dx1, dy1 = nw - max(0, x0 + nw - dest.shape[1]), nh - max(0, y0 + nh - dest.shape[0])
    if dx1 <= dx0 or dy1 <= dy0:
        return
    roi = dest[y0 + dy0:y0 + dy1, x0 + dx0:x0 + dx1]
    s = s[dy0:dy1, dx0:dx1]
    a = np.ascontiguousarray(s[:, :, 3])
    if alpha < 0.999:
        a = cv2.convertScaleAbs(a, alpha=alpha)
    a3 = cv2.merge([a, a, a])
    fg = cv2.multiply(np.ascontiguousarray(s[:, :, :3]), a3, scale=1 / 255.0)
    bg = cv2.multiply(roi, cv2.bitwise_not(a3), scale=1 / 255.0)
    roi[:] = cv2.add(fg, bg)
