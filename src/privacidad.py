"""Textos del aviso de privacidad (pantalla de inicio). La versión completa está en AVISO_DE_PRIVACIDAD.md."""
from config import CONTACTO_PRIVACIDAD, EQUIPO, INSTITUCION

AVISO_TITULO = "Aviso de privacidad"
AVISO_SUBTITULO = "Lee esto antes de participar"
AVISO_PUNTOS = [
    ("Qué hace", "Una cámara detecta la posición y la forma de tu mano para mover esta proyección. "
                 "Todo se procesa en esta computadora."),
    ("Qué NO hace", "Sin grabación activa, no guarda fotos ni video de las personas. Nunca reconoce rostros, "
                    "no identifica a nadie y no envía imágenes a internet."),
    ("Qué se registra", "Solo números de las pruebas (cuadros por segundo, retraso, error de calibración). "
                        "Si das tu nombre o un alias, queda en la bitácora del proyecto."),
    ("Grabación", "Solo si el equipo la activa como evidencia. En ese caso verás el indicador rojo «GRABANDO» "
                  "y se te pedirá tu consentimiento antes."),
    ("Tu decisión", "Participar es voluntario. Puedes salir del encuadre cuando quieras y pedir que se borre tu registro."),
]
AVISO_PIE = f"Proyecto #27 · {EQUIPO} · Fundamentos de IA · {INSTITUCION} · Contacto: {CONTACTO_PRIVACIDAD}"
AVISO_BOTON = "ENTENDIDO · CONTINUAR"
AVISO_AYUDA = "Mantén la mano abierta sobre el botón 3 segundos (o presiona Enter)"
INDICADOR = "● CÁMARA ACTIVA · procesamiento local · no se guarda video"
INDICADOR_REC = "● GRABANDO"
