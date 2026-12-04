import { useNavigate } from "react-router-dom";
import FormGenerico from "../components/FormGenerico";

const CAMPOS = [
  { nombre: "nombre", etiqueta: "Nombre", tipo: "text" },
  { nombre: "documento", etiqueta: "Documento", tipo: "text" },
  { nombre: "telefono", etiqueta: "Teléfono", tipo: "tel", maxLength: 20,
    validar: (valor) => /^\+?[0-9]+$/.exec(valor)?.[0] === valor ? "" : "Ingrese un número telefónico válido. Solo se permiten dígitos y un signo + opcional al inicio" },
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
