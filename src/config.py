from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
GRAB_DIR = ROOT / "grabaciones"
GRAB_DIR.mkdir(exist_ok=True)

# Lienzo interno (se escala solo a la pantalla / proyector)
W, H = 1280, 720

# Cámara
CAM_ID = 0
CAM_W, CAM_H = 640, 480
MARGEN_X, MARGEN_Y = 0.12, 0.15     # zona central de la cámara que cubre TODA la pantalla

# Interacción
DWELL_S = 3.0                       # segundos con la mano sobre un objeto para abrirlo
BOTON_DWELL_S = 1.5                 # segundos sobre REGRESAR
PAN_GAIN = 2.2                      # cuánto se mueve el mapa por cada píxel que mueves la mano
INERCIA = 3.0                       # qué tan rápido se frena el mapa al soltar (mayor = frena antes)
SWIPE_DX = 380                      # desplazamiento horizontal mínimo para contar como deslizar (px de 1280)
SWIPE_VEL = 700                     # velocidad mínima (px/s)
SWIPE_VENTANA = 0.5                 # s
SWIPE_ESPERA = 1.0                  # s entre dos deslizamientos
SWIPE_INVERTIR = False              # False: izquierda = siguiente, derecha = anterior

# Mundo (x_min, y_min, x_max, y_max)
MUNDO = (-6000, -3700, 6000, 3700)   # el Sol está en (0, 0); estrellas y constelaciones rodean al sistema
CAM_INICIO = (0.0, 0.0)
ZOOM_GENERAL = 0.088                # vista general: se ve todo el sistema; la vista cercana usa zoom 1.0
VEL_ORBITA = 1.0                    # velocidad de las órbitas (1 = normal, 2 = el doble)
BOTON_SIS_S = 1.2                   # segundos sobre los botones del mapa (vista, acomodar, presentación)

# ---- Rúbrica / evidencia ----
EQUIPO = "Aguilar Bello Rogerio, Marin Flor Julissa y Rosas Toriz Erandy Naomy"
INSTITUCION = "UPAtlautla"
CONTACTO_PRIVACIDAD = "(escribe aquí el correo del equipo)"
BITACORA_DIR = ROOT / "bitacora"
CAL_FILE = ROOT / "calibracion.json"
SUAV_MIN_CUTOFF = 1.2               # filtro One-Euro del cursor: más bajo = más suave en reposo
SUAV_BETA = 0.012                   # más alto = menos retraso al mover rápido
VALIDACION_S = 1.5                  # segundos con la palma sobre el punto de validación en vivo
QUIETO_S = 8.0                      # duración de la prueba de quietud (jitter)
