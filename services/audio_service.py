import os
import time
import speech_recognition as sr
from gtts import gTTS

def transcribir_audio(ruta_archivo):
    reconocedor = sr.Recognizer()
    try:
        with sr.AudioFile(ruta_archivo) as fuente:
            audio_data = reconocedor.record(fuente)
            return reconocedor.recognize_google(audio_data, language="es-PE")
    except sr.UnknownValueError:
        print("No se pudo entender el audio.")
        return None
    except sr.RequestError as e:
        print(f"Error de conexión con Google Speech: {e}")
        return None
    except Exception as e:
        print(f"Error en transcripción: {e}")
        return None

def texto_a_audio(texto):
    try:
        os.makedirs("static/audio", exist_ok=True)
        for archivo in os.listdir("static/audio"):
            ruta_vieja = os.path.join("static/audio", archivo)
            if os.path.isfile(ruta_vieja):
                os.remove(ruta_vieja)

        nombre_archivo = f"respuesta_{int(time.time())}.mp3"
        ruta_salida = os.path.join("static", "audio", nombre_archivo)

        tts = gTTS(text=texto, lang="es")
        tts.save(ruta_salida)
        return f"/static/audio/{nombre_archivo}"
    except Exception as e:
        print(f"Error al generar audio: {e}")
        return None