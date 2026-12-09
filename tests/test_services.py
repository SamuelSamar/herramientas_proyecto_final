from services import database_service, iot_service, chatbot_service


def test_iot_detecta_oscuridad_y_consume_alerta_una_vez():
    estado = iot_service.registrar_lectura_luz(25.4)

    assert estado["lux"] == 25.4
    assert estado["estado"] == "Oscuro"
    # La alerta de voz debe consumirse solo una vez mientras siga oscuro
    assert iot_service.consumir_alerta_voz() is True
    assert iot_service.consumir_alerta_voz() is False

    # Si vuelve a iluminarse, resetea el ciclo
    estado_luz = iot_service.registrar_lectura_luz(120)
    assert estado_luz["estado"] == "Iluminado"


def test_medicamentos_crud_y_alarma_unica_por_dia(temp_db):
    med = database_service.add_medication("Losartán 50mg", "1 pastilla", "08:30")
    assert med["id"] is not None

    lista = database_service.get_medications()
    assert len(lista) == 1
    assert lista[0]["name"] == "Losartán 50mg"

    # Primera verificación a la hora exacta dispara la alarma
    pendientes = database_service.check_due_medications("2026-12-09", "08:30")
    assert len(pendientes) == 1

    # Segunda verificación el mismo día no debe repetirla
    repetidos = database_service.check_due_medications("2026-12-09", "08:30")
    assert len(repetidos) == 0

    database_service.delete_medication(med["id"])
    assert database_service.get_medications() == []


def test_chatbot_construye_prompt_con_historial(monkeypatch):
    capturado = {}

    def fake_groq(prompt):
        capturado["prompt"] = prompt
        return "Hola, con mucho gusto te ayudo."

    monkeypatch.setattr(chatbot_service, "generate_response_groq", fake_groq)

    historial = [{"role": "user", "content": "Buenos días"}]
    respuesta = chatbot_service.chat("¿Qué hora es?", historial)

    assert respuesta == "Hola, con mucho gusto te ayudo."
    assert "user: Buenos días" in capturado["prompt"]
    assert "Usuario: ¿Qué hora es?" in capturado["prompt"]