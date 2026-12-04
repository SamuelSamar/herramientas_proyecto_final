# 🤖 Asistente Inteligente para el Adulto Mayor

Aplicación web conversacional diseñada con una interfaz accesible y amigable para adultos mayores. Integra inteligencia artificial por texto y voz, recordatorios automáticos de medicamentos, monitoreo ambiental IoT, noticias automatizadas mediante RPA, consulta de clima y alertas por correo electrónico para familiares o cuidadores.

---

## 📋 Tabla de Contenidos

1. [Características Principales](#-características-principales)
2. [Arquitectura y Tecnologías](#-arquitectura-y-tecnologías)
3. [Estructura del Proyecto](#-estructura-del-proyecto)
4. [Requisitos Previos](#-requisitos-previos)
5. [Instalación y Configuración Local](#-instalación-y-configuración-local)
6. [Ejecución del Aplicativo](#-ejecución-del-aplicativo)
7. [Endpoints de Integración (IoT y RPA)](#-endpoints-de-integración-iot-y-rpa)
8. [Pipeline CI/CD (GitHub Actions)](#-pipeline-cicd-github-actions)

---

## 🚀 Características Principales

* **Chat Conversacional por Texto y Voz:** Respuestas empáticas, breves y en lenguaje cotidiano generadas mediante **Groq API**, con reconocimiento de voz desde el navegador, botones de acceso rápido y reproducción automática en audio con **gTTS**.
* **Gestión y Alarmas de Medicamentos:** Panel lateral desplegable para registrar medicamentos, dosis y horarios en **SQLite**. Evalúa automáticamente la hora local (`America/Lima`), emite una alerta hablada en el chat sin saturar el historial y envía simultáneamente un correo de aviso al familiar.
* **Monitoreo IoT de Iluminación:** Recibe lecturas en tiempo real de luz ambiental (`lux`) desde aplicaciones móviles como **Sensor Logger** u otros dispositivos IoT. Cuando detecta poca iluminación (`< 40 lux`), dispara una alerta preventiva por voz para evitar caídas o tropiezos.
* **Noticias Automatizadas con RPA:** Integra titulares, fotografías y enlaces extraídos automáticamente desde **Andina** mediante **Power Automate Desktop**, presentándolos en tarjetas visuales interactivas con opción de escuchar el resumen detallado de cada noticia por voz.
* **Clima y Notificaciones al Cuidador:** Consulta del pronóstico del clima en Lima (**Open-Meteo**), botón de alerta urgente (`🆘 Avisar a mi familiar`), envío de resumen diario de actividad generado por IA y configuración dinámica del correo destinatario desde la interfaz.

---

## 🛠️ Arquitectura y Tecnologías

* **Backend:** Python 3.11+, Flask (Blueprints), SQLite3
* **Inteligencia Artificial y Audio:** Groq API (`llama-3.1-8b-instant`), gTTS (Text-to-Speech), SpeechRecognition
* **Automatización e IoT:** Power Automate Desktop (RPA), Sensor Logger / HTTP REST (IoT)
* **Servicios Externos:** Open-Meteo API (Clima), Gmail SMTP (`smtplib`)
* **Frontend:** HTML5, CSS3 (diseño responsivo de alto contraste), JavaScript Vanilla
* **DevOps:** GitHub Actions (CI/CD)

---

## 📂 Estructura del Proyecto

```text
herramientas_proyecto_final/
├── .github/
│   └── workflows/
│       └── ci.yml                 # Pipeline de validación (CI) y despliegue (CD)
├── config/                        # Configuración general y parámetros de modelos
├── core/                          # Cliente de conexión con Groq API
├── database/
│   └── database.py                # Esquema e inicialización automática de SQLite
├── routes/
│   └── chat_routes.py             # Rutas y endpoints REST de Flask
├── services/
│   ├── audio_service.py           # Transcripción y síntesis de voz (gTTS)
│   ├── chatbot_service.py         # Lógica conversacional y prompts de IA
│   ├── database_service.py        # Operaciones CRUD de usuarios, chat y medicinas
│   ├── email_service.py           # Envío de alertas y gestión de correo destino
│   ├── iot_service.py             # Procesamiento y umbral del sensor de luz (lux)
│   └── weather_service.py         # Consulta meteorológica de Lima
├── static/
│   ├── css/styles.css             # Estilos de la interfaz accesible
│   └── js/
│       ├── chat.js                # Lógica de chat, alarmas, IoT y tarjetas RPA
│       └── audio_recorder.js      # Grabación de micrófono desde el navegador
├── templates/
│   ├── index.html                 # Interfaz principal (Sidebar + Chat)
│   └── ar_medicamentos.html       # Vista complementaria WebAR
├── tests/                         # Pruebas automatizadas
├── .env.example                   # Plantilla de variables de entorno
├── .gitignore                     # Exclusión de entorno virtual, credenciales y BD local
├── app.py                         # Punto de entrada principal del servidor Flask
├── requirements.txt               # Dependencias de Python
└── README.md                      # Documentación del proyecto

## 📦 Requisitos Previos

Antes de instalar el proyecto, asegúrate de contar con:

1. **Python 3.11** o superior instalado.
2. **Git** instalado en el sistema.
3. Una **API Key de Groq** gratuita obtenida en [console.groq.com](https://console.groq.com).
4. Una cuenta de **Gmail** con **Verificación en 2 pasos** activada y una **Contraseña de aplicación** generada para el envío de correos por SMTP.

---

## ⚙️ Instalación y Configuración Local

1. **Clonar el repositorio:**
   ```bash
   git clone [https://github.com/SamuelSamar/herramientas_proyecto_final.git](https://github.com/SamuelSamar/herramientas_proyecto_final.git)
   cd herramientas_proyecto_final
   ```

2. **Crear y activar el entorno virtual:**
   * **En Windows (PowerShell / CMD / Git Bash):**
```bash
python -m venv venv

# En CMD / PowerShell:
venv\Scripts\activate

# En Git Bash:
source venv/Scripts/activate
```
   * **En Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

3. **Instalar las dependencias:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
   *(Nota: Si ejecutas el proyecto en Windows, instala también `tzdata` si no está en `requirements.txt` para el manejo de la zona horaria `America/Lima`: `pip install tzdata`).*

4. **Configurar las variables de entorno:**
   Copia el archivo `.env.example` y renómbralo a `.env` en la raíz del proyecto, completando tus propias credenciales:
   ```env
   GROQ_API_KEY=gsk_tu_api_key_de_groq
   GROQ_MODEL=llama-3.1-8b-instant
   EMAIL_SENDER=tu_correo@gmail.com
   EMAIL_PASSWORD=tu_contrasena_de_aplicacion_gmail
   CAREGIVER_EMAIL=correo_familiar@gmail.com
   ```

---

## ▶️ Ejecución del Aplicativo

1. Con el entorno virtual activo, inicia el servidor Flask:
   ```bash
   python app.py
   ```
2. Abre tu navegador web e ingresa a:
   ```text
   [http://127.0.0.1:5000](http://127.0.0.1:5000)
   ```
   *(Al arrancar por primera vez, la aplicación creará automáticamente el archivo `database/asistente.db` junto con las tablas `users`, `conversations` y `medications`).*

---

## 🔌 Endpoints de Integración (IoT y RPA)

### 1. Sensor IoT de Iluminación (`POST /api/iot/luz`)
Recibe lecturas de luminosidad desde la app móvil **Sensor Logger** (configurando la URL de envío HTTP hacia `http://<TU_IP_LOCAL>:5000/api/iot/luz`) o mediante cualquier cliente HTTP con el siguiente formato JSON:
```json
{
  "lux": 25
}
```
* **Umbral de alerta:** Valores menores a `40 lux` cambian el estado ambiental a `"Oscuro"` y activan el aviso por voz en pantalla.

### 2. Robot RPA de Noticias (`POST /api/rpa/noticias`)
Recibe noticias extraídas por **Power Automate Desktop** en formato `text/plain`, separando los campos de cada noticia por `|||` (imagen, enlace y título) y cada bloque por `###`:
```text
[https://portal.andina.pe/imagen1.webp](https://portal.andina.pe/imagen1.webp)|||[https://andina.pe/noticia1.aspx](https://andina.pe/noticia1.aspx)|||Titular de la noticia 1###
```
* El backend filtra duplicados automáticamente y conserva hasta las **6 noticias principales** en `database/noticias_rpa.json`.

---