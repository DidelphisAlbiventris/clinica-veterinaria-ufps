import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import RutaProtegida from "./components/RutaProtegida";
import Lista from "./pages/Lista";
import Detalle from "./pages/Detalle";
import Formulario from "./pages/Formulario";
import Historial from "./pages/Historial";
import NuevaMascota from "./pages/NuevaMascota";
import NuevoPropietario from "./pages/NuevoPropietario";
import Login from "./pages/Login";
import NoEncontrada from "./pages/NoEncontrada";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<RutaProtegida><Lista /></RutaProtegida>} />
        {/* "nueva" va antes que ":id" */}
        <Route path="citas/nueva" element={<RutaProtegida><Formulario /></RutaProtegida>} />
        <Route path="citas/:id" element={<RutaProtegida><Detalle /></RutaProtegida>} />
        <Route path="citas/:id/editar" element={<RutaProtegida><Formulario /></RutaProtegida>} />
        <Route path="mascotas/:id/historial" element={<RutaProtegida><Historial /></RutaProtegida>} />
        <Route path="mascotas/nueva" element={<RutaProtegida><NuevaMascota /></RutaProtegida>} />
        <Route path="propietarios/nuevo" element={<RutaProtegida><NuevoPropietario /></RutaProtegida>} />
        <Route path="login" element={<Login />} />
        <Route path="*" element={<NoEncontrada />} />
      </Route>
    </Routes>
  );
}
