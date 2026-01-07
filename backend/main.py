import shutil
import cv2
import torch
import insightface
import os
import base64
import time
import json
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from insightface.app import FaceAnalysis
from transformers import AutoImageProcessor, AutoModelForImageClassification
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
import matplotlib.pyplot as plt
from services.audio_emotion import analizar_emocion_audio





app = FastAPI()

# ==========================================
# CORS (permite conexión con tu frontend React)
# ==========================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# MODELOS: Detección facial + Emociones
# ==========================================
print(">>> Cargando detector de rostros (InsightFace)...")
app_insight = FaceAnalysis(allowed_modules=['detection'])
app_insight.prepare(ctx_id=0, det_size=(640, 640))
print("✅ Detector de rostros listo.")

print(">>> Cargando modelo de emociones (ViT-Face-Expression)...")
processor = AutoImageProcessor.from_pretrained("trpakov/vit-face-expression")
model = AutoModelForImageClassification.from_pretrained("trpakov/vit-face-expression")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
model.eval()
print(f"✅ Modelo ViT-Face-Expression cargado en {device}.")

# ==========================================
# ENDPOINT PRINCIPAL
# ==========================================
@app.post("/analizar")
async def analizar_video(file: UploadFile = File(...)):
    print("\n============================")
    print(f">>> Archivo recibido: {file.filename}")
    print("============================")

    # Guardar el archivo temporalmente
    temp_path = f"temp_{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    print(f">>> Archivo guardado temporalmente en {temp_path}")

    cap = cv2.VideoCapture(temp_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    output_video_path = f"procesado_{file.filename}.mp4"
    out = cv2.VideoWriter(output_video_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (w, h))

    frame_count = 0
    emotion_stats = {}
    frames_per_emotion = {}  # Guardar frames donde aparece cada emoción

    print(">>> Iniciando análisis completo del video...\n")
    
    frame_skip = 1  # analizar 1 de cada N frames
    frame_count = 0
    
    start_time = time.time()  # ⏱️ INICIO DEL TIEMPO
    analysis_id = str(int(time.time()))
    status_file = f"estado_{analysis_id}.json"
    estado = {
    "archivo": file.filename,
    "frames_procesados": 0,
    "total_frames": total_frames,
    "emotion_stats": {},
    "inicio": start_time,
    "finalizado": False,
    "completo": False
    }

    with open(status_file, "w") as f:
        json.dump(estado, f, indent=2)

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1

            # 🔍 SOLO ANALIZA 1 DE CADA 3
            if frame_count % frame_skip == 0:
                print(f">>> Analizando frame {frame_count}/{total_frames}")

                faces = app_insight.get(frame)

                for i, face in enumerate(faces):
                    x1, y1, x2, y2 = map(int, face.bbox)
                    crop = frame[y1:y2, x1:x2]
                    if crop.size == 0:
                        continue

                    img = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                    inputs = processor(images=img, return_tensors="pt").to(device)

                    with torch.no_grad():
                        outputs = model(**inputs)
                        probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
                        emotion_id = probs.argmax().item()
                        emotion_label = model.config.id2label[emotion_id]

                    # Contabilizar
                    emotion_stats[emotion_label] = emotion_stats.get(emotion_label, 0) + 1

                    if emotion_label not in frames_per_emotion:
                        frames_per_emotion[emotion_label] = frame.copy()

                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(
                        frame,
                        f"{emotion_label} ({probs[0][emotion_id]*100:.1f}%)",
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2
                    )

            # 🎥 SIEMPRE SE ESCRIBE EL FRAME
            out.write(frame)
            # 💾 GUARDAR PROGRESO CADA 300 FRAMES
            if frame_count % 300 == 0:
                estado["frames_procesados"] = frame_count
                estado["emotion_stats"] = emotion_stats
                with open(status_file, "w") as f:
                    json.dump(estado, f, indent=2)
    except Exception as e:
        print("❌ ERROR DURANTE PROCESAMIENTO:", str(e))
    finally:
        cap.release()
        out.release()
        resultado_audio = analizar_emocion_audio(temp_path)
    
    if os.path.exists(temp_path):
        os.remove(temp_path)

    end_time = time.time()  # ⏱️ FIN DEL TIEMPO
    processing_time = end_time - start_time


    print("\n>>> Análisis de video completado.")
    print(f">>> Frames procesados: {frame_count}")
    print(f">>> ⏱️ Tiempo total de procesamiento: {processing_time:.2f} segundos")


    total_faces = sum(emotion_stats.values())
    if total_faces == 0:
        print(">>> ❌ No se detectaron rostros en el video.")
        return {"mensaje": "No se detectaron rostros."}

    # =====================================
    # Segunda emoción más frecuente (evitar neutral)
    # =====================================
    sorted_emotions = sorted(emotion_stats.items(), key=lambda x: x[1], reverse=True)
    top_emotion = None
    for emo, count in sorted_emotions:
        if emo != 'neutral' and count > 0:
            top_emotion = emo
            porcentaje = (count / total_faces) * 100
            break
    if top_emotion is None:
        top_emotion = 'neutral'
        porcentaje = (emotion_stats['neutral'] / total_faces) * 100

    distribucion_porcentual = {
        e: round((count / total_faces) * 100, 2) for e, count in emotion_stats.items()
    }

    print(f"\n>>> Emoción seleccionada: {top_emotion.upper()} ({porcentaje:.2f}%)")
    print(">>> Distribución de emociones:", distribucion_porcentual)

    # =====================================
    # Imagen representativa de esa emoción
    # =====================================
    selected_frame = frames_per_emotion.get(top_emotion, None)
    image_base64 = None
    if selected_frame is not None:
        cv2.putText(selected_frame,
                    f"{top_emotion.upper()} ({porcentaje:.1f}%)",
                    (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

        output_image_path = f"resultado_{top_emotion}.jpg"
        cv2.imwrite(output_image_path, selected_frame)
        print(f"\n>>> Imagen representativa guardada: {output_image_path}")

        with open(output_image_path, "rb") as img_file:
            image_base64 = base64.b64encode(img_file.read()).decode("utf-8")

        print(">>> Imagen convertida a base64 y lista para enviar.")
    else:
        print(">>> ⚠️ No se encontró frame claro de la emoción seleccionada.")

    # =====================================
    # Respuesta final
    # =====================================
    estado["finalizado"] = True
    estado["completo"] = True
    estado["frames_procesados"] = frame_count
    estado["emotion_stats"] = emotion_stats

    with open(status_file, "w") as f:
        json.dump(estado, f, indent=2)

    grafica_path = generar_grafica(distribucion_porcentual, file.filename)

    pdf_path = generar_pdf(
        nombre_video=file.filename,
        tiempo_procesamiento=processing_time,
        frames_procesados=frame_count,
        rostros_detectados=total_faces,
        emocion_predominante=top_emotion,
        porcentaje=f"{porcentaje:.2f}%",
        distribucion=distribucion_porcentual,
        imagen_path=output_image_path if image_base64 else None,
        grafica_path=grafica_path,
        estado="COMPLETO" if estado["completo"] else "INCOMPLETO"
    )

   

    print(">>> Resultado análisis de audio:", resultado_audio)
    
    print(f">>> 📄 PDF generado: {pdf_path}")
    return {
        "mensaje": "Análisis completado",
        "estado": "completo" if estado["completo"] else "incompleto",

        # ===== VIDEO =====
        "frames_procesados": frame_count,
        "total_frames": total_frames,
        "rostros_detectados": total_faces,
        "emocion_predominante": top_emotion,
        "porcentaje": f"{porcentaje:.2f}%",
        "distribucion": distribucion_porcentual,
        "imagen_emocion": image_base64,
        "video_procesado": output_video_path,

        # ===== AUDIO =====
        "emocion_audio": resultado_audio["emocion_audio_predominante"],
        "total_eventos_audio": resultado_audio["total_segmentos"],

        "distribucion_audio": resultado_audio["distribucion_audio"],
        "imagen_audio": resultado_audio.get("imagen_audio"),

        # ===== PDF =====
        "pdf": os.path.basename(pdf_path),
        "estado_file": status_file
    }

    


    
@app.get("/pdf/{nombre_pdf}")
def obtener_pdf(nombre_pdf: str):
    pdf_path = os.path.join("reports", nombre_pdf)

    if not os.path.exists(pdf_path):
        return {"error": "PDF no encontrado"}

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=nombre_pdf
    )
    
    
def generar_pdf(
    nombre_video,
    tiempo_procesamiento,
    frames_procesados,
    rostros_detectados,
    emocion_predominante,
    porcentaje,
    distribucion,
    imagen_path,
    grafica_path,
    estado
):
    safe_name = os.path.basename(nombre_video)
    pdf_path = f"reports/reporte_{safe_name}.pdf"

    c = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4
    

    y = height - 2 * cm

    # TÍTULO
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2 * cm, y, f"Estado del análisis: {estado}")
    y -= 1 * cm


    # DATOS GENERALES
    c.setFont("Helvetica", 11)
    c.drawString(2 * cm, y, f"Archivo analizado: {nombre_video}")
    y -= 0.8 * cm
    c.drawString(2 * cm, y, f"Tiempo de procesamiento: {tiempo_procesamiento:.2f} segundos")
    y -= 0.8 * cm
    c.drawString(2 * cm, y, f"Frames procesados: {frames_procesados}")
    y -= 0.8 * cm
    c.drawString(2 * cm, y, f"Rostros detectados: {rostros_detectados}")
    y -= 1.2 * cm

    # RESULTADO PRINCIPAL
    c.setFont("Helvetica-Bold", 13)
    c.drawString(2 * cm, y, "Resultado principal:")
    y -= 1 * cm

    c.setFont("Helvetica", 11)
    c.drawString(
        2 * cm,
        y,
        f"Emoción predominante: {emocion_predominante.upper()} ({porcentaje})"
    )
    y -= 1.2 * cm

    # DISTRIBUCIÓN
    c.setFont("Helvetica-Bold", 13)
    c.drawString(2 * cm, y, "Distribución de emociones:")
    y -= 1 * cm

    c.setFont("Helvetica", 11)
    for emo, val in distribucion.items():
        c.drawString(2.5 * cm, y, f"- {emo}: {val}%")
        y -= 0.7 * cm

    
    
    # GRÁFICA
    if grafica_path and os.path.exists(grafica_path):
        y -= 0.8 * cm
        c.setFont("Helvetica-Bold", 13)
        c.drawString(2 * cm, y, "Gráfica de distribución:")
        y -= 1 * cm

        img = ImageReader(grafica_path)
        c.drawImage(img, 2 * cm, y - 8 * cm, width=12 * cm, height=8 * cm)
        y -= 9 * cm

    y = nueva_pagina_si_no_cabe(c, y, 10 * cm)
    # IMAGEN
    if imagen_path and os.path.exists(imagen_path):
        y -= 0.8 * cm
        c.setFont("Helvetica-Bold", 13)
        c.drawString(2 * cm, y, "Imagen representativa:")
        y -= 1 * cm

        img = ImageReader(imagen_path)
        c.drawImage(img, 2 * cm, y - 7 * cm, width=10 * cm, height=7 * cm)
        y -= 8 * cm

    # NOTA ÉTICA
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(
        2 * cm,
        y,
        "Nota: Este resultado NO constituye un diagnóstico clínico. "
        "El sistema funciona como apoyo automatizado para análisis emocional."
    )

    c.showPage()
    c.save()

    return pdf_path

def generar_grafica(distribucion, nombre_video):
    emociones = list(distribucion.keys())
    valores = list(distribucion.values())

    colores = {
        "happy": "#FFD700",
        "sad": "#1E90FF",
        "angry": "#FF4500",
        "fear": "#800080",
        "surprise": "#FFA500",
        "disgust": "#2E8B57",
        "neutral": "#A9A9A9"
    }

    bar_colors = [colores.get(e, "#999999") for e in emociones]

    plt.figure(figsize=(6, 4))
    plt.bar(emociones, valores, color=bar_colors)
    plt.ylabel("Porcentaje (%)")
    plt.xlabel("Emoción")
    plt.title("Distribución de emociones")
    plt.ylim(0, 100)

    grafica_path = f"grafica_{nombre_video}.png"
    plt.tight_layout()
    plt.savefig(grafica_path)
    plt.close()

    return grafica_path

def nueva_pagina_si_no_cabe(c, y, espacio_necesario):
    if y - espacio_necesario < 2 * cm:
        c.showPage()
        return A4[1] - 2 * cm
    return y
