"""Texturas procedurales (sin descargar imágenes): mapas equirectangulares 512x256 con costura continua."""
import cv2
import numpy as np

TW, TH = 512, 256


def fbm(seed, octs=5, base=4, persist=0.55):
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros((TH, TW), np.float32), 1.0, 0.0
    for o in range(octs):
        gw = base * 2 ** o
        g = rng.random((max(2, gw // 2), gw)).astype(np.float32)
        up = cv2.resize(np.tile(g, (1, 3)), (TW * 3, TH), interpolation=cv2.INTER_CUBIC)[:, TW:2 * TW]
        out += amp * up
        tot += amp
        amp *= persist
    out /= tot
    out = (out - out.min()) / (out.max() - out.min() + 1e-9)
    return out


def pal(n, stops):
    pos = [s[0] for s in stops]
    cols = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(n, pos, cols[:, k]) for k in (2, 1, 0)], axis=-1).astype(np.float32)  # RGB -> BGR


def _mancha(img, u, v, ax, ay, bgr, alpha=0.85, blur=9, ang=0):
    capa = np.zeros((TH, TW), np.float32)
    cv2.ellipse(capa, (int(u * TW), int(v * TH)), (ax, ay), ang, 0, 360, 1.0, -1, cv2.LINE_AA)
    capa = cv2.GaussianBlur(capa, (0, 0), blur)[:, :, None] * alpha
    img[:] = img * (1 - capa) + np.array(bgr, np.float32) * capa


LAT = np.linspace(-1, 1, TH, dtype=np.float32)[:, None]


def _bandas(n, nb, dist, stops, fino=0.12, seed=0):
    fase = LAT * np.pi * nb + dist * (n - 0.5)
    b = 0.5 + 0.5 * np.sin(fase)
    b = (1 - fino) * b + fino * fbm(seed + 1, 6, 8)
    return pal(np.clip(b, 0, 1), stops)


def generar(nombre):
    if nombre == "mercurio":
        img = pal(fbm(11, 6, 4, 0.6), [(0, (68, 66, 64)), (0.5, (128, 123, 116)), (1, (188, 182, 172))])
        rng = np.random.default_rng(12)
        for _ in range(150):
            cx, cy, r = int(rng.integers(0, TW)), int(rng.integers(10, TH - 10)), int(rng.integers(3, 15))
            m = np.zeros((TH, TW), np.uint8)
            cv2.circle(m, (cx, cy), r, 255, -1)
            rim = np.zeros((TH, TW), np.uint8)
            cv2.circle(rim, (cx, cy), r, 255, 1)
            img[m > 0] *= 0.86
            img[rim > 0] *= 1.22
    elif nombre == "venus":
        n = 0.6 * fbm(21, 5, 3, 0.6) + 0.4 * fbm(22, 4, 6)
        img = pal(n, [(0, (160, 112, 52)), (0.5, (214, 168, 92)), (1, (246, 218, 152))])
    elif nombre == "tierra":
        ln = fbm(31, 6, 3, 0.55)
        thr = np.quantile(ln, 0.68)
        mar = pal(np.clip(ln / thr, 0, 1), [(0, (6, 24, 82)), (0.6, (16, 62, 150)), (1, (36, 110, 190))])
        alt = np.clip((ln - thr) / (1 - thr + 1e-9), 0, 1)
        sec = fbm(32, 4, 4)
        tierra = pal(np.clip(0.55 * alt + 0.45 * sec, 0, 1),
                     [(0, (38, 108, 40)), (0.45, (92, 138, 58)), (0.75, (160, 134, 84)), (1, (214, 208, 198))])
        k = np.clip((ln - thr) * 60, 0, 1)[:, :, None]
        img = mar * (1 - k) + tierra * k
        hielo = np.clip((np.abs(LAT) - 0.84 + 0.05 * (fbm(33, 4, 8) - 0.5)) * 14, 0, 1)[:, :, None]
        img = img * (1 - hielo) + 245 * hielo
        nub = np.clip((fbm(34, 5, 4, 0.6) - 0.60) * 3.6, 0, 0.8)[:, :, None]
        img = img * (1 - nub) + 250 * nub
    elif nombre == "marte":
        img = pal(fbm(41, 6, 4, 0.58), [(0, (104, 44, 26)), (0.5, (172, 82, 44)), (1, (220, 142, 90))])
        osc = np.clip((fbm(42, 4, 3) - 0.55) * 4, 0, 0.55)[:, :, None]
        img *= (1 - osc * 0.55)
        cap = np.clip((np.abs(LAT) - 0.92) * 40, 0, 1)[:, :, None] * 0.9
        img = img * (1 - cap) + 245 * cap
    elif nombre == "jupiter":
        n = fbm(51, 5, 3, 0.6)
        img = _bandas(n, 6.5, 3.2, [(0, (140, 88, 58)), (0.35, (196, 148, 105)), (0.65, (234, 214, 184)), (1, (176, 122, 82))], 0.16, 52)
        _mancha(img, 0.62, 0.64, 34, 17, (45, 78, 178), 0.9, 6)
        _mancha(img, 0.62, 0.64, 46, 25, (110, 140, 205), 0.25, 10)
    elif nombre == "saturno":
        n = fbm(61, 4, 3, 0.55)
        img = _bandas(n, 5, 1.1, [(0, (170, 138, 90)), (0.5, (214, 188, 138)), (1, (238, 222, 184))], 0.08, 62)
    elif nombre == "urano":
        n = fbm(71, 3, 2, 0.5)
        img = _bandas(n, 3, 0.6, [(0, (118, 194, 200)), (1, (172, 230, 234))], 0.05, 72)
        img *= (1 + 0.12 * (LAT ** 2))[:, :, None]
    elif nombre == "neptuno":
        n = fbm(81, 5, 3, 0.55)
        img = pal(n, [(0, (22, 46, 148)), (0.5, (44, 84, 206)), (1, (84, 134, 236))])
        _mancha(img, 0.30, 0.60, 30, 14, (110, 30, 15), 0.8, 5)
        str_ = np.clip((fbm(82, 5, 6) - 0.68) * 4, 0, 0.7) * np.exp(-((LAT + 0.28) / 0.25) ** 2)
        img = img * (1 - str_[:, :, None]) + 245 * str_[:, :, None]
    elif nombre == "pluton":
        img = pal(fbm(91, 6, 4, 0.6), [(0, (92, 68, 54)), (0.5, (158, 128, 104)), (1, (214, 194, 170))])
        _mancha(img, 0.40, 0.52, 52, 38, (205, 220, 235), 0.85, 8)
    elif nombre == "sol":
        n = fbm(101, 6, 6, 0.6)
        img = pal(n, [(0, (214, 88, 10)), (0.5, (250, 164, 30)), (1, (255, 236, 142))])
        rng = np.random.default_rng(102)
        for _ in range(7):
            _mancha(img, rng.random(), 0.25 + 0.5 * rng.random(), int(rng.integers(6, 14)), int(rng.integers(4, 9)), (8, 30, 100), 0.7, 3)
    else:
        raise ValueError(nombre)
    return np.clip(img, 0, 255).astype(np.uint8)
