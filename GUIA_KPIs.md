# Guía para cubrir la matriz de KPIs · Proyecto #27 (sistema solar interactivo)

Fundamentos de IA · Unidad 3 · Equipo: Rogerio, Nahomi y Julissa · Docente: Mtro. Javier García Lara
Total 100 pts: Bloque A (A1 15 + A2 15 + A3 20) y Bloque B (B1 20 + B2 15 + B3 15).

El programa trae las **herramientas** para cada KPI, pero los puntos dependen de lo que ustedes midan, anoten y expliquen:
las cifras y el concepto tienen que ser suyos.

## Cap. 1. Qué pide cada KPI y qué trae el proyecto

**A1 · Bitácora (15 pts).** Excelente: cada cambio de calibración y de código fechado y explicado; ≥ 3 rondas con personas distintas; capturas de cada calibración.
- Ya trae: registro automático de calibraciones (captura, error, motivo), validaciones, pruebas de quietud y rondas en `bitacora/`; plantilla `bitacora/BITACORA.md`.
- Les toca: hacer ≥ 3 rondas con personas distintas, explicar cada cambio (versión, fecha, motivo) y hacer commits en git.

**A2 · Prompts (15 pts).** Excelente: prompts que evolucionan hasta depurar jitter, mapeo y latencia con datos propios; descartan código que no entienden.
- Ya trae: filtro anti-jitter para depurar, `bitacora/PROMPTS.md` con historial y plantillas.
- Les toca: escribir prompts con sus números y anotar qué aceptaron, modificaron o descartaron.

**A3 · Verificación (20 pts).** Excelente: medir latencia y precisión con método propio, corregir a la IA con esos datos, documentar discrepancias; error en cm; distinta luz.
- Ya trae: calibración con 4 puntos de validación y error en cm; validación en vivo (tecla `v`); prueba de quietud (tecla `j`); métricas por cuadro; `latencia_video.py` (latencia física con video a 240 fps); brillo y % de detección por ronda.
- Les toca: medir de verdad (5 repeticiones de latencia física) y llenar la tabla «IA vs. medición» (sección 4 de la bitácora).

**B1 · Rigor técnico (20 pts).** Excelente: tracking estable en toda el área, reacción fluida, calibración estable durante la demo, latencia medida y justificada.
- Ya trae: suavizado One-Euro, calibración validada, modo calibrado, indicador del error en pantalla, métricas (tecla `m`).
- Les toca: probar en toda el área, no mover cámara ni proyector tras calibrar y conocer su latencia.

**B2 · Originalidad (15 pts).** Excelente: contenido e interacción originales con decisiones estéticas justificadas; la IA aportó código, no el concepto.
- Les toca: agregar algo propio (textos, objetos, reglas, idioma, nivel del contenido en `src/datos.py`) y justificarlo en la sección 5 de la bitácora, con sus palabras.
- Ya trae ideas que pueden defender: mover un planeta a otra órbita y ver cómo cambia su año (tercera ley de Kepler) y una presentación dentro del propio sistema. Expliquen por qué las eligieron.

**B3 · Cumplimiento (15 pts).** Excelente: interacción en vivo + medición de latencia y precisión + cualquier integrante explica el pipeline.
- Les toca: que los tres puedan explicar el pipeline (Cap. 6) y recalibrar en vivo.

## Cap. 2. Montaje para que cuente como «calibrado»

El modo espejo (sin calibrar) sirve para practicar, pero **la demo debe correr calibrada**: así la mano se ve donde está sobre la superficie.
1. Cámara fija, cerca del proyector (o del monitor), viendo **toda el área proyectada** y a la persona. Si se mueve, hay que recalibrar.
2. La persona se para **cerca de la superficie**: la calibración es sobre el plano de la pared o pantalla; lejos de ella hay error por paralaje.
3. Poca luz ambiental para ver la proyección, pero con la mano bien iluminada.
4. Con **monitor o TV en lugar de proyector**: funciona igual (avisen al docente). La latencia medida incluirá el retraso de ese monitor.
5. Midan con flexómetro el **ancho real del área proyectada en cm** (para dar el error en cm).

## Cap. 3. Procedimiento de evidencia

### 3.1 Calibración (A1, A3, B1)
```
python src/main.py --monitor 1920,0 --calibrar-mano --ancho-cm 150
python src/main.py --monitor 1920,0 --calibrar --ancho-cm 150
```
- **Por mano:** centro de la palma sobre cada punto y quieto hasta que se llene el anillo amarillo (siempre la misma mano).
- **Por clics:** clic sobre cada punto en la ventana «Camara». Son 13 puntos: 9 de ajuste (centro rojo) y 4 de validación (centro verde).
- El error que importa es el de **validación** (puntos no usados para ajustar), en px y en cm.
- La terminal pregunta el **motivo**; escríbanlo. Se guardan solos la captura, el error y el motivo en `bitacora/`.
- Hagan al menos 2 calibraciones (otro lugar o distancia) y anoten qué cambió. Comparen clics vs. mano.

### 3.2 Validación en vivo y prueba de quietud (A3, B1)
- Tecla **`v`**: aparece un punto verde al azar; pon el centro de tu palma encima 1.5 s. Muestra y registra el error real **en ese momento**, en px y cm.
- Tecla **`j`**: mantén la mano quieta 8 s. Muestra el temblor del cursor **sin filtro y con filtro** One-Euro y lo registra (`jitter.csv`).
- Tecla **`f`**: apaga o enciende el suavizado para comparar el retraso al mover rápido.

### 3.2b Presentación para la exposición (B3)
La tecla **n** (o `--presentacion`) abre una presentación de 6 diapositivas dentro del sistema; se cambia deslizando la mano. La diapositiva «Qué medimos» muestra en vivo los FPS, la latencia y el error de calibración. Úsenla como apoyo, pero los números del documento deben salir de sus mediciones.

### 3.3 Rondas de prueba (A1, A3)
```
python src/main.py --monitor 1920,0 --persona Ana --distancia 1.5 --luz alta
python src/main.py --monitor 1920,0 --persona Luis --distancia 2.5 --luz media
python src/main.py --monitor 1920,0 --persona (alguien ajeno al equipo) --distancia 3.5 --luz baja
```
Cada una de 1 a 2 minutos: muévete por toda el área, abre objetos y desliza. Al salir con `q` queda en `bitacora/rondas.csv`: FPS, latencia de software, % de cuadros con la mano detectada, brillo medio (la luz), aperturas y deslizamientos. Usen un **nombre o alias** que la persona acepte dar.

### 3.4 Latencia física (A3, B3)
La latencia de software no incluye la cámara ni el monitor. La rúbrica pide la real: movimiento → respuesta.
1. Ejecuta `python src/main.py --monitor 1920,0 --latencia` (aparece un cuadro blanco arriba a la izquierda cuando se detecta movimiento).
2. Con el celular en **cámara lenta (240 fps)** graba un plano donde se vean **tu mano y la proyección**. Mueve la mano de golpe 5 veces.
3. `python src/latencia_video.py video.mp4 --fps-real 240 --registrar --repeticion 1` y selecciona la zona de la mano y la de la proyección.
4. **Verifica a mano:** cuenta los cuadros entre que se mueve la mano y reacciona la proyección (1 cuadro = 4.17 ms a 240 fps).
5. Repite 5 veces y ejecuta `python src/latencia_video.py --resumen` (media y rango). Compárenla con la de software y anoten la discrepancia.

### 3.5 Luz distinta (A3)
Una ronda con luz alta y otra con luz baja; comparen el **% de detección** y el brillo medio de `rondas.csv`.

## Cap. 4. Alertas rojas del docente: cómo estar listos

| Alerta | Qué hace el docente | Cómo responden |
|---|---|---|
| 1 · Calibración copiada de un tutorial | Tapa la cámara 10 s, pide explicar qué pasa y que recalibren un punto en vivo | La calibración es suya y está en `calibracion.json` con su fecha. Al tapar la cámara no hay mano detectada y la proyección queda en espera; la calibración no cambia porque depende de dónde están la cámara y el proyector. Practiquen **`h` (recalibrar) y `v` (validar un punto)** frente a él. |
| 2 · «Se ve fluido» sin medir latencia | Pide medir la latencia ahí mismo con cámara lenta | Tengan el celular listo, `--latencia` y `latencia_video.py`; cuenten los cuadros a mano. Muestren `latencias_fisicas.csv`. |
| 3 · Solo funciona con el video de ejemplo | Pide que otra persona (no del equipo) se mueva frente a la cámara | Tengan a alguien ajeno listo; registren esa ronda con `--persona`. |

## Cap. 5. Pensamiento crítico: lo que NO deben afirmar (A3)
- **MediaPipe Hands es un modelo preentrenado** (aprendizaje supervisado con datos etiquetados por otros). El equipo **no lo entrenó**: lo usa por inferencia. Lo que sí se ajusta aquí es la calibración (matriz de homografía) y los parámetros del filtro.
- Las metas que da la IA (latencia ≤ 100 ms, error ≤ 10 px) son **hipótesis**, no resultados. Compárenlas con sus mediciones; si no se cumplen, díganlo: eso también es verificar.
- El error en cm supone una superficie plana y un proyector casi perpendicular; con inclinación (efecto trapecio) la conversión es aproximada. Mencionen esa limitación.
- Los tamaños y distancias del sistema solar no están a escala; las constelaciones son figuras esquemáticas; el número de lunas cambia con los descubrimientos.

## Cap. 6. Cómo explicar el pipeline (B3)
Cualquier integrante debe poder decirlo con sus palabras:
1. **Cámara:** captura imágenes a 640×480.
2. **MediaPipe Hands** (red neuronal preentrenada): detecta 21 puntos de la mano. Reglas geométricas deciden si está **abierta o en puño** (dedos extendidos o no, con histéresis).
3. **Punto de la mano:** el centro de la palma, en píxeles de la cámara.
4. **Homografía:** una matriz 3×3 que convierte esos píxeles a coordenadas del proyector, calculada con los puntos de calibración y validada con otros 4.
5. **Filtro One-Euro:** quita el temblor sin retrasar los movimientos rápidos.
6. **Escena:** planetas en órbita; el puño sostiene un planeta (o arrastra el mapa); 3 s sobre un objeto para abrirlo; deslizar para cambiar de objeto o de diapositiva; botones ACOMODAR, VISTA y REGRESAR.
7. **Proyector:** ventana a pantalla completa sobre la superficie.

Fuentes de latencia: captura de la cámara, inferencia de MediaPipe, dibujado, y retraso del proyector o monitor. Si se mueve la cámara o el proyector, la homografía deja de valer y hay que recalibrar.

## Cap. 7. Lista final antes de la demo
- [ ] Calibración hecha **en el lugar**, con el error de validación en cm anotado; cámara y proyector fijos.
- [ ] ≥ 3 rondas registradas (una con persona ajena), con luz distinta.
- [ ] Latencia física medida con video, 5 repeticiones, y discrepancias anotadas.
- [ ] `BITACORA.md` y `PROMPTS.md` completos; commits en git.
- [ ] Los 3 integrantes explican el pipeline; algo propio agregado y justificado.
- [ ] Aviso de privacidad con correo de contacto, cartel impreso junto a la cámara, sin grabar sin permiso.
- [ ] Comando de la demo probado: `python src/main.py --monitor 1920,0 --persona (nombre) --distancia 2 --luz media`.
