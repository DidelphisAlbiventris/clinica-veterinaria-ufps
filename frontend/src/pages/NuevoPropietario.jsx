import { useNavigate } from "react-router-dom";
import FormGenerico from "../components/FormGenerico";

const CAMPOS = [
  { nombre: "nombre", etiqueta: "Nombre", tipo: "text" },
  { nombre: "documento", etiqueta: "Documento", tipo: "text" },
  { nombre: "telefono", etiqueta: "Teléfono", tipo: "text" },
  { nombre: "correo", etiqueta: "Correo (opcional)", tipo: "text", opcional: true },
];

export default function NuevoPropietario() {
  const navigate = useNavigate();
  return (
    <FormGenerico
      titulo="Nuevo propietario"
      endpoint="/api/propietarios/"
      campos={CAMPOS}
      alExito={(p) => navigate(`/mascotas/nueva?propietario=${p.id}`)}
    />
  );
}
