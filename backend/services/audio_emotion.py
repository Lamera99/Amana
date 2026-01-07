import matplotlib
matplotlib.use("Agg")


import cv2
import librosa
import numpy as np
import matplotlib.pyplot as plt
import torch
import subprocess
from transformers import AutoProcessor, AutoModelForAudioClassification
from moviepy.video.io.VideoFileClip import VideoFileClip


def analizar_emocion_audio(video_path: str, output_dir="outputs"):
    import os
    import subprocess

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(BASE_DIR, output_dir)
    os.makedirs(output_dir, exist_ok=True)

    temp_audio = os.path.join(output_dir, "temp_audio.wav")

    subprocess.run([
        "ffmpeg", "-y", "-i", video_path,
        "-ar", "16000", "-ac", "1", temp_audio
    ], check=True)

    if not os.path.isfile(temp_audio):
        raise RuntimeError("No se pudo extraer el audio del video")

    y, sr = librosa.load(temp_audio, sr=16000)
    duration = librosa.get_duration(y=y, sr=sr)

    rms = librosa.feature.rms(y=y)[0]
    rms_times = librosa.frames_to_time(range(len(rms)), sr=sr)

    # === Modelo ===
    repo_id = "MERaLiON/MERaLiON-SER-v1"
    processor = AutoProcessor.from_pretrained(repo_id)
    model = AutoModelForAudioClassification.from_pretrained(
        repo_id, trust_remote_code=True
    )
    model.eval()

    emo_map = ["Neutral","Happy","Sad","Angry","Fearful","Disgusted","Surprised"]
    conteo = {e: 0 for e in emo_map}

    window_size = 1.0
    hop = int(sr * window_size / 2)

    pred_emotions = []
    pred_times = []

    start = 0
    while start < len(y):
        segment = y[start:start + int(sr * window_size)]
        if len(segment) < int(sr * window_size):
            segment = np.pad(segment, (0, int(sr*window_size)-len(segment)))

        inputs = processor([segment.tolist()], sampling_rate=sr, return_tensors="pt")
        with torch.inference_mode():
            outputs = model(**inputs)

        logits = outputs["logits"]
        pred = torch.argmax(logits, dim=-1).item()

        emo = emo_map[pred]

        conteo[emo] += 1
        pred_emotions.append(emo)
        pred_times.append(start / sr)

        start += hop

    total = sum(conteo.values())
    distribucion = {
        k.lower(): round((v / total) * 100, 2)
        for k, v in conteo.items()
    }

    emocion_predominante = max(distribucion, key=distribucion.get)

    return {
        "emocion_audio_predominante": emocion_predominante,
        "distribucion_audio": distribucion,
        "total_segmentos": total,
    }
