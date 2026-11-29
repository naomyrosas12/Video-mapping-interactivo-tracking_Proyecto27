"""Sistema solar interactivo controlado con la mano (Proyecto #27: video mapping interactivo + tracking).

Uso básico
  python src/main.py --ventana --preview            prueba en ventana (modo espejo, sin calibrar)
  python src/main.py --mouse --ventana              sin cámara: ratón = mano, clic izquierdo = puño

Con proyector / segundo monitor (calibrado: la mano se ve donde está sobre la superficie proyectada)
  python src/main.py --monitor 1920,0 --calibrar-mano --ancho-cm 150     calibra con tu palma y arranca
  python src/main.py --monitor 1920,0 --calibrar --ancho-cm 150          calibra con clics y arranca
  python src/main.py --monitor 1920,0 --persona Ana --distancia 1.5 --luz alta     ronda registrada en la bitácora
  python src/main.py --latencia                      marcador de movimiento para medir la latencia con video en cámara lenta
  python src/main.py --presentacion                  abre directamente la presentación (se cambia de diapositiva deslizando la mano)

Teclas: q/ESC salir | d o → siguiente | a o ← anterior | b regresar | Enter aceptar el aviso | p ver cámara
        g vista general/cercana | r acomodar el sistema | o pausar órbitas | n presentación
        c recalibrar (clics) | h recalibrar (mano) | v validación en vivo | j prueba de quietud (jitter)
        f suavizado ON/OFF | m métricas en pantalla | x cancelar prueba"""
import argparse
import time
from datetime import datetime

import cv2
import numpy as np

import bitacora
import calibracion
from config import *
from escena import Escena
from manos import DetectorMano, Mano, Mapeo, Raton
from metricas import Registro

VENT = "Sistema solar"
IZQ, DER = {2424832, 65361, 81}, {2555904, 65363, 83}

ap = argparse.ArgumentParser()
ap.add_argument("--camara", type=int, default=CAM_ID)
ap.add_argument("--monitor", default="0,0", help="posición x,y del monitor donde se abre la ventana")
ap.add_argument("--ventana", action="store_true", help="no usar pantalla completa")
ap.add_argument("--mouse", action="store_true", help="probar con el ratón en lugar de la cámara")
ap.add_argument("--preview", action="store_true", help="mostrar la cámara con la mano detectada")
ap.add_argument("--rapido", action="store_true", help="modelo de mano más ligero (menos preciso)")
ap.add_argument("--espejo", action="store_true", help="modo espejo sin calibración (aunque exista calibracion.json)")
ap.add_argument("--calibrar", action="store_true", help="calibrar con clics")
ap.add_argument("--calibrar-mano", action="store_true", help="calibrar con el centro de tu palma")
ap.add_argument("--ancho-cm", type=float, default=None, help="ancho real del área proyectada, para dar el error en cm")
ap.add_argument("--persona", default=None, help="nombre o alias de quien prueba: registra la ronda en la bitácora")
ap.add_argument("--distancia", type=float, default=None, help="distancia persona-cámara en metros")
ap.add_argument("--luz", choices=["alta", "media", "baja"], default=None)
ap.add_argument("--notas", default="")
ap.add_argument("--presentacion", action="store_true", help="abre la presentación al iniciar (después del aviso)")
ap.add_argument("--latencia", action="store_true", help="muestra un marcador de movimiento para medir la latencia")
ap.add_argument("--sin-suavizado", action="store_true")
ap.add_argument("--sin-aviso", action="store_true", help="omite la pantalla del aviso de privacidad (solo para desarrollo)")
ap.add_argument("--grabar", action="store_true", help="guardar un video (pide consentimiento)")
ap.add_argument("--consentimiento", action="store_true", help="confirma que las personas en cámara aceptaron la grabación")
args = ap.parse_args()

mx, my = map(int, args.monitor.split(","))
cv2.namedWindow(VENT, cv2.WINDOW_NORMAL)
cv2.moveWindow(VENT, mx, my)
if args.ventana:
    cv2.resizeWindow(VENT, W, H)
else:
    cv2.setWindowProperty(VENT, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

grabar = args.grabar
if grabar and not args.consentimiento:
    r = input("¿Las personas que aparecen en cámara aceptaron ser grabadas? (s/n): ").strip().lower()
    grabar = r.startswith("s")
    if not grabar:
        print("Grabación desactivada.")

cap = det = raton = None
M, cal_info = None, None
S = dict(aviso=args.sin_aviso)
if args.mouse:
    raton = Raton(VENT)
else:
    cap = cv2.VideoCapture(args.camara)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if not cap.isOpened():
        raise SystemExit("No se pudo abrir la cámara. Cierra Zoom/Teams, prueba --camara 1 o usa --mouse.")
    det = DetectorMano(0 if args.rapido else 1)


def texto_cal(info):
    if info is None:
        return "ESPEJO (sin calibrar)"
    if info.get("err_val_rms_cm") is not None:
        return f"CALIBRADO · error {info['err_val_rms_cm']:.1f} cm"
    return f"CALIBRADO · error {info['err_val_rms_px']:.0f} px"


def calibrar(metodo, ancho):
    """Calibra, guarda calibracion.json, la captura de evidencia y el registro en la bitácora."""
    if ancho is None:
        try:
            ancho = float(input("Ancho REAL del área proyectada en cm (mídelo con flexómetro; Enter para omitir): ").replace(",", "."))
        except ValueError:
            ancho = None
    if metodo == "mano":
        print("Pon el CENTRO DE TU PALMA sobre cada punto y quédate quieto (siempre la misma mano, cerca de la superficie).")
        Mx, info, captura = calibracion.calibrar_mano(cap, det, VENT, ancho)
    else:
        Mx, info, captura = calibracion.calibrar_clics(cap, VENT, ancho)
    if Mx is None:
        return None, None
    motivo = input("¿Por qué calibraste? (cambio de lugar, distancia, luz...; Enter para omitir): ").strip()
    (BITACORA_DIR / "calibraciones").mkdir(parents=True, exist_ok=True)
    png = BITACORA_DIR / "calibraciones" / f"cal_{datetime.now():%Y%m%d_%H%M%S}.png"
    cv2.imwrite(str(png), captura)
    calibracion.guardar(info)
    bitacora.registrar_calibracion(info, png, motivo)
    print(f"[Bitácora] calibración registrada ({png.name})")
    return Mx, info


if not args.mouse and not args.espejo:
    if args.calibrar or args.calibrar_mano:
        M, cal_info = calibrar("mano" if args.calibrar_mano else "clics", args.ancho_cm)
    if M is None:
        M, cal_info = calibracion.cargar()
        if M is not None:
            print(f"Calibración cargada ({cal_info['metodo']}, {cal_info['fecha']}). Si cambiaste de lugar o moviste algo, recalibra.")
    if M is None:
        print("Sin calibración: modo espejo. Para calibrar en el lugar de la demo: --calibrar-mano o --calibrar")
mapeo = Mapeo(M)
ancho_cm = args.ancho_cm or (cal_info or {}).get("ancho_cm")


def evento(tipo, d):
    if tipo == "aviso":
        S["aviso"] = True
    elif tipo == "validacion":
        bitacora.registrar_validacion(dict(d, persona=args.persona, calibracion=texto_cal(cal_info), notas=args.notas))
    elif tipo == "quieto":
        bitacora.registrar_jitter(dict(d, persona=args.persona))


escena = Escena(aviso=not args.sin_aviso, ancho_cm=ancho_cm, cb=evento, latencia=args.latencia,
                inicio="presentacion" if args.presentacion else "sistema")
escena.calibrado, escena.cal_txt = mapeo.calibrado, texto_cal(cal_info if mapeo.calibrado else None)
escena.suavizar = not args.sin_suavizado
metr = Registro()

preview, writer, t_prev, fps = args.preview, None, time.perf_counter(), 0.0
lado = args.preview and not args.mouse
pend = dict(siguiente=False, anterior=False, regresar=False, aceptar=False)
brillo, n, advertido = [], 0, False
try:
    while True:
        frame = None
        if raton:
            t_cap = time.perf_counter()
            mano = raton.leer()
            t_mp = t_cap
        else:
            ok, frame = cap.read()
            if not ok:
                break
            t_cap = time.perf_counter()
            if mapeo.calibrado and not advertido and cal_info and list(frame.shape[1::-1]) != cal_info["cam"]:
                print(f"AVISO: la cámara entrega {frame.shape[1]}x{frame.shape[0]} y la calibración es de {cal_info['cam']}. Recalibra (tecla h).")
                advertido = True
            if not mapeo.calibrado:
                frame = cv2.flip(frame, 1)             # espejo: tu derecha es la derecha de la pantalla
            mano = det.procesar(frame, mapeo)
            t_mp = time.perf_counter()
            if n % 10 == 0:
                brillo.append(float(frame.mean()))
        mano.siguiente, mano.anterior, mano.regresar, mano.aceptar = (pend[k] for k in ("siguiente", "anterior", "regresar", "aceptar"))
        pend = dict(siguiente=False, anterior=False, regresar=False, aceptar=False)

        t = time.perf_counter()
        dt, t_prev = t - t_prev, t
        fps = 0.9 * fps + 0.1 / max(dt, 1e-3) if fps else 1 / max(dt, 1e-3)
        img = escena.paso(mano, dt, dict(fps=fps, lat=metr.reciente(), grabando=grabar))
        t_esc = time.perf_counter()
        cv2.imshow(VENT, img)

        if preview and frame is not None:
            det.dibujar(frame)
            cv2.putText(frame, f"{fps:.0f} FPS | {'puno' if mano.cerrada else 'abierta' if mano.presente else 'sin mano'}",
                        (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.imshow("Camara", frame)
        if grabar:
            salida = img
            if lado:
                pw = int(CAM_W * H / CAM_H)
                cam = cv2.resize(frame, (pw, H)) if frame is not None else np.zeros((H, pw, 3), np.uint8)
                salida = np.hstack([cam, img])
            if writer is None:
                ruta = GRAB_DIR / f"solar_{datetime.now():%Y%m%d_%H%M%S}.mp4"
                writer = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"mp4v"), 30, (salida.shape[1], salida.shape[0]))
                print("Grabando en", ruta)
            writer.write(salida)

        k = cv2.waitKeyEx(1)
        lat = (time.perf_counter() - t_cap) * 1000      # captura -> imagen presentada en pantalla
        metr.anotar(fps, lat, (t_mp - t_cap) * 1000, (t_esc - t) * 1000, mano.presente)
        n += 1

        kb = k & 0xFF if k != -1 else -1
        if kb in (27, ord("q")):
            break
        if kb == ord("d") or k in DER:
            pend["siguiente"] = True
        if kb == ord("a") or k in IZQ:
            pend["anterior"] = True
        if kb in (ord("b"), 8):
            pend["regresar"] = True
        if kb in (13, 32):
            pend["aceptar"] = True
        if kb == ord("p"):
            preview = not preview
            if not preview:
                cv2.destroyWindow("Camara")
        elif kb == ord("v"):
            escena.iniciar_validacion()
        elif kb == ord("j"):
            escena.iniciar_quieto()
        elif kb == ord("x"):
            escena.cancelar_modal()
        elif kb == ord("f"):
            escena.alternar_suavizado()
        elif kb == ord("m"):
            escena.hud_on = not escena.hud_on
        elif kb == ord("g"):
            escena.alternar_vista()
        elif kb == ord("r"):
            escena.acomodar()
        elif kb == ord("o"):
            escena.alternar_orbitas()
        elif kb == ord("n"):
            escena.abrir_presentacion()
        elif kb in (ord("c"), ord("h")) and cap is not None:
            Mx, info = calibrar("mano" if kb == ord("h") else "clics", ancho_cm)
            if Mx is not None:
                mapeo.M, cal_info = Mx, info
                ancho_cm = info.get("ancho_cm") or ancho_cm
                escena.calibrado, escena.cal_txt, escena.ancho_cm = True, texto_cal(info), ancho_cm
                t_prev = time.perf_counter()
finally:
    if cap:
        cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()
    metr.cerrar()
    r = metr.resumen()
    if r:
        print(f"\n[Resumen] {r['duracion_s']} s | FPS medio {r['fps_medio']} | latencia de software media {r['lat_media_ms']} ms "
              f"(p95 {r['lat_p95_ms']} ms) | mano detectada en {r['pct_deteccion']} % de los cuadros")
        if args.persona:
            bitacora.registrar_ronda(dict(
                r, persona=args.persona, distancia_m=args.distancia, luz=args.luz,
                brillo_medio=round(float(np.mean(brillo)), 1) if brillo else "",
                aperturas=escena.stats["aperturas"], deslizamientos=escena.stats["deslizamientos"],
                planetas_movidos=escena.stats["planetas_movidos"], acomodos=escena.stats["acomodos"],
                mapeo=escena.cal_txt, err_val_rms_cm=round((cal_info or {}).get("err_val_rms_cm"), 2) if (mapeo.calibrado and (cal_info or {}).get("err_val_rms_cm") is not None) else "",
                aviso_privacidad="si" if S["aviso"] else "no", grabacion="si" if grabar else "no", notas=args.notas))
            print("[Bitácora] ronda registrada en bitacora/rondas.csv")
        else:
            print("Tip: usa --persona NOMBRE --distancia 2 --luz media para registrar esta ronda en la bitácora.")
    print(f"Métricas por cuadro: {metr.ruta}")
