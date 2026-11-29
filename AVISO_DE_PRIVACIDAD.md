# Aviso de privacidad · Proyecto #27 · Sistema solar interactivo

**Versión 1 · 26 de noviembre de 2026**
Fundamentos de Inteligencia Artificial · UPAtlautla · Docente: Mtro. Javier García Lara

> Este aviso es informativo y de uso académico: no sustituye asesoría legal. Si la institución tiene un formato oficial de aviso de privacidad, úsenlo en lugar de este o como complemento. Antes de la demo, completen el correo de contacto y confirmen que cada punto es cierto en su montaje.

## 1. Quién es responsable
El equipo del proyecto: **Rogerio, Nahomi y Julissa**. Contacto para cualquier duda o solicitud: **(escribe aquí el correo del equipo)**.

## 2. Para qué se usa la información (finalidad)
Únicamente para la demostración académica del sistema y para medir su desempeño (latencia y precisión de la calibración) y evaluarlo en la materia. No se usa para publicidad, perfiles ni ningún otro fin.

## 3. Qué datos se tratan
| Dato | Para qué | ¿Se guarda? |
|---|---|---|
| Imagen en vivo de la cámara | Detectar la posición y la forma de tu mano | No: se procesa en memoria y se descarta |
| 21 puntos de la mano (MediaPipe) | Mover el cursor y reconocer puño o mano abierta | No |
| Números de desempeño (cuadros por segundo, retraso, error de calibración, temblor del cursor) | Evidencia del proyecto | Sí, en archivos CSV locales (`bitacora/`) |
| Nombre o alias de quien participa en una ronda de prueba, distancia y luz | Registrar quién probó y en qué condiciones | Sí, solo si la persona los proporciona |

## 4. Qué NO se hace
- No se reconocen rostros ni se identifica a nadie por su imagen.
- No se envían imágenes, video ni datos a internet ni a terceros. Todo ocurre en la computadora del equipo.
- No se venden, ceden ni comparten los datos.
- Sin la grabación opcional del punto 5, no se guardan fotos ni video de las personas.

## 5. Excepciones (solo con aviso)
1. **Grabación de evidencia (`--grabar`).** Si el equipo la activa, la pantalla muestra el indicador rojo «● GRABANDO» y el programa pregunta por consola si las personas en cámara aceptaron. El video se guarda solo en la carpeta `grabaciones/` de la computadora del equipo.
2. **Captura de calibración.** En la calibración por clics se guarda una foto de la cámara con los puntos marcados; se toma **sin personas en la escena**. En la calibración por mano solo se guarda un diagrama de puntos, sin imagen de la cámara.

## 6. Dónde y cuánto tiempo se conserva
Los archivos se guardan localmente en la computadora del equipo y se conservan mientras dure la evaluación del proyecto. Después se eliminan (carpetas `bitacora/` y `grabaciones/`), o antes si lo solicitas.

## 7. Participación voluntaria y menores de edad
Participar es voluntario y no afecta en nada tu situación en la materia. Puedes salir del encuadre de la cámara en cualquier momento. Las personas menores de edad solo participan con autorización de su madre, padre o tutor.

## 8. Tus derechos
Puedes preguntar qué se guardó sobre ti, pedir que se corrija y pedir que se elimine (por ejemplo, tu nombre o alias en la bitácora, o un video donde aparezcas). Escribe al contacto del punto 1; el equipo responderá y lo hará en un plazo razonable.

## 9. Cambios a este aviso
Si cambia lo que hace el sistema, se actualizará este documento y la pantalla de inicio. La versión vigente siempre se muestra al arrancar el programa.

---

## Cómo se muestra en el sistema
- **Pantalla de inicio:** cada vez que se abre el programa aparece este aviso resumido. Se continúa con la mano abierta sobre el botón 3 s (o con Enter). Texto en `src/privacidad.py`.
- **Indicador permanente:** arriba a la derecha dice «CÁMARA ACTIVA · procesamiento local · no se guarda video»; se vuelve «● GRABANDO» en rojo si se está grabando.
- **Bitácora:** cada ronda registra si el aviso fue mostrado (`aviso_privacidad`) y si hubo grabación.

## Versión corta para imprimir junto a la cámara (copiar y pegar)
> **Esta instalación usa una cámara.** Detecta tu mano para mover la proyección; todo se procesa en esta computadora. No guardamos fotos ni video de las personas, no reconocemos rostros y no enviamos nada a internet. Solo anotamos números de las pruebas y, si nos lo das, tu nombre o alias. Si alguna vez grabamos para evidencia, lo verás marcado en rojo y te pediremos permiso. Participar es voluntario. Para ver o borrar tu registro, escribe a (correo del equipo).

## Antes de la demo (lista para el equipo)
- Completar el correo de contacto aquí y en `src/config.py` (`CONTACTO_PRIVACIDAD`).
- Imprimir y pegar la versión corta cerca de la cámara.
- No usar `--grabar` sin avisar y sin permiso; usar `--consentimiento` solo si ya lo tienen.
- Hacer las capturas de calibración sin personas en escena.
- Definir la fecha en que borrarán `bitacora/` y `grabaciones/`.
