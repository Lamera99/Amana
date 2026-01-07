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
time = np.linspace(0, duration, len(y))

# === RMS (ENERGÍA) ===
rms = librosa.feature.rms(y=y)[0]
rms_times = librosa.frames_to_time(range(len(rms)), sr=sr)

# Normalizamos RMS para que encaje visualmente
rms_norm = rms / np.max(rms)

# === Video ===
video = cv2.VideoCapture("video.mp4")
fps = video.get(cv2.CAP_PROP_FPS)
width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

graph_height = 180
new_height = height + graph_height

# === Video de salida ===
out = cv2.VideoWriter(
    "video_espectro_1.mp4",
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, new_height)
)

# === Gráfica ===
fig, ax = plt.subplots(figsize=(width / 100, graph_height / 100))

# Forma de onda
ax.plot(time, y, color="#1f77b4", alpha=0.5, label="Onda")

# RMS
ax.plot(
    rms_times,
    rms_norm * 0.8 - 0.9,   # desplazamos RMS hacia abajo
    color="#003366",
    linewidth=2,
    label="Energía (RMS)"
)

ax.set_xlim(0, duration)
ax.set_ylim(-1, 1)
ax.axis("off")

cursor = ax.axvline(0, color="#1f77b4", linewidth=2)

while video.isOpened():
    ret, frame = video.read()
    if not ret:
        break

    current_frame = int(video.get(cv2.CAP_PROP_POS_FRAMES))
    current_time = current_frame / fps

    cursor.set_xdata([current_time, current_time])

    fig.canvas.draw()
    graph_img = np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8)
    graph_img = graph_img.reshape(fig.canvas.get_width_height()[::-1] + (4,))
    graph_img = graph_img[:, :, :3]

    graph_img = cv2.resize(graph_img, (width, graph_height))

    combined = np.zeros((new_height, width, 3), dtype=np.uint8)
    combined[0:height, :, :] = frame
    combined[height:new_height, :, :] = graph_img

    out.write(combined)

video.release()
out.release()
plt.close()
