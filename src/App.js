import { BrowserRouter, Routes, Route } from "react-router-dom";
import Analizador from "./Analizador";
import Resultado from "./Resultado";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Analizador />} />
        <Route path="/resultado" element={<Resultado />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;