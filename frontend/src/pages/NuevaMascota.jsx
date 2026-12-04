import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ESPECIES } from "../config";
import { useMios } from "../hooks/useMios";
import { mensajeError } from "../utils";
import FormGenerico from "../components/FormGenerico";

export default function NuevaMascota() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const propietarios = useMios("/api/propietarios/"); // solo los creados por esta cuenta

  const opciones = (propietarios.lista ?? []).map((p) => ({ valor: p.id, texto: p.nombre }));
  const ayuda = (
    <>
      {propietarios.error && (
        <>
          <span role="alert" className="mensaje-campo">{mensajeError(propietarios.error)} </span>
          <button type="button" onClick={propietarios.recargar}>Reintentar</button>{" "}
        </>
      )}
      {propietarios.lista?.length === 0 && <span>Aún no tienes propietarios registrados. </span>}
      <Link to="/propietarios/nuevo" className="boton boton-chico">+ Registrar un propietario nuevo</Link>
    </>
  );

  const campos = [
    { nombre: "nombre", etiqueta: "Nombre", tipo: "text" },
    { nombre: "especie", etiqueta: "Especie", tipo: "select", opciones: ESPECIES },
    { nombre: "raza", etiqueta: "Raza (opcional)", tipo: "text", opcional: true },
    { nombre: "fecha_nacimiento", etiqueta: "Fecha de nacimiento", tipo: "date" },
    {
      nombre: "propietario",
      etiqueta: "Propietario",
      tipo: "relacion",
      opciones: opciones,
      placeholder: propietarios.cargando ? "Cargando propietarios..." : "Selecciona un propietario",
      ayuda,
    },
  ];

  return (
    <FormGenerico
      titulo="Nueva mascota"
      endpoint="/api/mascotas/"
      campos={campos}
      inicial={{ propietario: params.get("propietario") ?? "" }}
      alExito={(m) => navigate(`/citas/nueva?mascota=${m.id}`)}
    />
  );
}
