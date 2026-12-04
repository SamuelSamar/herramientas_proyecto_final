import threading
from datetime import datetime
from services.email_service import enviar_correo

UMBRAL_OSCURIDAD_LUX = 40

estado_sensor = {
    "lux": None,
    "estado": "Sin lectura",
    "actualizado": None,
    "alerta_activa": False,
    "alerta_pendiente_voz": False,
}

def _notificar_oscuridad_correo(lux_actual, hora_actual):
    asunto = "⚠️ Aviso IoT: Habitación oscura detectada"
    cuerpo = (
        f"Hola,\n\n"
        f"El sensor de iluminación del Asistente Inteligente ha detectado un nivel bajo de luz "
        f"({lux_actual} lux) en la habitación del adulto mayor.\n"
        f"Hora de detección: {hora_actual}\n\n"
        f"Se le ha emitido una recomendación por voz para encender la luz y evitar tropiezos."
    )
    exito, msg = enviar_correo(asunto, cuerpo)
    if exito:
        print(f"[IoT] Correo de advertencia por oscuridad enviado ({lux_actual} lux).")
    else:
        print(f"[IoT] No se pudo enviar el correo de advertencia: {msg}")

def registrar_lectura_luz(lux_valor):
    lux = round(float(lux_valor), 1)
    ahora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    es_oscuro = lux < UMBRAL_OSCURIDAD_LUX

    if es_oscuro and not estado_sensor["alerta_activa"]:
        estado_sensor["alerta_pendiente_voz"] = True
        threading.Thread(
            target=_notificar_oscuridad_correo,
            args=(lux, ahora),
            daemon=True,
        ).start()

    estado_sensor["lux"] = lux
    estado_sensor["estado"] = "Oscuro" if es_oscuro else "Iluminado"
    estado_sensor["actualizado"] = ahora
    estado_sensor["alerta_activa"] = es_oscuro

    return estado_sensor

def consumir_alerta_voz():
    if estado_sensor["alerta_pendiente_voz"]:
        estado_sensor["alerta_pendiente_voz"] = False
        return True
    return False

def obtener_estado_luz():
    return estado_sensor