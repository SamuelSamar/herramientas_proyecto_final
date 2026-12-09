import sqlite3
import pytest
from app import app as flask_app
import services.database_service as db_service
import services.iot_service as iot_service
import routes.chat_routes as chat_routes


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Crea una base de datos SQLite limpia y temporal para cada prueba."""
    db_file = tmp_path / "test_asistente.db"

    def _get_test_connection():
        return sqlite3.connect(db_file)

    conn = _get_test_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE medications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            dose TEXT NOT NULL,
            schedule_time TEXT NOT NULL,
            last_notified_date TEXT DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()

    monkeypatch.setattr(db_service, "get_connection", _get_test_connection)
    return db_file


@pytest.fixture(autouse=True)
def reset_iot_state(monkeypatch):
    """Reinicia el estado en memoria del sensor IoT y evita envío real de correos."""
    iot_service.estado_sensor.update({
        "lux": None,
        "estado": "Sin lectura",
        "actualizado": None,
        "alerta_activa": False,
        "alerta_pendiente_voz": False,
    })
    monkeypatch.setattr(iot_service, "enviar_correo", lambda asunto, cuerpo: (True, "OK"))


@pytest.fixture
def client(temp_db, tmp_path, monkeypatch):
    """Cliente de pruebas Flask con servicios externos simulados (mocks)."""
    flask_app.config["TESTING"] = True

    monkeypatch.setattr(chat_routes, "texto_a_audio", lambda texto: "/static/audio/mock.mp3")
    monkeypatch.setattr(chat_routes, "chat", lambda msg, hist: "Respuesta simulada del asistente.")
    monkeypatch.setattr(chat_routes, "enviar_correo", lambda asunto, cuerpo: (True, "Enviado"))
    monkeypatch.setattr(chat_routes, "obtener_clima_lima", lambda: "En Lima hay 22 grados y cielo despejado.")
    monkeypatch.setattr(chat_routes, "RUTA_NOTICIAS", tmp_path / "noticias_rpa.json")

    with flask_app.test_client() as test_client:
        yield test_client