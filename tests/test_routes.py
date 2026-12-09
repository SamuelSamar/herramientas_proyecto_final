from datetime import datetime
from zoneinfo import ZoneInfo


def test_rutas_html_principales(client):
    assert client.get("/").status_code == 200
    assert client.get("/vr-memoria").status_code == 200


def test_api_chat_valido_y_vacio(client):
    res_vacio = client.post("/api/chat", json={"mensaje": "   "})
    assert res_vacio.status_code == 400

    res_ok = client.post("/api/chat", json={"mensaje": "Hola asistente"})
    data = res_ok.get_json()
    assert res_ok.status_code == 200
    assert data["respuesta"] == "Respuesta simulada del asistente."
    assert data["audio_url"] == "/static/audio/mock.mp3"


def test_api_iot_flujo_completo(client):
    # Sin campo lux debe devolver 400
    assert client.post("/api/iot/luz", json={}).status_code == 400

    # Formato anidado de Sensor Logger con baja iluminación
    payload_sensor = {
        "payload": [
            {"name": "illuminance", "values": {"lux": 18}}
        ]
    }
    res_post = client.post("/api/iot/luz", json=payload_sensor)
    assert res_post.status_code == 200

    res_estado = client.get("/api/iot/luz/estado")
    data = res_estado.get_json()
    assert data["estado"] == "Oscuro"
    assert data["alerta_disparada"] is True
    assert "18.0 lux" in data["respuesta"]


def test_api_medicamentos_y_disparo_alarma(client):
    ahora_lima = datetime.now(ZoneInfo("America/Lima")).strftime("%H:%M")

    res_crear = client.post("/api/medicamentos", json={
        "name": "Paracetamol 500mg",
        "dose": "1 tableta",
        "schedule_time": ahora_lima,
    })
    assert res_crear.status_code == 201
    med_id = res_crear.get_json()["medicamento"]["id"]

    res_alarma = client.get("/api/medicamentos/alarma")
    data_alarma = res_alarma.get_json()
    assert data_alarma["alarma"] is True
    assert "Paracetamol 500mg" in data_alarma["respuesta"]

    res_del = client.delete(f"/api/medicamentos/{med_id}")
    assert res_del.status_code == 200


def test_api_rpa_noticias_parseo_y_lectura(client):
    payload_rpa = (
        "Clima favorable en la costa|||/img/foto1.webp|||/noticia-1###"
        "Clima favorable en la costa|||/img/foto1.webp|||/noticia-1###"
        "Campaña de salud gratuita|||https://andina.pe/img2.jpg|||https://andina.pe/nota2"
    )
    res_rpa = client.post("/api/rpa/noticias", data=payload_rpa)
    assert res_rpa.status_code == 200
    assert res_rpa.get_json()["total"] == 2

    res_leer = client.post("/api/noticias")
    data = res_leer.get_json()
    assert res_leer.status_code == 200
    assert len(data["noticias"]) == 2
    assert data["noticias"][0]["imagen"] == "https://andina.pe/img/foto1.webp"


def test_api_vr_memoria_y_alertas_correo(client):
    res_vr = client.post("/api/vr/memoria", json={
        "accion": "acierto",
        "modo": "intruso",
        "aciertos": 3,
    })
    assert res_vr.status_code == 200
    assert "respuesta" in res_vr.get_json()

    res_sos = client.post("/api/correo/alerta")
    assert res_sos.status_code == 200
    assert "aviso urgente" in res_sos.get_json()["respuesta"]