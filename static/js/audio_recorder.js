const recordBtn = document.getElementById("record-btn");
const recordText = document.getElementById("record-text");
const timerDisplay = document.getElementById("timer");

let isRecording = false;
let audioContext = null;
let mediaStream = null;
let processor = null;
let audioChunks = [];
let timerInterval = null;
let secondsElapsed = 0;

function formatTime(sec) {
    const mins = String(Math.floor(sec / 60)).padStart(2, "0");
    const secs = String(sec % 60).padStart(2, "0");
    return `${mins}:${secs}`;
}

function encodeWAV(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);

    const writeString = (offset, string) => {
        for (let i = 0; i < string.length; i++) {
            view.setUint8(offset + i, string.charCodeAt(i));
        }
    };

    writeString(0, "RIFF");
    view.setUint32(4, 36 + samples.length * 2, true);
    writeString(8, "WAVE");
    writeString(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeString(36, "data");
    view.setUint32(40, samples.length * 2, true);

    let offset = 44;
    for (let i = 0; i < samples.length; i++, offset += 2) {
        const s = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }

    return new Blob([view], { type: "audio/wav" });
}

async function startRecording() {
    mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const source = audioContext.createMediaStreamSource(mediaStream);

    processor = audioContext.createScriptProcessor(4096, 1, 1);
    audioChunks = [];

    processor.onaudioprocess = (e) => {
        if (!isRecording) return;
        const inputData = e.inputBuffer.getChannelData(0);
        audioChunks.push(new Float32Array(inputData));
    };

    source.connect(processor);
    processor.connect(audioContext.destination);

    isRecording = true;
    recordBtn.classList.add("recording");
    recordText.textContent = "Escuchando... Toca para enviar";
    secondsElapsed = 0;
    timerDisplay.textContent = "00:00";

    timerInterval = setInterval(() => {
        secondsElapsed++;
        timerDisplay.textContent = formatTime(secondsElapsed);
    }, 1000);
}

async function stopRecordingAndSend() {
    isRecording = false;
    clearInterval(timerInterval);
    recordBtn.classList.remove("recording");
    recordText.textContent = "Presiona para hablar";

    processor.disconnect();
    mediaStream.getTracks().forEach((track) => track.stop());

    const totalLength = audioChunks.reduce((acc, arr) => acc + arr.length, 0);
    const merged = new Float32Array(totalLength);
    let offset = 0;
    for (const chunk of audioChunks) {
        merged.set(chunk, offset);
        offset += chunk.length;
    }

    const wavBlob = encodeWAV(merged, audioContext.sampleRate);
    await audioContext.close();

    const loadingBubble = appendMessage("assistant", "Escuchando y entendiendo tu mensaje...");
    const formData = new FormData();
    formData.append("audio", wavBlob, "grabacion.wav");

    try {
        const res = await fetch("/api/audio", {
            method: "POST",
            body: formData,
        });
        const data = await res.json();

        if (res.ok) {
            loadingBubble.parentElement.remove();
            appendMessage("user", data.mensaje_usuario);
            appendMessage("assistant", data.respuesta);
            playAssistantAudio(data.audio_url);
        } else {
            loadingBubble.textContent = data.error || "No se pudo procesar el audio.";
        }
    } catch (error) {
        loadingBubble.textContent = "Error al enviar el audio al servidor.";
    } finally {
        timerDisplay.textContent = "00:00";
    }
}

recordBtn.addEventListener("click", async () => {
    try {
        if (!isRecording) {
            await startRecording();
        } else {
            await stopRecordingAndSend();
        }
    } catch (err) {
        alert("No se pudo acceder al micrófono. Verifica los permisos del navegador.");
    }
});