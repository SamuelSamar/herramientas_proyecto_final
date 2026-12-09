import os
import json
import threading
from zoneinfo import ZoneInfo
from pathlib import Path
from flask import Blueprint, render_template, request, jsonify
from services.chatbot_service import chat
from services.database_service import (save_message, get_history, get_or_create_user, add_medication, get_medications, delete_medication, check_due_medications,)
from services.audio_service import (transcribir_audio, texto_a_audio,)
from services.weather_service import obtener_clima_lima
from services.iot_service import (registrar_lectura_luz, consumir_alerta_voz, obtener_estado_luz,)
from datetime import datetime
from services.email_service import (enviar_correo, obtener_correo_destino, guardar_correo_destino)

chat_bp = Blueprint("chat", __name__)

RUTA_NOTICIAS = Path("database/noticias_rpa.json")

@chat_bp.route("/", methods=["GET"])
def index():
    user_id = get_or_create_user()
    historial = get_history(user_id)
    correo_destino = obtener_correo_destino()
    medicamentos = get_medications()
    return render_template("index.html", historial=historial, correo_destino=correo_destino, medicamentos=medicamentos,)

@chat_bp.route("/api/correo/configurar", methods=["POST"])
def configurar_correo_destino():
    data = request.get_json(silent=True) or {}
    correo = data.get("correo", "").strip()

    if not correo or "@" not in correo:
        return jsonify({"error": "Por favor, ingresa un correo electrónico válido."}), 400

    guardar_correo_destino(correo)
    return jsonify({
        "mensaje": f"Correo actualizado: {correo}",
        "correo": correo,
    }), 200

@chat_bp.route("/api/medicamentos", methods=["POST"])
def crear_medicamento():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    dose = data.get("dose", "").strip()
    schedule_time = data.get("schedule_time", "").strip()

    if not all([name, dose, schedule_time]):
        return jsonify({"error": "Completa el medicamento, la dosis y el horario."}), 400

    med = add_medication(name, dose, schedule_time)
    return jsonify({"mensaje": "Medicamento registrado", "medicamento": med}), 201

@chat_bp.route("/api/medicamentos/<int:med_id>", methods=["DELETE"])
def eliminar_medicamento(med_id):
    delete_medication(med_id)
    return jsonify({"mensaje": "Medicamento eliminado"}), 200

def _enviar_correo_medicamento(nombre, dosis, hora):
    asunto = f"💊 Recordatorio de medicina: {nombre} ({hora})"
    cuerpo = (
        f"Hola,\n\n"
        f"Es hora de que el adulto mayor tome su medicamento programado:\n"
        f"- Medicamento: {nombre}\n"
        f"- Dosis: {dosis}\n"
        f"- Horario: {hora}\n\n"
        f"El asistente ya emitió el aviso por voz en la aplicación."
    )
    enviar_correo(asunto, cuerpo)

@chat_bp.route("/api/medicamentos/alarma", methods=["GET"])
def verificar_alarma_medicamentos():
    ahora_lima = datetime.now(ZoneInfo("America/Lima"))
    fecha_hoy = ahora_lima.strftime("%Y-%m-%d")
    hora_actual = ahora_lima.strftime("%H:%M")

    vencidos = check_due_medications(fecha_hoy, hora_actual)
    if not vencidos:
        return jsonify({"alarma": False})

    mensajes = []
    for med in vencidos:
        mensajes.append(f"{med['name']}, dosis {med['dose']}")
        threading.Thread(
            target=_enviar_correo_medicamento,
            args=(med["name"], med["dose"], med["schedule_time"]),
            daemon=True,
        ).start()

    detalle = " y ".join(mensajes)
    respuesta = (
        f"Atención, ya son las {hora_actual}. "
        f"Es hora de tomar tu medicamento: {detalle}. Por favor tómalo con un vaso de agua."
    )
    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "alarma": True,
        "respuesta": respuesta,
        "audio_url": audio_url,
    })


@chat_bp.route("/api/chat", methods=["POST"])
def enviar_mensaje():
    data = request.get_json() or {}
    mensaje = data.get("mensaje", "").strip()

    if not mensaje:
        return jsonify({"error": "El mensaje está vacío."}), 400

    user_id = get_or_create_user()

    save_message(user_id, "user", mensaje)
    historial = get_history(user_id)
    respuesta = chat(mensaje, historial)
    save_message(user_id, "assistant", respuesta)

    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "mensaje_usuario": mensaje,
        "respuesta": respuesta,
        "audio_url": audio_url,
    })

@chat_bp.route("/api/clima", methods=["POST"])
def consultar_clima():
    mensaje_usuario = "¿Cómo está el clima en Lima hoy?"
    user_id = get_or_create_user()

    save_message(user_id, "user", mensaje_usuario)
    respuesta = obtener_clima_lima()
    save_message(user_id, "assistant", respuesta)

    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "mensaje_usuario": mensaje_usuario,
        "respuesta": respuesta,
        "audio_url": audio_url,
    })

def _normalizar_url_andina(url):
    url = (url or "").strip()
    if url.startswith("/"):
        return f"https://andina.pe{url}"
    return url

@chat_bp.route("/api/rpa/noticias", methods=["POST"])
def recibir_noticias_rpa():
    raw_text = request.get_data(as_text=True) or ""

    data = request.get_json(silent=True)
    if isinstance(data, dict) and "texto_titulares" in data:
        raw_text = str(data["texto_titulares"])

    noticias_estructuradas = []
    titulos_vistos = set()

    if "###" in raw_text:
        bloques = [b.strip() for b in raw_text.split("###") if b.strip()]
        for bloque in bloques:
            campos = [c.strip() for c in bloque.split("|||") if c.strip()]
            titulo, imagen, enlace = "", "", ""

            for campo in campos:
                url_norm = _normalizar_url_andina(campo)
                lower = url_norm.lower()
                if any(ext in lower for ext in (".webp", ".jpg", ".jpeg", ".png", "edpfotografia")):
                    imagen = url_norm
                elif lower.startswith("http"):
                    enlace = url_norm
                else:
                    titulo = campo

            if titulo and titulo not in titulos_vistos:
                titulos_vistos.add(titulo)
                noticias_estructuradas.append({
                    "titulo": titulo,
                    "imagen": imagen,
                    "enlace": enlace,
                })

            if len(noticias_estructuradas) >= 6:
                break
    else:
        partes = raw_text.split("|||") if "|||" in raw_text else raw_text.splitlines()
        for t in [p.strip() for p in partes if p.strip()]:
            if t not in titulos_vistos:
                titulos_vistos.add(t)
                noticias_estructuradas.append({"titulo": t, "imagen": "", "enlace": ""})
            if len(noticias_estructuradas) >= 6:
                break

    if not noticias_estructuradas:
        return jsonify({"error": "No se recibieron noticias válidas."}), 400

    os.makedirs("database", exist_ok=True)
    with open(RUTA_NOTICIAS, "w", encoding="utf-8") as f:
        json.dump(noticias_estructuradas, f, ensure_ascii=False, indent=2)

    return jsonify({
        "mensaje": "Noticias actualizadas correctamente por RPA.",
        "total": len(noticias_estructuradas),
    }), 200

@chat_bp.route("/api/noticias", methods=["POST"])
def leer_noticias():
    user_id = get_or_create_user()
    mensaje_usuario = "Cuéntame las noticias de hoy"
    save_message(user_id, "user", mensaje_usuario)

    noticias = []
    if RUTA_NOTICIAS.exists():
        with open(RUTA_NOTICIAS, "r", encoding="utf-8") as f:
            datos = json.load(f)
            for item in datos:
                if isinstance(item, str):
                    noticias.append({"titulo": item, "imagen": "", "enlace": ""})
                else:
                    noticias.append(item)

    if not noticias:
        respuesta = (
            "Aún no tengo las noticias del día cargadas. "
            "Por favor, ejecuta primero el robot de Power Automate para actualizarlas."
        )
    else:
        lista_titulares = "\n".join(f"- {n['titulo']}" for n in noticias)
        prompt_noticias = (
            "Da una introducción muy breve y amable (máximo 2 oraciones) presentando los temas principales "
            "de estas noticias de hoy en Perú para un adulto mayor, invitándolo a tocar cualquiera de las tarjetas "
            "si desea escuchar más detalle. Sin asteriscos ni guiones:\n"
            f"{lista_titulares}"
        )
        respuesta = chat(prompt_noticias, [])

    save_message(user_id, "assistant", respuesta)
    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "mensaje_usuario": mensaje_usuario,
        "respuesta": respuesta,
        "noticias": noticias,
        "audio_url": audio_url,
    })

@chat_bp.route("/api/audio", methods=["POST"])
def enviar_audio():
    if "audio" not in request.files:
        return jsonify({"error": "No se recibió archivo de audio."}), 400

    archivo = request.files["audio"]
    ruta_temp = "temp_audio.wav"
    archivo.save(ruta_temp)

    texto_transcrito = transcribir_audio(ruta_temp)

    if os.path.exists(ruta_temp):
        os.remove(ruta_temp)

    if not texto_transcrito:
        return jsonify({
            "error": "No se pudo entender el audio. Por favor, intenta hablar de nuevo."
        }), 422

    user_id = get_or_create_user()

    save_message(user_id, "user", texto_transcrito)
    historial = get_history(user_id)
    respuesta = chat(texto_transcrito, historial)
    save_message(user_id, "assistant", respuesta)

    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "mensaje_usuario": texto_transcrito,
        "respuesta": respuesta,
        "audio_url": audio_url,
    })

@chat_bp.route("/api/iot/luz", methods=["POST"])
def recibir_sensor_luz():
    data = request.get_json(silent=True) or {}
    lux = data.get("lux")

    if lux is None and "payload" in data:
        for item in data["payload"]:
            if "illuminance" in item.get("name", "").lower() or "light" in item.get("name", "").lower():
                valores = item.get("values", {})
                lux = valores.get("lux") or valores.get("illuminance")
                break

    if lux is None:
        return jsonify({"error": "No se recibió el valor 'lux'."}), 400

    estado = registrar_lectura_luz(lux)
    return jsonify({"mensaje": "Lectura registrada", "datos": estado}), 200


@chat_bp.route("/api/iot/luz/estado", methods=["GET"])
def consultar_estado_iot():
    estado = obtener_estado_luz()
    respuesta_alerta = None
    audio_url = None

    if consumir_alerta_voz():
        user_id = get_or_create_user()
        lux_actual = estado["lux"]
        respuesta_alerta = (
            f"Atención, he notado que la habitación está muy oscura, con apenas {lux_actual} lux de luz. "
            "Por favor, enciende una lámpara o la luz del cuarto antes de levantarte para evitar tropiezos."
        )
        save_message(user_id, "assistant", respuesta_alerta)
        audio_url = texto_a_audio(respuesta_alerta)

    return jsonify({
        "lux": estado["lux"],
        "estado": estado["estado"],
        "alerta_disparada": respuesta_alerta is not None,
        "respuesta": respuesta_alerta,
        "audio_url": audio_url,
    })


@chat_bp.route("/api/luz", methods=["POST"])
def consultar_luz_manual():
    user_id = get_or_create_user()
    mensaje_usuario = "¿Cómo está la iluminación aquí?"
    save_message(user_id, "user", mensaje_usuario)

    estado = obtener_estado_luz()
    if estado["lux"] is None:
        respuesta = "Aún no recibo señal del sensor de luz. Verifica que el sensor esté encendido y conectado."
    elif estado["estado"] == "Oscuro":
        respuesta = (
            f"El ambiente está oscuro, marca {estado['lux']} lux. "
            "Te recomiendo encender la luz para cuidar tu vista y caminar con seguridad."
        )
    else:
        respuesta = (
            f"La iluminación es buena, tenemos {estado['lux']} lux. "
            "Puedes leer o moverte por la habitación con tranquilidad."
        )

    save_message(user_id, "assistant", respuesta)
    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "mensaje_usuario": mensaje_usuario,
        "respuesta": respuesta,
        "audio_url": audio_url,
    })

@chat_bp.route("/api/correo/alerta", methods=["POST"])
def enviar_alerta_familiar():
    user_id = get_or_create_user()
    ahora = datetime.now().strftime("%d/%m/%Y %H:%M")

    asunto = "🚨 Alerta: El adulto mayor solicita atención"
    cuerpo = (
        f"Hola,\n\n"
        f"El adulto mayor ha presionado el botón de aviso en el Asistente Inteligente.\n"
        f"Fecha y hora: {ahora}\n\n"
        f"Por favor, comunícate con él o verifica que se encuentre bien."
    )

    exito, msg = enviar_correo(asunto, cuerpo)
    if exito:
        respuesta = "Ya le envié un aviso urgente por correo a tu familiar. Quédate tranquilo, pronto se comunicará contigo."
    else:
        respuesta = "No pude enviar el correo en este momento. Por favor intenta llamarlo directamente."

    save_message(user_id, "assistant", respuesta)
    audio_url = texto_a_audio(respuesta)

    return jsonify({"respuesta": respuesta, "audio_url": audio_url})


@chat_bp.route("/api/correo/resumen", methods=["POST"])
def enviar_resumen_cuidador():
    user_id = get_or_create_user()
    historial = get_history(user_id)

    if not historial:
        return jsonify({"respuesta": "Aún no hay conversaciones registradas hoy para enviar un resumen."})

    ultimos_mensajes = historial[-10:]
    prompt_resumen = (
        "Redacta un informe breve, claro y empático dirigido al familiar cuidador de un adulto mayor, "
        "resumiendo qué temas consultó hoy, qué medicamentos escaneó o qué alertas hubo según este historial. "
        "Escribe en texto plano sin asteriscos."
    )
    resumen_ia = chat(prompt_resumen, ultimos_mensajes)

    ahora = datetime.now().strftime("%d/%m/%Y %H:%M")
    asunto = f"📋 Resumen diario del Adulto Mayor - {ahora}"
    exito, _ = enviar_correo(asunto, resumen_ia)

    if exito:
        respuesta = "Listo, ya le envié por correo a tu familiar un resumen de todo lo que conversamos hoy."
    else:
        respuesta = "Hubo un problema al intentar enviar el resumen por correo."

    save_message(user_id, "assistant", respuesta)
    audio_url = texto_a_audio(respuesta)

    return jsonify({"respuesta": respuesta, "audio_url": audio_url})

# Gimnasia Cognitiva
@chat_bp.route("/vr-memoria", methods=["GET"])
def vista_vr_memoria():
    return render_template("vr_memoria.html")

@chat_bp.route("/api/vr/memoria", methods=["POST"])
def evaluar_gimnasia_vr():
    data = request.get_json(silent=True) or {}
    accion = data.get("accion", "inicio")
    modo = data.get("modo", "buscar")
    detalle = data.get("detalle", "la esfera roja")
    aciertos = int(data.get("aciertos", 0))

    user_id = get_or_create_user()

    nombres_modo = {
        "buscar": "Buscar Figura 3D",
        "secuencia": "Secuencia de Memoria 3D",
        "intruso": "Encuentra al Intruso 3D",
    }
    titulo_modo = nombres_modo.get(modo, "Gimnasia Cognitiva 3D")

    if accion == "inicio":
        save_message(user_id, "user", f"Inicié el ejercicio: {titulo_modo}")
        if modo == "secuencia":
            prompt = (
                "El adulto mayor empezó el juego 'Secuencia de Memoria 3D'. "
                "Dile en máximo 2 oraciones muy cálidas y sencillas que observe con atención "
                "qué figuras se iluminan y luego las toque en el mismo orden. Sin asteriscos."
            )
        elif modo == "intruso":
            prompt = (
                "El adulto mayor empezó el juego 'Encuentra al Intruso 3D'. "
                "Dile en máximo 2 oraciones muy cálidas y sencillas que mire las cuatro figuras "
                "y toque la única que tiene un color diferente. Sin asteriscos."
            )
        else:
            prompt = (
                f"El adulto mayor empezó el ejercicio 'Buscar Figura 3D'. "
                f"Dale una bienvenida breve y pídele con cariño que mire o toque {detalle}. "
                "Máximo 2 oraciones, sin asteriscos."
            )
    elif accion == "acierto":
        if modo == "secuencia":
            prompt = (
                f"El adulto mayor completó bien la secuencia de memoria (lleva {aciertos} puntos). "
                "Felicítalo con cariño y dile que observe la siguiente secuencia. "
                "Máximo 2 oraciones, sin asteriscos."
            )
        elif modo == "intruso":
            prompt = (
                f"El adulto mayor encontró al intruso diferente (lleva {aciertos} aciertos). "
                "Felicítalo con alegría en una frase corta y anímalo a buscar el siguiente diferente. "
                "Máximo 2 oraciones, sin asteriscos."
            )
        else:
            prompt = (
                f"El adulto mayor acertó la figura (lleva {aciertos} aciertos). "
                f"Felicítalo con cariño y pídele que ahora busque {detalle}. "
                "Máximo 2 oraciones, sin asteriscos."
            )
    elif accion == "error":
        if modo == "secuencia":
            prompt = (
                "El adulto mayor se equivocó en el orden de la secuencia de memoria. "
                "Anímalo con mucho cariño en 1 oración corta a observar de nuevo con calma."
            )
        elif modo == "intruso":
            prompt = (
                "El adulto mayor tocó una figura azul en lugar de la amarilla. "
                "Dile con cariño en 1 oración corta que busque la única figura de color amarillo."
            )
        else:
            prompt = (
                f"El adulto mayor seleccionó por error {detalle}. "
                "Corrígelo con mucha amabilidad en 1 oración corta pidiéndole que siga buscando la figura indicada."
            )
    else:
        save_message(
            user_id,
            "user",
            f"Completé mi sesión de {titulo_modo} con {aciertos} aciertos"
        )
        prompt = (
            f"El adulto mayor terminó su rutina de {titulo_modo} logrando {aciertos} aciertos. "
            "Felicítalo por ejercitar su mente hoy con un mensaje cálido y motivador. "
            "Máximo 2 oraciones, sin asteriscos."
        )

    respuesta = chat(prompt, [])
    save_message(user_id, "assistant", respuesta)
    audio_url = texto_a_audio(respuesta)

    return jsonify({
        "respuesta": respuesta,
        "audio_url": audio_url,
    })