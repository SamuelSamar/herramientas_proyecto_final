import os
import json
import smtplib
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
CAREGIVER_EMAIL_DEFAULT = os.getenv("CAREGIVER_EMAIL", "")
RUTA_DESTINATARIO = Path("database/destinatario.json")

def obtener_correo_destino():
    if RUTA_DESTINATARIO.exists():
        try:
            with open(RUTA_DESTINATARIO, "r", encoding="utf-8") as f:
                data = json.load(f)
                correo = data.get("correo", "").strip()
                if correo:
                    return correo
        except Exception:
            pass
    return CAREGIVER_EMAIL_DEFAULT

def guardar_correo_destino(correo):
    os.makedirs("database", exist_ok=True)
    with open(RUTA_DESTINATARIO, "w", encoding="utf-8") as f:
        json.dump({"correo": correo.strip()}, f, ensure_ascii=False, indent=2)

def enviar_correo(asunto, cuerpo_texto, destinatario=None):
    destino = destinatario or obtener_correo_destino()
    if not EMAIL_SENDER or not EMAIL_PASSWORD or not destino:
        return False, "Faltan configurar las credenciales de correo en el archivo .env"

    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_SENDER
        msg["To"] = destino
        msg["Subject"] = asunto
        msg.attach(MIMEText(cuerpo_texto, "plain", "utf-8"))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.send_message(msg)

        return True, "Correo enviado correctamente"
    except Exception as e:
        print(f"Error al enviar correo: {e}")
        return False, str(e)