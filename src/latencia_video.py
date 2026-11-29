"""Mide la latencia FÍSICA (movimiento de la mano -> reacción en la proyección) con un video en cámara lenta.

1) Graba con el celular en cámara lenta (240 fps) un solo plano donde se vean TU MANO y la PROYECCIÓN.
   Con `python src/main.py --latencia` aparece un cuadro blanco arriba a la izquierda cuando el sistema detecta movimiento.
2) Mueve la mano de golpe 5 veces en el video.
3) python src/latencia_video.py video.mp4 --fps-real 240 --registrar --repeticion 1
   Selecciona con el mouse la zona de la MANO y luego la de la PROYECCIÓN (cursor o cuadro blanco). Enter confirma cada una.
4) Verifica a mano: cuenta los cuadros entre que empieza a moverse la mano y reacciona la proyección (1 cuadro = 1000/fps ms).
5) Repite 5 veces y usa --resumen para obtener media y rango.
"""
import argparse
import csv

import cv2
import numpy as np

import bitacora
from config import BITACORA_DIR


def seleccionar(frame, titulo):
    f = 1280 / frame.shape[1] if frame.shape[1] > 1280 else 1.0
    vista = cv2.resize(frame, None, fx=f, fy=f) if f != 1.0 else frame
    x, y, w, h = cv2.selectROI(titulo, vista, showCrosshair=False)
    cv2.destroyWindow(titulo)
    return int(x / f), int(y / f), int(w / f), int(h / f)


def actividad(zonas):
    g = [cv2.GaussianBlur(z, (5, 5), 0).astype(np.float32) for z in zonas]
    s = np.array([0.0] + [float(np.abs(g[i] - g[i - 1]).mean()) for i in range(1, len(g))])
    s = np.convolve(s, np.ones(3) / 3, mode="same")
    return (s - s.mean()) / (s.std() + 1e-9)


def desfase(s1, s2, max_lag):
    """Desfase (en cuadros) que maximiza la correlación entre la actividad de la mano y la de la proyección."""
    corr = [float(np.mean(s1[:len(s1) - l] * s2[l:])) if l else float(np.mean(s1 * s2)) for l in range(max_lag + 1)]
    return int(np.argmax(corr)), corr


def resumen():
    ruta = BITACORA_DIR / "latencias_fisicas.csv"
    if not ruta.exists():
        raise SystemExit("Aún no hay mediciones registradas (usa --registrar).")
    with open(ruta, encoding="utf-8-sig") as f:
        v = [float(r["latencia_ms"]) for r in csv.DictReader(f) if r["latencia_ms"]]
    print(f"Mediciones: {len(v)} | media {np.mean(v):.1f} ms | rango {min(v):.1f}–{max(v):.1f} ms | desviación {np.std(v):.1f} ms")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?")
    ap.add_argument("--fps-real", type=float, default=None, help="cuadros por segundo a los que GRABASTE (p. ej. 240)")
    ap.add_argument("--roi1", default=None, help="zona de la mano x,y,w,h (omite la selección con el mouse)")
    ap.add_argument("--roi2", default=None, help="zona de la proyección x,y,w,h")
    ap.add_argument("--max-ms", type=float, default=500)
    ap.add_argument("--registrar", action="store_true", help="guarda el resultado en bitacora/latencias_fisicas.csv")
    ap.add_argument("--repeticion", type=int, default=1)
    ap.add_argument("--notas", default="")
    ap.add_argument("--resumen", action="store_true", help="media y rango de las mediciones registradas")
    a = ap.parse_args()
    if a.resumen:
        return resumen()
    if not a.video:
        raise SystemExit("Indica el video: python src/latencia_video.py video.mp4 --fps-real 240")
    cap = cv2.VideoCapture(a.video)
    fps = a.fps_real or cap.get(cv2.CAP_PROP_FPS)
    ok, f0 = cap.read()
    if not ok:
        raise SystemExit("No se pudo leer el video")
    r1 = tuple(map(int, a.roi1.split(","))) if a.roi1 else seleccionar(f0, "1) Zona de la MANO")
    r2 = tuple(map(int, a.roi2.split(","))) if a.roi2 else seleccionar(f0, "2) Zona de la PROYECCION")
    z1, z2 = [], []
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    while True:
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        z1.append(g[r1[1]:r1[1] + r1[3], r1[0]:r1[0] + r1[2]])
        z2.append(g[r2[1]:r2[1] + r2[3], r2[0]:r2[0] + r2[2]])
    s1, s2 = actividad(z1), actividad(z2)
    mejor, corr = desfase(s1, s2, int(fps * a.max_ms / 1000))
    ms = mejor * 1000 / fps
    top = sorted(range(len(corr)), key=lambda i: -corr[i])[:3]
    print(f"Cuadros: {len(z1)} | fps real: {fps:g} | 1 cuadro = {1000 / fps:.2f} ms")
    print(f"Mejor desfase: {mejor} cuadros = {ms:.1f} ms (correlación {corr[mejor]:.2f})")
    print("Otros candidatos (cuadros): " + ", ".join(f"{i} ({corr[i]:.2f})" for i in top))
    print("VERIFICA A MANO: cuenta los cuadros entre que empieza a moverse la mano y reacciona la proyección.")
    if a.registrar:
        bitacora.registrar_latencia_fisica(dict(video=a.video, fps_real=fps, repeticion=a.repeticion, cuadros=mejor,
                                                latencia_ms=round(ms, 1), notas=a.notas))
        print("[Bitácora] medición registrada. Repite 5 veces y usa --resumen.")


if __name__ == "__main__":
    main()
