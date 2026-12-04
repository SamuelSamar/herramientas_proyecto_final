import requests

CODIGOS_CLIMA = {
    0: "despejado y con sol",
    1: "mayormente despejado",
    2: "parcialmente nublado",
    3: "nublado",
    45: "con neblina",
    48: "con neblina",
    51: "con garúa ligera",
    53: "con garúa moderada",
    55: "con garúa",
    61: "con lluvia ligera",
    63: "con lluvia moderada",
    80: "con lloviznas pasajeras",
}

def obtener_clima_lima():
    url = "https://api.open-meteo.com/v1/forecast"
    parametros = {
        "latitude": -12.0464,
        "longitude": -77.0428,
        "current": "temperature_2m,relative_humidity_2m,weather_code",
        "timezone": "America/Lima",
    }

    try:
        respuesta = requests.get(url, params=parametros, timeout=8)
        respuesta.raise_for_status()
        datos = respuesta.json().get("current", {})

        temp = round(datos.get("temperature_2m", 0))
        humedad = datos.get("relative_humidity_2m", 0)
        codigo = datos.get("weather_code", 2)
        descripcion = CODIGOS_CLIMA.get(codigo, "templado")

        if temp <= 18:
            consejo = "Te recomiendo abrigarte con una chompa ligera para no sentir frío."
        elif temp >= 25:
            consejo = "Hace algo de calor, recuerda tomar un vaso de agua fresca y usar ropa ligera."
        else:
            consejo = "El clima está agradable, ideal para estar cómodo en casa o dar un paseo tranquilo."

        return (
            f"Hoy en Lima estamos a {temp} grados, el cielo está {descripcion} "
            f"y hay {humedad} por ciento de humedad. {consejo}"
        )
    except Exception as e:
        print(f"Error al consultar el clima de Lima: {e}")
        return (
            "En este momento no pude revisar el pronóstico del clima en Lima, "
            "pero recuerda mantenerte abrigado si sientes fresco y tomar agua."
        )