import matplotlib
matplotlib.use("Agg")

import cv2
import librosa
import numpy as np
import matplotlib.pyplot as plt

# === Audio ===
audio_file = "audio.wav"
y, sr = librosa.load(audio_file, sr=16000)
duration = librosa.get_duration(y=y, sr=sr)

# RMS
rms = librosa.feature.rms(y=y)[0]
rms_times = librosa.frames_to_time(range(len(rms)), sr=sr)
rms_norm = rms / np.max(rms)

# === Video ===
video = cv2.VideoCapture("video.mp4")
fps = video.get(cv2.CAP_PROP_FPS)
width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

graph_height = 200
new_height = height + graph_height

out = cv2.VideoWriter(
    "video_espectro_2.mp4",
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, new_height)
)

# === Gráfica ===
fig, ax = plt.subplots(figsize=(width / 100, graph_height / 100))
time = np.linspace(0, duration, len(y))
ax.plot(time, y, color="#1f77b4", alpha=0.4)
ax.plot(
    rms_times,
    rms_norm * 0.8 - 0.9,
    color="#003366",
    linewidth=2
)

ax.set_xlim(0, duration)
ax.set_ylim(-1, 1)
ax.axis("off")

cursor = ax.axvline(0, color="#1f77b4", linewidth=2)

# === Loop ===
while video.isOpened():
    ret, frame = video.read()
    if not ret:
        break

    frame_idx = int(video.get(cv2.CAP_PROP_POS_FRAMES))
    current_time = frame_idx / fps

    cursor.set_xdata([current_time, current_time])

    # RMS del momento actual
    rms_idx = np.argmin(np.abs(rms_times - current_time))
    energy = rms_norm[rms_idx]

    # Texto dinámico
    if energy > 0.6:
        estado = "ALTA INTENSIDAD (posible llanto)"
        color = (0, 0, 255)
    elif energy > 0.2:
        estado = "VOZ NORMAL"
        color = (0, 200, 255)
    else:
        estado = "SILENCIO / CALMA"
        color = (200, 200, 255)

    # Render gráfica
    fig.canvas.draw()
    graph_img = np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8)
    graph_img = graph_img.reshape(fig.canvas.get_width_height()[::-1] + (4,))
    graph_img = graph_img[:, :, :3]
    graph_img = cv2.resize(graph_img, (width, graph_height))

    # Frame combinado
    combined = np.zeros((new_height, width, 3), dtype=np.uint8)
    combined[0:height] = frame
    combined[height:new_height] = graph_img

    # Texto en el video
    cv2.putText(
        combined,
        f"Estado de la voz: {estado}",
        (20, height + graph_height - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        color,
        2,
        cv2.LINE_AA
    )

    out.write(combined)

video.release()
out.release()
plt.close()
