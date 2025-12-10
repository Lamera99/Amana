import { useLocation, useNavigate } from "react-router-dom";
import "./Resultado.css";

function Resultado() {
  const location = useLocation();
  const navigate = useNavigate();
  const { resultado } = location.state || {};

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

  return (
    <div className="resultado-container">
      <header></header>
      <div className="resultado-card">
        <img src="/amana-logo.png" alt="Logo" className="logo" />

        <h2 className="titulo">RESULTADO DEL ANÁLISIS</h2>

        <p>
          <strong>Emoción predominante:</strong> {resultado.emocion_predominante}
        </p>
        <p>
          <strong>Porcentaje:</strong> {resultado.porcentaje}
        </p>

        <h4>Distribución de emociones:</h4>
        <pre className="json-box">
          {JSON.stringify(resultado.distribucion, null, 2)}
        </pre>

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

        <button className="btn-volver" onClick={() => navigate("/")}>
          ⬅ Regresar
        </button>
      </div>
    </div>
  );
}

export default Resultado;
