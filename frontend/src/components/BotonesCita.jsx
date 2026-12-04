import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { borrarCita, cancelarCita } from "../api/citas";
import { mensajeError } from "../utils";

// Req. 8: editar, borrar y cancelar (POST) solo en las citas que creaste.
// Si aun así la API responde 401/403, se muestra un mensaje claro y la página sigue.
export default function BotonesCita({ cita, acciones = ["editar", "borrar", "cancelar"], onHecho, onError, compacto = false, etiquetaCancelar = "Cancelar cita" }) {
  const { user } = useAuth();
  const [ocupado, setOcupado] = useState("");

  if (!user) return null;

  const tam = compacto ? " boton-chico" : "";

  async function ejecutar(nombre, fn, pregunta, resultado) {
    if (!confirm(pregunta)) return;
    setOcupado(nombre);
    onError?.("");
    try {
      await fn(cita.id);
      onHecho?.(resultado);
    } catch (e) {
      onError?.(mensajeError(e));
    } finally {
      setOcupado("");
    }
  }

  return (
    <>
      {acciones.includes("editar") && <Link to={`/citas/${cita.id}/editar`} className={`boton${tam}`}>Editar</Link>}
      {acciones.includes("borrar") && (
        <button className={`boton-peligro${tam}`} disabled={!!ocupado} onClick={() => ejecutar("borrar", borrarCita, "¿Borrar esta cita?", "borrada")}>
          {ocupado === "borrar" ? "Borrando..." : "Borrar"}
        </button>
      )}
      {acciones.includes("cancelar") && cita.estado === "programada" && (
        <button className={`boton-peligro${tam}`} disabled={!!ocupado} onClick={() => ejecutar("cancelar", cancelarCita, "¿Cancelar esta cita?", "cancelada")}>
          {ocupado === "cancelar" ? "Cancelando..." : etiquetaCancelar}
        </button>
      )}
    </>
  );
}
