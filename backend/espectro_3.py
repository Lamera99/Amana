import matplotlib
matplotlib.use("Agg")

import cv2
import librosa
import numpy as np
import matplotlib.pyplot as plt
import torch
from transformers import AutoProcessor, AutoModelForAudioClassification
import subprocess
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.audio.io.AudioFileClip import AudioFileClip


# === Archivos ===
video_path = "video_recortado.mp4"
temp_audio = "temp_audio.wav"
output_video = "video_final_r.mp4"

# === Extraer audio del video a WAV temporal ===
subprocess.run([
    "ffmpeg", "-y", "-i", video_path,
    "-ar", "16000", "-ac", "1", temp_audio
])

# === Cargar audio con librosa ===
y, sr = librosa.load(temp_audio, sr=16000)
duration = librosa.get_duration(y=y, sr=sr)

# RMS para gráfica
rms = librosa.feature.rms(y=y)[0]
rms_times = librosa.frames_to_time(range(len(rms)), sr=sr)
rms_norm = rms / np.max(rms)

# === Cargar video ===
video = cv2.VideoCapture(video_path)
fps = video.get(cv2.CAP_PROP_FPS)
width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
graph_height = 200
new_height = height + graph_height

out = cv2.VideoWriter(
    output_video,
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, new_height)
)

# === Cargar modelo MERaLiON-SER ===
repo_id = "MERaLiON/MERaLiON-SER-v1"
processor = AutoProcessor.from_pretrained(repo_id)
model = AutoModelForAudioClassification.from_pretrained(repo_id, trust_remote_code=True)
model.eval()

emo_map = ["Neutral","Happy","Sad","Angry","Fearful","Disgusted","Surprised"]
color_map = {
    "Neutral": (200, 200, 200),
    "Happy": (0, 255, 0),
    "Sad": (0, 0, 255),
    "Angry": (0, 0, 128),
    "Fearful": (128, 0, 128),
    "Disgusted": (0, 128, 0),
    "Surprised": (255, 128, 0)
}

# === Ventanas de audio para análisis de emociones ===
window_size = 1.0  # segundos
hop_samples = int(sr * window_size / 2)  # 50% overlap
pred_emotions = []
pred_times = []

print("Analizando audio del video por ventanas de 1s...")

start = 0
while start < len(y):
    end = min(len(y), start + int(sr * window_size))
    segment = y[start:end]

    # Pad si es menor a 1s
    if len(segment) < int(sr*window_size):
        segment = np.pad(segment, (0, int(sr*window_size)-len(segment)))

    segment_list = segment.tolist()
    inputs = processor([segment_list], sampling_rate=sr, return_tensors="pt")

    with torch.inference_mode():
        outputs = model(**inputs)
    pred_id = torch.argmax(outputs["logits"], dim=-1).item()
    estado = emo_map[pred_id]

    time_center = (start+end)/2/sr
    pred_times.append(time_center)
    pred_emotions.append(estado)

    print(f"Tiempo {time_center:.2f}s → Emocion: {estado}")

    start += hop_samples

# === Configurar gráfica ===
fig, ax = plt.subplots(figsize=(width/100, graph_height/100))
time = np.linspace(0, duration, len(y))
ax.plot(time, y, color="#1f77b4", alpha=0.4)
ax.plot(rms_times, rms_norm*0.8-0.9, color="#003366", linewidth=2)
ax.set_xlim(0, duration)
ax.set_ylim(-1, 1)
ax.axis("off")
cursor = ax.axvline(0, color="#1f77b4", linewidth=2)

# === Loop por frames del video ===
frame_idx = 0
while video.isOpened():
    ret, frame = video.read()
    if not ret:
        break

    current_time = frame_idx / fps
    cursor.set_xdata([current_time, current_time])

    # Seleccionar emoción más cercana
    nearest_idx = np.argmin(np.abs(np.array(pred_times) - current_time))
    estado = pred_emotions[nearest_idx]
    color = color_map.get(estado, (255, 255, 255))

    # Render gráfica
    fig.canvas.draw()
    graph_img = np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8)
    graph_img = graph_img.reshape(fig.canvas.get_width_height()[::-1] + (4,))[:, :, :3]
    graph_img = cv2.resize(graph_img, (width, graph_height))

    # Combinar frame + gráfica
    combined = np.zeros((new_height, width, 3), dtype=np.uint8)
    combined[0:height] = frame
    combined[height:new_height] = graph_img

    # Texto con emoción
    cv2.putText(
        combined,
        f"Emocion detectada: {estado}",
        (20, height + graph_height - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        color,
        2,
        cv2.LINE_AA
    )

    out.write(combined)
    frame_idx += 1

video.release()
out.release()
plt.close()
print("Proceso terminado ✅")

# === Mantener audio original del video ===

video_clip = VideoFileClip(video_path)
final_clip = VideoFileClip(output_video).with_audio(video_clip.audio)
final_clip.write_videofile("video_final_con_audio.mp4", codec="libx264", audio_codec="aac")
