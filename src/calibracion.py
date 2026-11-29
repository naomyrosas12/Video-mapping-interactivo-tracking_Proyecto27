"""Calibración cámara -> proyector (homografía). 9 puntos ajustan la matriz y 4 puntos DISTINTOS la validan:
el error de validación es el error real de precisión (el de los 9 puntos solo dice qué tan bien se ajustó el modelo).
Dos métodos: por clics (geometría cámara-proyector) y por mano (con el centro de tu palma, igual que en el uso real)."""
import datetime
import json

import cv2
import numpy as np

from config import *

AA, FONT = cv2.LINE_AA, cv2.FONT_HERSHEY_SIMPLEX


def puntos_calibracion(margen=0.1):
    xs, ys = [margen * W, W / 2, (1 - margen) * W], [margen * H, H / 2, (1 - margen) * H]
    return np.array([[x, y] for y in ys for x in xs], np.float32)


def puntos_validacion():
    return np.array([[0.3 * W, 0.3 * H], [0.7 * W, 0.3 * H], [0.3 * W, 0.7 * H], [0.7 * W, 0.7 * H]], np.float32)


def _lienzo(x, y, validacion, prog=0.0, ok=False, texto=""):
    img = np.zeros((H, W, 3), np.uint8)
    cv2.circle(img, (int(x), int(y)), 38, (255, 255, 255), -1, AA)
    cv2.circle(img, (int(x), int(y)), 9, (0, 200, 0) if validacion else (0, 0, 255), -1, AA)
    if prog > 0:
        cv2.ellipse(img, (int(x), int(y)), (58, 58), 0, -90, -90 + 360 * prog, (0, 255, 255), 7, AA)
    if ok:
        cv2.circle(img, (int(x), int(y)), 66, (0, 255, 0), 7, AA)
    if texto:
        cv2.putText(img, texto, (30, H - 30), FONT, 0.8, (200, 200, 200), 2, AA)
    return img


def calibrar_clics(cap, ventana, ancho_cm=None):
    """Clic sobre cada punto proyectado, tal como se ve en la ventana 'Camara' (u = deshacer, ESC = cancelar)."""
    cal, val = puntos_calibracion(), puntos_validacion()
    obj, clicks, ult = np.vstack([cal, val]), [], None

    def on_mouse(ev, x, y, *_):
        if ev == cv2.EVENT_LBUTTONDOWN and len(clicks) < len(obj):
            clicks.append((x, y))

    cv2.namedWindow("Camara")
    cv2.setMouseCallback("Camara", on_mouse)
    while len(clicks) < len(obj):
        i = len(clicks)
        txt = f"Calibracion {i + 1}/{len(cal)}" if i < len(cal) else f"Validacion {i + 1 - len(cal)}/{len(val)}"
        cv2.imshow(ventana, _lienzo(obj[i][0], obj[i][1], i >= len(cal)))
        ok, frame = cap.read()
        if not ok:
            continue
        ult = frame.copy()
        vis = frame.copy()
        for cx, cy in clicks:
            cv2.circle(vis, (cx, cy), 5, (0, 255, 0), -1)
        cv2.putText(vis, txt + " - clic en el punto (u=deshacer, ESC=salir)", (10, 25), FONT, 0.55, (0, 255, 255), 2)
        cv2.imshow("Camara", vis)
        k = cv2.waitKey(30) & 0xFF
        if k == 27:
            cv2.destroyWindow("Camara")
            return None, None, None
        if k == ord("u") and clicks:
            clicks.pop()
    cv2.destroyWindow("Camara")
    return _ajustar(np.array(clicks, np.float32), cal, val, ancho_cm, "clics", ult)


def calibrar_mano(cap, det, ventana, ancho_cm=None, n_estable=20, tol=15):
    """Pon el CENTRO DE TU PALMA sobre cada punto proyectado y quédate quieto hasta que se llene el anillo amarillo.
    Usa siempre la misma mano, cerca de la superficie. u = rehacer el último, ESC = cancelar."""
    cal, val = puntos_calibracion(), puntos_validacion()
    obj = np.vstack([cal, val])
    pts, buf, pausa, ult = [], [], 0, None
    cv2.namedWindow("Camara")
    while len(pts) < len(obj):
        i = len(pts)
        x, y = obj[i]
        txt = (f"Calibracion {i + 1}/{len(cal)}" if i < len(cal) else f"Validacion {i + 1 - len(cal)}/{len(val)}")
        cv2.imshow(ventana, _lienzo(x, y, i >= len(cal), min(1.0, len(buf) / n_estable), pausa > 0,
                                    txt + " - centro de la palma sobre el punto y quieto"))
        ok, frame = cap.read()
        if not ok:
            continue
        ult = frame.copy()
        p = None
        if pausa > 0:
            pausa -= 1
            buf = []
        else:
            p = det.punto_palma(frame)
            p = None if p is None else np.array(p, np.float64)
            if p is None:
                buf = []
            elif buf and np.linalg.norm(p - np.median(buf, axis=0)) > tol:
                buf = [p]
            else:
                buf.append(p)
                if len(buf) >= n_estable:
                    pts.append(np.median(buf, axis=0))
                    buf, pausa = [], 15
        vis = frame.copy()
        for q in pts:
            cv2.circle(vis, (int(q[0]), int(q[1])), 5, (0, 255, 0), -1)
        if p is not None:
            cv2.circle(vis, (int(p[0]), int(p[1])), 9, (0, 255, 255), 2)
        cv2.putText(vis, txt + " (u=rehacer, ESC=salir)", (10, 25), FONT, 0.5, (0, 255, 255), 2)
        cv2.imshow("Camara", vis)
        k = cv2.waitKey(1) & 0xFF
        if k == 27:
            cv2.destroyWindow("Camara")
            return None, None, None
        if k == ord("u") and pts:
            pts.pop(); buf, pausa = [], 0
    cv2.destroyWindow("Camara")
    return _ajustar(np.array(pts, np.float32), cal, val, ancho_cm, "mano", ult)


def _ajustar(pts, cal, val, ancho_cm, metodo, ult):
    """Matriz con los primeros 9 puntos, validación con los 4 restantes y captura de evidencia."""
    obj, n = np.vstack([cal, val]), len(cal)
    M, _ = cv2.findHomography(pts[:n], cal, cv2.RANSAC, 5.0)
    if M is None:
        print("[Calibración] No se pudo calcular la matriz: repite con los puntos bien colocados.")
        return None, None, None

    def reproy(p):
        return cv2.perspectiveTransform(p.reshape(-1, 1, 2), M).reshape(-1, 2)

    e_cal, e_val = np.linalg.norm(reproy(pts[:n]) - cal, axis=1), np.linalg.norm(reproy(pts[n:]) - val, axis=1)
    rms = lambda e: float(np.sqrt((e ** 2).mean()))  # noqa: E731
    cm_px = (ancho_cm / W) if ancho_cm else None
    ch, cw = (ult.shape[:2] if ult is not None else (CAM_H, CAM_W))
    info = {"metodo": metodo, "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "H": M.tolist(),
            "cam": [cw, ch], "proy": [W, H], "ancho_cm": ancho_cm,
            "err_cal_rms_px": rms(e_cal), "err_val_rms_px": rms(e_val), "err_val_max_px": float(e_val.max()),
            "err_val_rms_cm": rms(e_val) * cm_px if cm_px else None,
            "err_val_max_cm": float(e_val.max()) * cm_px if cm_px else None}
    print(f"[Calibración] ajuste (9 puntos): RMS {info['err_cal_rms_px']:.1f} px")
    print(f"[Calibración] VALIDACIÓN (4 puntos independientes): RMS {info['err_val_rms_px']:.1f} px | máx {info['err_val_max_px']:.1f} px")
    if cm_px:
        print(f"[Calibración] error de validación: RMS {info['err_val_rms_cm']:.2f} cm | máx {info['err_val_max_cm']:.2f} cm "
              f"(ancho real {ancho_cm:.0f} cm)")
    # captura: con la imagen de la cámara solo en el método de clics (ahí no hay personas en escena); por mano, solo un diagrama
    base = ult.copy() if (metodo == "clics" and ult is not None) else np.full((ch, cw, 3), 25, np.uint8)
    esperados = cv2.perspectiveTransform(obj.reshape(-1, 1, 2), np.linalg.inv(M)).reshape(-1, 2)
    for i, (c, e) in enumerate(zip(pts, esperados)):
        cv2.circle(base, (int(c[0]), int(c[1])), 6, (0, 255, 0), -1)
        cv2.drawMarker(base, (int(e[0]), int(e[1])), (0, 0, 255), cv2.MARKER_CROSS, 16, 2)
        cv2.putText(base, str(i + 1), (int(c[0]) + 8, int(c[1]) - 8), FONT, 0.5, (0, 255, 255), 1)
    resumen = f"{info['fecha']} | {metodo} | val RMS {info['err_val_rms_px']:.1f}px" + (f" = {info['err_val_rms_cm']:.2f}cm" if cm_px else "")
    cv2.putText(base, resumen, (10, 20), FONT, 0.5, (0, 255, 255), 1)
    return M, info, base


def guardar(info):
    with open(CAL_FILE, "w") as f:
        json.dump(info, f, indent=2)


def cargar():
    if not CAL_FILE.exists():
        return None, None
    with open(CAL_FILE) as f:
        info = json.load(f)
    return np.array(info["H"], np.float64), info
