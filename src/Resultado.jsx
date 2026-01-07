import { useLocation, useNavigate } from "react-router-dom";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";

import { Bar } from "react-chartjs-2";

import "./Resultado.css";

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

// ================== AUDIO (SIMULADO) ==================



function Resultado() {
  const location = useLocation();
  const navigate = useNavigate();
  const { resultado } = location.state || {};
  const BACKEND_URL = "http://localhost:8001";


  const EMOTION_COLORS = {
    happy: "#FFD700",     // amarillo
    sad: "#1E90FF",       // azul
    angry: "#FF4500",     // rojo
    fear: "#800080",      // morado
    surprise: "#FFA500",  // naranja
    disgust: "#2E8B57",   // verde oscuro
    neutral: "#A9A9A9"    // gris
  };

  const emociones = Object.keys(resultado.distribucion);
  const valores = Object.values(resultado.distribucion);

  // 👉 colores dinámicos por emoción
  const colores = emociones.map(
    (emo) => EMOTION_COLORS[emo] || "#CCCCCC"
  );

  const data = {
    labels: emociones,
    datasets: [
      {
        label: "Porcentaje de emociones (%)",
        data: valores,
        backgroundColor: colores,      // ✅ AQUÍ
        borderColor: colores,          // opcional
        borderWidth: 1,
      },
    ],
  };

  const colorPrincipal =
  EMOTION_COLORS[resultado.emocion_predominante] || "#000";


  if (!resultado) {
    return (
      <div className="resultado-container">
        <div className="resultado-card">
          <h2>No hay resultados para mostrar</h2>
          <button className="btn-volver" onClick={() => navigate("/")}>
            Volver a cargar archivo
          </button>
        </div>
      </div>
    );
  }

 
const options = {
  responsive: true,
  plugins: {
    legend: {
      display: false,
    },
    title: {
      display: true,
      text: "Distribución de emociones detectadas",
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      max: 100,
      title: {
        display: true,
        text: "Porcentaje (%)",
      },
    },
  },
};

const audioLabels = Object.keys(resultado.distribucion_audio || {});
const audioValues = Object.values(resultado.distribucion_audio || {});


const audioColors = audioLabels.map(
  (emo) => EMOTION_COLORS[emo.toLowerCase()] || "#CCCCCC"
);

const audioData = {
  labels: audioLabels,
  datasets: [
    {
      label: "Eventos detectados",
      data: audioValues,
      backgroundColor: audioColors,
      borderWidth: 1,
    },
  ],
};


  return (
    <div className="resultado-container">
      <header></header>
      <div className="resultado-card">
        <img src="/amana-logo.png" alt="Logo" className="logo" />

        <h2 className="titulo">RESULTADO DEL ANÁLISIS</h2>

        <div className="doble-hoja">

  {/* ================= VIDEO ================= */}
  <div className="hoja">
    <h3>🎥 Análisis de Video</h3>

    <p>
      <strong>Emoción predominante:</strong>{" "}
      <span style={{ color: colorPrincipal, fontWeight: "bold" }}>
        {resultado.emocion_predominante}
      </span>
    </p>

    <p>
      <strong>Porcentaje:</strong>{" "}
      <span style={{ color: colorPrincipal, fontWeight: "bold" }}>
        {resultado.porcentaje}
      </span>
    </p>

    <div className="grafica-box">
      <Bar data={data} options={options} />
    </div>

    {resultado.imagen_emocion && (
      <div className="imagen-box">
        <h4>Frame representativo:</h4>
        <img
          src={`data:image/jpeg;base64,${resultado.imagen_emocion}`}
          alt="frame"
          className="imagen-emocion"
        />
      </div>
    )}
  </div>

  {/* ================= AUDIO ================= */}
<div className="hoja">
  <h3>🎧 Análisis de Audio</h3>

  <p>
    <strong>Emoción predominante:</strong>{" "}
    <span style={{ color: "#A9A9A9", fontWeight: "bold" }}>
      {resultado.emocion_audio}
    </span>
  </p>

  <p>
    <strong>Eventos analizados:</strong>{" "}
    {resultado.total_eventos_audio}
  </p>

  <div className="grafica-box">
    <Bar data={audioData} options={options} />
  </div>

  {resultado.imagen_audio && (
    <div className="imagen-box">
      <h4>Segmento representativo:</h4>
      <img
        src={`data:image/jpeg;base64,${resultado.imagen_audio}`}
        alt="audio-frame"
        className="imagen-emocion"
      />
    </div>
  )}
</div>


</div>

        <div></div>
        {resultado.pdf && (
          <div className="pdf-buttons">
            <div>
            <a
              href={`${BACKEND_URL}/pdf/${resultado.pdf}`}
              download
              className="btn-volver"
            >
              ⬇ Descargar PDF
            </a>
            </div>
          </div>
        )}


        <button className="btn-volver" onClick={() => navigate("/")}>
          ⬅ Regresar
        </button>
      </div>
    </div>
  );
}

export default Resultado;
