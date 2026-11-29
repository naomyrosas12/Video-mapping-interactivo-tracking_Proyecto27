"""Métricas por cuadro (FPS y latencia de software por etapa) y resumen."""
import csv
import time

import numpy as np

from config import BITACORA_DIR


class Registro:
    COLS = ["t_s", "fps", "lat_total_ms", "t_mediapipe_ms", "t_escena_ms", "mano"]

    def __init__(self, ruta=None):
        d = BITACORA_DIR / "metricas"
        d.mkdir(parents=True, exist_ok=True)
        self.ruta = ruta or d / f"metricas_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        self.f = open(self.ruta, "w", newline="")
        self.w = csv.writer(self.f)
        self.w.writerow(self.COLS)
        self.t0 = time.perf_counter()
        self.lat, self.fps, self.mp, self.esc, self.mano = [], [], [], [], []

    def anotar(self, fps, lat, t_mp, t_esc, mano):
        self.w.writerow([round(time.perf_counter() - self.t0, 3), round(fps, 1), round(lat, 2), round(t_mp, 2),
                         round(t_esc, 2), int(mano)])
        self.lat.append(lat); self.fps.append(fps); self.mp.append(t_mp); self.esc.append(t_esc); self.mano.append(int(mano))

    def reciente(self, n=30):
        return float(np.mean(self.lat[-n:])) if self.lat else 0.0

    def resumen(self, calentamiento=10):
        if len(self.lat) <= calentamiento + 5:
            return None
        l = np.array(self.lat[calentamiento:])
        m = np.array(self.mano[calentamiento:])
        return dict(duracion_s=round(time.perf_counter() - self.t0), fps_medio=round(float(np.mean(self.fps[calentamiento:])), 1),
                    lat_media_ms=round(float(l.mean()), 1), lat_p95_ms=round(float(np.percentile(l, 95)), 1),
                    pct_deteccion=round(100 * float(m.mean())))

    def cerrar(self):
        self.f.close()
