# Sistema solar interactivo controlado con la mano · Proyecto #27

Proyecta (en un proyector o segundo monitor) el sistema solar **en órbita**: Sol, 8 planetas y Plutón girando, con 6 estrellas y
6 constelaciones alrededor. Puedes **sostener un planeta y llevarlo a otra órbita**, **acomodar el sistema** de nuevo y ver una
**presentación** corta que se maneja deslizando la mano. Todo con la mano frente a la cámara, sin tocar nada. Incluye calibración cámara→proyector con error
en cm, bitácora y métricas automáticas, medición de latencia y un aviso de privacidad (ver `GUIA_KPIs.md`).

## Documentos
| Archivo | Para qué |
|---|---|
| `GUIA_KPIs.md` | Cómo cubrir cada KPI de la rúbrica, paso a paso, y cómo responder a las alertas rojas |
| `AVISO_DE_PRIVACIDAD.md` | Aviso completo + versión corta para imprimir junto a la cámara |
| `bitacora/BITACORA.md` y `PROMPTS.md` | Plantillas para llenar entre todos (versiones, rondas, IA vs. medición, prompts) |

## Cómo se usa (gestos)
| Quieres… | Haz esto |
|---|---|
| Aceptar el aviso de privacidad | Mano abierta sobre el botón 3 s (o Enter) |
| Ver todo el sistema | Es la **vista general** (la que abre al inicio). Los planetas giran; el que tienes bajo la mano se detiene |
| Sostener un planeta y cambiarlo de órbita | **Puño sobre el planeta**, llévalo a otra órbita (se ilumina la órbita de destino y se ve cuánto duraría su año) y **abre la mano** para soltarlo: se acomoda en esa órbita |
| Acomodar el sistema de nuevo | Botón **ACOMODAR SISTEMA** (mano abierta 1.2 s) o tecla **r**: todos los planetas vuelven a su órbita |
| Recorrer el mapa de cerca | Botón **VISTA CERCANA**, luego **puño en el vacío** y arrastra (botón VISTA GENERAL para regresar) |
| Ver un planeta, estrella o constelación | **Mano abierta** sobre el objeto **3 segundos** (un anillo se va llenando) |
| Pasar al siguiente / anterior | Con un objeto abierto, **desliza la mano rápido a la izquierda (siguiente) o a la derecha (anterior)** |
| Volver al mapa | Mano sobre el botón **REGRESAR** (parte inferior) 1.5 s |
| Ver la presentación | Botón **PRESENTACIÓN** (o tecla **n**, o `--presentacion`). Se cambia de diapositiva **deslizando la mano**, igual que arriba |

Las estrellas y constelaciones rodean al sistema (las ves en la vista general; en la cercana, arrastra hasta ellas). El minimapa muestra dónde estás.
Tip: después de deslizar, regresa la mano **despacio**; un regreso rápido cuenta como otro deslizamiento.

## Instalación (Python 3.10 a 3.12; se recomienda 3.11)
    py -3.11 -m venv venv
    venv\Scripts\activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt

## Ejecución
    python src/main.py --ventana --preview                 # práctica en ventana, modo espejo (sin calibrar)
    python src/main.py --mouse --ventana                   # sin cámara: ratón = mano, clic izquierdo = puño

Con proyector o segundo monitor (**modo calibrado**: la mano se ve donde está sobre la superficie):

    python src/main.py --monitor 1920,0 --calibrar-mano --ancho-cm 150      # calibra con tu palma y arranca
    python src/main.py --monitor 1920,0 --calibrar --ancho-cm 150           # o calibra con clics
    python src/main.py --monitor 1920,0                                     # usa la calibración guardada
    python src/main.py --monitor 1920,0 --persona Ana --distancia 1.5 --luz alta    # ronda registrada en la bitácora
    python src/main.py --monitor 1920,0 --latencia                          # marcador para medir latencia con cámara lenta
    python src/latencia_video.py video.mp4 --fps-real 240 --registrar --repeticion 1
    python src/latencia_video.py --resumen

`--monitor X,Y` es la posición del monitor (1920,0 si está a la derecha de uno de 1920 px; negativo si está a la izquierda).
`--ancho-cm` es el ancho real del área proyectada, medido con flexómetro (para dar el error en cm).
`--espejo` fuerza el modo sin calibrar. `--grabar` guarda un video y pide consentimiento.

## Teclas
**g** vista general/cercana · **r** acomodar el sistema · **o** pausar órbitas · **n** presentación ·
**q/ESC** salir · **d o →** siguiente · **a o ←** anterior · **b** regresar · **Enter** aceptar el aviso · **p** ver cámara ·
**c** recalibrar (clics) · **h** recalibrar (mano) · **v** validación en vivo (error real en px y cm) ·
**j** prueba de quietud (jitter, 8 s) · **f** suavizado ON/OFF · **m** métricas en pantalla · **x** cancelar prueba

## Qué se guarda (todo local, en `bitacora/`)
`calibraciones.csv` y `calibraciones/*.png` · `validaciones_vivo.csv` · `jitter.csv` · `rondas.csv` · `latencias_fisicas.csv` ·
`metricas/*.csv` (por cuadro) · `registro_automatico.md`. Solo números y el nombre o alias que la persona acepte dar. Nunca video
(salvo `--grabar` con consentimiento, en `grabaciones/`). `calibracion.json` es la calibración vigente: es de **su** montaje, no la copien de otro equipo.

## Si algo no responde bien (todo se ajusta en `src/config.py`)
- **Órbitas muy rápidas o lentas:** `VEL_ORBITA`. **Zoom de la vista general:** `ZOOM_GENERAL`.
- **Mapa muy rápido o muy lento al arrastrar:** `PAN_GAIN`. **Deslizamiento:** `SWIPE_DX`, `SWIPE_VEL`, `SWIPE_INVERTIR`.
- **Tiempos:** `DWELL_S` (3 s) y `BOTON_DWELL_S` (1.5 s). **Temblor o retraso del cursor:** `SUAV_MIN_CUTOFF`, `SUAV_BETA`.
- **En modo espejo no llega a las orillas:** `MARGEN_X` / `MARGEN_Y`.
- **El puño no se reconoce:** corre con `--preview` y cambia el factor `1.12` en `manos.py` (`_extendidos`).
- **Va lento:** `--rapido` o cierra otros programas. **No abre la cámara:** cierra Zoom/Teams o prueba `--camara 1`.
- **Calibración falla:** que la cámara vea toda la superficie, más oscuridad ambiental, la mano siempre la misma y cerca de la pared.

## Cómo funciona (para explicarlo)
Cámara → MediaPipe Hands (21 puntos, modelo preentrenado) → centro de la palma + abierta/puño → homografía cámara→proyector
(9 puntos de ajuste, 4 de validación) → filtro One-Euro → escena (órbitas, sostener planetas, 3 s, deslizar, detalle, presentación) → ventana en el proyector.
Contenido en `src/datos.py`. Tamaños y distancias no están a escala; las constelaciones son esquemáticas.
