"""Bitácora automática (evidencia para A1 y A3): cada calibración, validación, prueba de quietud y ronda de prueba
queda fechada en CSV dentro de la carpeta bitacora/, con un resumen legible en registro_automatico.md.
Solo se guardan números y el nombre o alias que la persona aceptó dar. Nunca video."""
import csv
import datetime

from config import BITACORA_DIR

MD = BITACORA_DIR / "registro_automatico.md"

CAMPOS = {
    "calibraciones.csv": ["fecha", "metodo", "motivo", "err_cal_rms_px", "err_val_rms_px", "err_val_max_px", "ancho_cm",
                          "err_val_rms_cm", "err_val_max_cm", "captura"],
    "validaciones_vivo.csv": ["fecha", "persona", "x_objetivo", "y_objetivo", "err_px", "err_cm", "calibracion", "notas"],
    "jitter.csv": ["fecha", "persona", "jitter_crudo_px", "jitter_suave_px", "jitter_crudo_cm", "jitter_suave_cm", "muestras"],
    "rondas.csv": ["fecha", "persona", "distancia_m", "luz", "brillo_medio", "duracion_s", "fps_medio", "lat_media_ms",
                   "lat_p95_ms", "pct_deteccion", "aperturas", "deslizamientos", "planetas_movidos", "acomodos", "mapeo", "err_val_rms_cm",
                   "aviso_privacidad", "grabacion", "notas"],
    "latencias_fisicas.csv": ["fecha", "video", "fps_real", "repeticion", "cuadros", "latencia_ms", "notas"],
}


def _ahora():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _csv(nombre, fila):
    BITACORA_DIR.mkdir(exist_ok=True)
    ruta = BITACORA_DIR / nombre
    nuevo = not ruta.exists()
    campos = CAMPOS[nombre]
    with open(ruta, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        if nuevo:
            w.writeheader()
        w.writerow({k: ("" if fila.get(k) is None else fila.get(k)) for k in campos})


def _md(texto):
    BITACORA_DIR.mkdir(exist_ok=True)
    with open(MD, "a", encoding="utf-8") as f:
        f.write(texto + "\n")


def _r(x, d=1):
    return "" if x is None else round(float(x), d)


def registrar_calibracion(info, captura, motivo=""):
    fila = {"fecha": info["fecha"], "metodo": info["metodo"], "motivo": motivo, "captura": str(captura),
            "err_cal_rms_px": _r(info["err_cal_rms_px"]), "err_val_rms_px": _r(info["err_val_rms_px"]),
            "err_val_max_px": _r(info["err_val_max_px"]), "ancho_cm": info.get("ancho_cm"),
            "err_val_rms_cm": _r(info.get("err_val_rms_cm"), 2), "err_val_max_cm": _r(info.get("err_val_max_cm"), 2)}
    _csv("calibraciones.csv", fila)
    cm = f" ({fila['err_val_rms_cm']} cm)" if fila["err_val_rms_cm"] != "" else ""
    _md(f"\n### Calibración · {info['fecha']}\n- Método: {info['metodo']} · Motivo: {motivo or '(sin explicar)'}\n"
        f"- Error de validación (4 puntos independientes): RMS {fila['err_val_rms_px']} px{cm}; máximo {fila['err_val_max_px']} px\n"
        f"- Captura: `{captura}`")


def registrar_validacion(d):
    d = dict(d, fecha=_ahora())
    _csv("validaciones_vivo.csv", d)
    cm = f" = {_r(d.get('err_cm'), 2)} cm" if d.get("err_cm") is not None else ""
    _md(f"\n### Validación en vivo · {d['fecha']}\n- Persona: {d.get('persona') or '(sin nombre)'} · error {_r(d.get('err_px'))} px{cm}")


def registrar_jitter(d):
    d = dict(d, fecha=_ahora())
    _csv("jitter.csv", d)
    _md(f"\n### Prueba de quietud (jitter) · {d['fecha']}\n- Persona: {d.get('persona') or '(sin nombre)'} · "
        f"crudo {d.get('jitter_crudo_px')} px → suavizado {d.get('jitter_suave_px')} px ({d.get('muestras')} muestras)")


def registrar_ronda(d):
    d = dict(d, fecha=_ahora())
    _csv("rondas.csv", d)
    _md(f"\n### Ronda de prueba · {d['fecha']}\n- Persona: {d.get('persona')} · distancia {d.get('distancia_m')} m · "
        f"luz {d.get('luz')} (brillo medio {d.get('brillo_medio')})\n"
        f"- {d.get('duracion_s')} s · {d.get('fps_medio')} FPS · latencia de software media {d.get('lat_media_ms')} ms "
        f"(p95 {d.get('lat_p95_ms')} ms) · mano detectada en {d.get('pct_deteccion')} % de los cuadros\n"
        f"- Mapeo: {d.get('mapeo')} · aperturas {d.get('aperturas')} · deslizamientos {d.get('deslizamientos')} · "
        f"planetas movidos {d.get('planetas_movidos')} · acomodos {d.get('acomodos')}\n"
        f"- Aviso de privacidad mostrado: {d.get('aviso_privacidad')} · grabación: {d.get('grabacion')}\n"
        f"- Notas: {d.get('notas') or ''}")


def registrar_latencia_fisica(d):
    d = dict(d, fecha=_ahora())
    _csv("latencias_fisicas.csv", d)
