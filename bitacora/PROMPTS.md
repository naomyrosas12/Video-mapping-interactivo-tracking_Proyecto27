# Evolución de prompts e iteración con la IA (KPI A2)

Qué evalúa el docente: que los prompts **evolucionen** (de «dame el código de tracking» a depurar jitter, mapeo de coordenadas
y latencia **con datos de tus propias pruebas**) y que **descartes** el código que no entiendes o que no pudiste probar.

## 1. Historial hasta ahora (resumen; completen las dos últimas columnas con lo que ustedes hicieron)

| # | Prompt (resumen) | Qué hizo la IA | Qué probamos | Decisión (aceptado / modificado / descartado) |
|---|---|---|---|---|
| 1 | Desarrollar el proyecto #27 de video mapping interactivo con tracking | Propuesta de arquitectura y primer código | (completar) | (completar) |
| 2 | Pedir mejoras, gestos nuevos, efectos y modo dibujo | Iteraciones del código | (completar) | (completar) |
| 3 | Error al instalar (Python 3.13 no soporta `mediapipe==0.10.14`) | Diagnóstico y uso de Python 3.11 | Reinstalación con 3.11 | (completar) |
| 4 | «Realiza uno diferente»: sistema solar interactivo con la mano (arrastrar, 3 s, información, regresar, deslizar) | Nuevo proyecto con mapa, planetas, estrellas y constelaciones | (completar) | (completar) |
| 5 | Ajustar a la rúbrica (KPI) y agregar aviso de privacidad | Calibración con error en cm, bitácora y métricas automáticas, latencia física, aviso | (completar) | (completar) |
| 6 | Pedir que el sistema solar esté en órbita, poder sostener un planeta y cambiarlo de órbita, acomodar el sistema y agregar una presentación que se maneje deslizando | Órbitas animadas, interacción de sostener y soltar, botón acomodar y 6 diapositivas | (completar) | (completar) |

## 2. Prompts que les toca escribir con SUS datos (plantillas)

Cuando tengan mediciones, usen prompts así (cambien lo que va entre paréntesis por sus números reales):

1. **Jitter:** «En `jitter.csv` mi cursor con la mano quieta a (2) m tuvo (X) px de desviación sin filtro y (Y) px con One-Euro
   (min_cutoff 1.2, beta 0.012). Al mover rápido el cursor se retrasa (Z) px. ¿Cómo ajusto `SUAV_MIN_CUTOFF` y `SUAV_BETA` en
   `config.py` para bajar el temblor sin que se note el retraso? Explícame qué hace cada parámetro.»
2. **Mapeo de coordenadas:** «Mi error de validación de la homografía es (A) cm RMS y (B) cm máximo con la mano a (C) cm de la
   pared. El error es mayor en (esquina/zona). ¿Es paralaje, distorsión del lente o mala calibración? ¿Cómo lo compruebo?»
3. **Latencia:** «Medí con video a 240 fps (N) cuadros = (L) ms en promedio (rango (a)–(b) ms), mientras `metricas_*.csv`
   reporta (S) ms de software. ¿De dónde sale la diferencia y qué puedo reducir (resolución, `--rapido`, otra cámara, monitor)?»
4. **Luz:** «Con luz baja la detección cae de (P1) % a (P2) %. ¿Qué cambio de cámara, exposición o umbral
   (`min_detection_confidence`) pruebo?»
5. **Gestos:** «El puño se detecta como mano abierta el (Q) % de las veces con la mano a (D) cm de la cámara. ¿Cómo ajusto el
   factor 1.12 de `_extendidos` en `manos.py`?»

## 3. Código que NO entendimos y descartamos (o que pedimos explicar)

| Fragmento / archivo | Qué no entendimos | Qué hicimos |
|---|---|---|
| | | |

Regla: no peguen código de la IA sin probarlo por separado. Prueben cada cambio, anoten el resultado y la decisión.
