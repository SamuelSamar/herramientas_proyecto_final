const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const chatMessages = document.getElementById("chat-messages");
const assistantAudio = document.getElementById("assistant-audio");
const replayBtn = document.getElementById("replay-btn");
const climaBtn = document.getElementById("btn-clima");
const quickBtns = document.querySelectorAll(".quick-btn[data-prompt]");
const noticiasBtn = document.getElementById("btn-noticias");
const luxBadge = document.getElementById("lux-badge");
const alertaBtn = document.getElementById("btn-alerta");
const resumenBtn = document.getElementById("btn-resumen");
const notifyForm = document.getElementById("notify-form");
const notifyEmailInput = document.getElementById("notify-email-input");
const currentEmailLabel = document.getElementById("current-email-label");
const notifyFeedback = document.getElementById("notify-feedback");
const notifyDropdown = document.getElementById("notify-dropdown");
const medForm = document.getElementById("med-form");
const medsList = document.getElementById("meds-list");
const medsCount = document.getElementById("meds-count");
const medFeedback = document.getElementById("med-feedback");

if (notifyForm) {
    notifyForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const correo = notifyEmailInput.value.trim();
        if (!correo) return;

        try {
            const res = await fetch("/api/correo/configurar", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ correo }),
            });
            const data = await res.json();

            if (res.ok) {
                currentEmailLabel.textContent = data.correo;
                notifyFeedback.style.color = "#4ade80";
                notifyFeedback.textContent = "✓ Correo guardado correctamente.";
                setTimeout(() => {
                    notifyFeedback.textContent = "";
                    notifyDropdown.removeAttribute("open");
                }, 1500);
            } else {
                notifyFeedback.style.color = "#f87171";
                notifyFeedback.textContent = data.error || "No se pudo guardar el correo.";
            }
        } catch (err) {
            notifyFeedback.style.color = "#f87171";
            notifyFeedback.textContent = "Error de conexión al guardar.";
        }
    });
}

// Monitoreo automático en tiempo real cada 3 segundos
setInterval(async () => {
    try {
        const res = await fetch("/api/iot/luz/estado");
        if (!res.ok) return;
        const data = await res.json();

        if (data.lux !== null) {
            const icono = data.estado === "Oscuro" ? "🌙" : "☀️";
            luxBadge.textContent = `${icono} ${data.lux} lux (${data.estado})`;
            luxBadge.classList.toggle("dark", data.estado === "Oscuro");
        }

        // Si el sensor detectó oscuridad repentina, el asistente habla solo
        if (data.alerta_disparada && data.respuesta) {
            appendMessage("assistant", data.respuesta);
            playAssistantAudio(data.audio_url);
        }
    } catch (err) {
        // Silenciar errores de red intermitentes en el polling
    }
}, 3000);

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendMessage(role, text) {
    const wrapper = document.createElement("div");
    wrapper.className = `message ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = role === "user" ? "🧑" : "🤖";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;

    wrapper.appendChild(avatar);
    wrapper.appendChild(bubble);
    chatMessages.appendChild(wrapper);
    scrollToBottom();
    return bubble;
}

function playAssistantAudio(url) {
    if (!url) return;
    assistantAudio.src = url;
    assistantAudio.play().catch((err) => {
        console.warn("Reproducción automática bloqueada:", err);
    });
}

async function enviarPreguntaTexto(mensaje, textoVisibleUsuario = null) {
    const textoMostrar = textoVisibleUsuario || mensaje;
    appendMessage("user", textoMostrar);
    const loadingBubble = appendMessage("assistant", "Pensando...");

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mensaje }),
        });
        const data = await res.json();

        if (res.ok) {
            loadingBubble.textContent = data.respuesta;
            playAssistantAudio(data.audio_url);
        } else {
            loadingBubble.textContent = data.error || "Ocurrió un error.";
        }
    } catch (error) {
        loadingBubble.textContent = "Error de conexión con el servidor.";
    }
}

// Botón especial: Clima en Lima (API real)
if (climaBtn) {
    climaBtn.addEventListener("click", async () => {
        appendMessage("user", "¿Cómo está el clima en Lima hoy?");
        const loadingBubble = appendMessage("assistant", "Consultando el clima de Lima...");

        try {
            const res = await fetch("/api/clima", { method: "POST" });
            const data = await res.json();

            if (res.ok) {
                loadingBubble.textContent = data.respuesta;
                playAssistantAudio(data.audio_url);
            } else {
                loadingBubble.textContent = "No pude obtener el clima en este momento.";
            }
        } catch (error) {
            loadingBubble.textContent = "Error de conexión al consultar el clima.";
        }
    });
}

// Botón RPA: Noticias de hoy
if (noticiasBtn) {
    noticiasBtn.addEventListener("click", async () => {
        appendMessage("user", "Cuéntame las noticias de hoy");
        const loadingBubble = appendMessage("assistant", "Revisando las noticias del día...");

        try {
            const res = await fetch("/api/noticias", { method: "POST" });
            const data = await res.json();

            if (res.ok) {
                loadingBubble.textContent = data.respuesta;
                playAssistantAudio(data.audio_url);

                if (data.noticias && data.noticias.length > 0) {
                    const grid = document.createElement("div");
                    grid.className = "news-cards-grid";

                    data.noticias.forEach((item) => {
                        const card = document.createElement("article");
                        card.className = "news-card";

                        const imgHtml = item.imagen
                            ? `<img src="${item.imagen}" alt="Imagen noticia" class="news-card-img" onerror="this.style.display='none'">`
                            : "";

                        const linkHtml = item.enlace
                            ? `<a href="${item.enlace}" target="_blank" rel="noopener" class="news-card-link">🔗 Ver nota</a>`
                            : "";

                        card.innerHTML = `
                            ${imgHtml}
                            <div class="news-card-body">
                                <h3 class="news-card-title">${item.titulo}</h3>
                                <div class="news-card-actions">
                                    <button type="button" class="news-card-btn">🔊 Escuchar detalle</button>
                                    ${linkHtml}
                                </div>
                            </div>
                        `;

                        // Al tocar "Escuchar detalle", el asistente explica esa noticia en específico
                        const detailBtn = card.querySelector(".news-card-btn");
                        detailBtn.addEventListener("click", () => {
                            enviarPreguntaTexto(
                                `Explícame con calma y en palabras sencillas de qué trata esta noticia: "${item.titulo}"`,
                                `📰 Detalle: ${item.titulo}`
                            );
                        });

                        grid.appendChild(card);
                    });

                    loadingBubble.appendChild(grid);
                    scrollToBottom();
                }
            } else {
                loadingBubble.textContent = "No pude leer las noticias en este momento.";
            }
        } catch (error) {
            loadingBubble.textContent = "Error de conexión al consultar las noticias.";
        }
    });
}

// Botón urgente: Avisar a mi familiar por correo
if (alertaBtn) {
    alertaBtn.addEventListener("click", async () => {
        alertaBtn.disabled = true;
        appendMessage("user", "🆘 Necesito ayuda, avisa a mi familiar");
        const loadingBubble = appendMessage("assistant", "Enviando aviso urgente por correo a tu familiar...");

        try {
            const res = await fetch("/api/correo/alerta", { method: "POST" });
            const data = await res.json();

            if (res.ok) {
                loadingBubble.textContent = data.respuesta;
                playAssistantAudio(data.audio_url);
            } else {
                loadingBubble.textContent = data.error || "No se pudo enviar la alerta.";
            }
        } catch (error) {
            loadingBubble.textContent = "Error de conexión al intentar enviar el correo.";
        } finally {
            alertaBtn.disabled = false;
        }
    });
}

// Botón opcional: Enviar resumen diario de actividad al cuidador
if (resumenBtn) {
    resumenBtn.addEventListener("click", async () => {
        resumenBtn.disabled = true;
        appendMessage("user", "Envía un resumen de hoy a mi familiar");
        const loadingBubble = appendMessage("assistant", "Preparando el resumen del día y enviándolo por correo...");

        try {
            const res = await fetch("/api/correo/resumen", { method: "POST" });
            const data = await res.json();

            if (res.ok) {
                loadingBubble.textContent = data.respuesta;
                playAssistantAudio(data.audio_url);
            } else {
                loadingBubble.textContent = data.error || "No se pudo enviar el resumen.";
            }
        } catch (error) {
            loadingBubble.textContent = "Error de conexión al enviar el resumen.";
        } finally {
            resumenBtn.disabled = false;
        }
    });
}

// Botones predefinidos para el adulto mayor
quickBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
        const promptCompleto = btn.getAttribute("data-prompt");
        const etiquetaBoton = btn.textContent.trim();
        enviarPreguntaTexto(promptCompleto, etiquetaBoton);
    });
});

// Envío manual por teclado
chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const mensaje = userInput.value.trim();
    if (!mensaje) return;
    userInput.value = "";
    enviarPreguntaTexto(mensaje);
});

// Repetir el último audio del asistente
replayBtn.addEventListener("click", () => {
    if (assistantAudio.src) {
        assistantAudio.currentTime = 0;
        assistantAudio.play();
    }
});

scrollToBottom();

function actualizarContadorMeds() {
    if (medsCount && medsList) {
        medsCount.textContent = medsList.children.length;
    }
}

if (medForm) {
    medForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = document.getElementById("med-name").value.trim();
        const dose = document.getElementById("med-dose").value.trim();
        const schedule_time = document.getElementById("med-time").value.trim();

        if (!name || !dose || !schedule_time) return;

        try {
            const res = await fetch("/api/medicamentos", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name, dose, schedule_time }),
            });
            const data = await res.json();

            if (res.ok) {
                const med = data.medicamento;
                const li = document.createElement("li");
                li.className = "med-item";
                li.setAttribute("data-id", med.id);
                li.innerHTML = `
                    <div class="med-info">
                        <strong>💊 ${med.name}</strong>
                        <span>${med.dose} — ⏰ ${med.schedule_time}</span>
                    </div>
                    <button type="button" class="btn-del-med" onclick="eliminarMedicamento(${med.id})">✕</button>
                `;
                medsList.appendChild(li);
                actualizarContadorMeds();
                medForm.reset();
                medFeedback.style.color = "#4ade80";
                medFeedback.textContent = "✓ Medicamento guardado.";
                setTimeout(() => (medFeedback.textContent = ""), 2000);
            } else {
                medFeedback.style.color = "#f87171";
                medFeedback.textContent = data.error || "Error al registrar.";
            }
        } catch (err) {
            medFeedback.style.color = "#f87171";
            medFeedback.textContent = "Error de conexión.";
        }
    });
}

async function eliminarMedicamento(id) {
    try {
        const res = await fetch(`/api/medicamentos/${id}`, { method: "DELETE" });
        if (res.ok) {
            const item = medsList.querySelector(`li[data-id="${id}"]`);
            if (item) item.remove();
            actualizarContadorMeds();
        }
    } catch (err) {
        console.error("Error al eliminar medicamento:", err);
    }
}

// Verificación automática de horarios de medicamentos cada 10 segundos
setInterval(async () => {
    try {
        const res = await fetch("/api/medicamentos/alarma");
        if (!res.ok) return;
        const data = await res.json();

        if (data.alarma && data.respuesta) {
            // Muestra la alerta en el chat en vivo y la reproduce por voz sin guardarla en BD
            appendMessage("assistant", data.respuesta);
            playAssistantAudio(data.audio_url);
        }
    } catch (err) {
    }
}, 10000);
