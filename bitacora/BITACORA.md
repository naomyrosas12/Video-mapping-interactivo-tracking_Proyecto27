# Bitácora del proyecto #27 · Sistema solar interactivo (video mapping + tracking)

Equipo: Rogerio · Nahomi · Julissa (completar nombres completos) · Fundamentos de IA, Unidad 3
Esta bitácora se llena entre todos. Las calibraciones, validaciones, pruebas de quietud y rondas se registran **solas** en
`calibraciones.csv`, `validaciones_vivo.csv`, `jitter.csv`, `rondas.csv`, `latencias_fisicas.csv`, `registro_automatico.md`
y `calibraciones/*.png` (las genera el programa). Aquí va lo que el programa no puede saber: **qué cambió y por qué**.

## 1. Versiones del código (cada cambio fechado y explicado)

> Consejo: cada cambio, un commit: `git add .` y `git commit -m "qué cambió y por qué"`. `git log` es la prueba de las versiones.

| Versión | Fecha | Qué cambió | Por qué | Cómo lo probamos | ¿Lo verificó el equipo? |
|---|---|---|---|---|---|
| v1 | (fecha) | Base: MediaPipe Hands, mapa con Sol, 8 planetas y Plutón, 6 estrellas y 6 constelaciones; arrastre con puño, 3 s sobre un objeto para abrirlo, deslizar para cambiar de objeto, botón REGRESAR | Cumplir el alcance: una proyección que reacciona en vivo a la mano | (completar) | (sí/no) |
| v2 | (fecha) | Calibración cámara→proyector (9 puntos + 4 de validación, error en cm), modo calibrado/espejo, filtro One-Euro, métricas por cuadro, bitácora automática, validación en vivo (v), prueba de quietud (j), `latencia_video.py`, aviso de privacidad | Poder medir precisión, jitter y latencia con datos propios y cumplir la rúbrica | (completar) | (sí/no) |
| v3 | (fecha) | Sistema solar en órbita con vista general, sostener un planeta y moverlo a otra órbita (año según Kepler), botón ACOMODAR, y presentación de 6 diapositivas que se maneja deslizando la mano | Más interacción y un apartado que explica el sistema | (completar) | (sí/no) |

Nota de transparencia: el código base lo generó una IA (Claude) a partir de las indicaciones del equipo; el equipo lo ejecuta, prueba y ajusta.
Anoten abajo qué partes modificaron ustedes.

| Fecha | Quién | Cambio hecho por el equipo | Motivo |
|---|---|---|---|
| | | | |

## 2. Rondas de prueba (mínimo 3, con personas distintas, distancias y luz distintas)

Se registran solas con `--persona`, `--distancia` y `--luz`. Aquí anoten lo que observaron:

| # | Persona | Distancia | Luz | Qué observamos (fallos, saltos, zonas donde no sigue, gestos que se confunden) |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 (persona ajena al equipo) | | | | |

## 3. Calibraciones (cada una con su motivo)

El programa guarda la captura, el error y el motivo que escribas en la terminal. Anoten qué decidieron a partir del resultado:

| Fecha | Lugar / distancia | Método (clics o mano) | Error de validación (cm) | Qué cambiamos después |
|---|---|---|---|---|
| | | | | |

## 4. Verificación de datos: lo que dijo la IA vs. lo que medimos

| Dato | Lo que afirmó la IA | Nuestra medición y método | Discrepancia y qué hicimos |
|---|---|---|---|
| Latencia | (p. ej. «meta ≤ 100 ms») | Video a 240 fps con `latencia_video.py`, 5 repeticiones: ___ ms (rango ___–___). Software: ___ ms (`rondas.csv`) | |
| Precisión de calibración | (p. ej. «error ≤ 10 px») | Validación: ___ px = ___ cm; validación en vivo (v): ___ cm | |
| Jitter | (p. ej. «el filtro lo reduce») | Prueba de quietud (j): crudo ___ px → suavizado ___ px (`jitter.csv`) | |
| Luz baja vs. alta | | % de detección por ronda: ___ % (alta) vs. ___ % (baja) | |

## 5. Decisiones de diseño (con tus propias palabras)

Respondan para que quede claro que el concepto es del equipo, no de la IA:
- ¿Qué experiencia queremos que viva el público y por qué un sistema solar?
- ¿Por qué estos gestos (puño para arrastrar, 3 s para elegir, deslizar para cambiar)? ¿Qué descartamos?
- ¿Qué elemento propio agregamos (textos, objetos, colores, reglas, idioma, nivel del contenido)?
- ¿Qué parte la aportó la IA (código) y qué parte el equipo (concepto, contenido, pruebas, ajustes)?

## 6. Ética y privacidad

- El aviso completo está en `AVISO_DE_PRIVACIDAD.md` y se muestra al arrancar el programa (cada ronda registra si se mostró).
- Procesamiento local: no se envía imagen a internet y, sin `--grabar`, no se guarda video de las personas.
- Capturas de calibración sin personas en escena (verificar antes de guardarlas).
- Participación voluntaria; quien pruebe puede pedir que se borre su registro.
- Fecha en que borraremos `bitacora/` y `grabaciones/`: ________
