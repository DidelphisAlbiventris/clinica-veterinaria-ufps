import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, ApiError } from "../api/client";
import { useApi } from "../hooks/useApi";
import { useLista } from "../hooks/useLista";
import { useAuth } from "../context/AuthContext";
import { aInputFecha, deInputFecha, esMio, mensajeError } from "../utils";
import Estado from "../components/Estado";

const CAMPOS = ["mascota", "fecha_hora", "motivo", "costo"];

// Req. 7: crear y editar citas; cada mensaje 400 aparece junto a su campo
export default function Formulario() {
  const { id } = useParams(); // con id = editar
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { yo, yoCargando } = useAuth();
  const [form, setForm] = useState({ mascota: params.get("mascota") ?? "", fecha_hora: "", motivo: "", costo: "" });
  const [errores, setErrores] = useState({});
  const [general, setGeneral] = useState("");
  const [enviando, setEnviando] = useState(false);

  const { data: cita, loading, error, lento, recargar } = useApi(`/api/citas/${id}/`, { activo: !!id });
  const mascotas = useLista("/api/mascotas/"); // todas las páginas, para el select

  // Al editar, rellena el formulario con la cita
  useEffect(() => {
    if (!cita) return;
    setForm({
      mascota: String(cita.mascota ?? ""),
      fecha_hora: aInputFecha(cita.fecha_hora),
      motivo: cita.motivo ?? "",
      costo: cita.costo ?? "",
    });
  }, [cita]);

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    setErrores({}); setGeneral(""); setEnviando(true);
    // Solo campos editables: nunca estado ni creado_por (son de solo lectura)
    const cuerpo = {
      mascota: form.mascota === "" ? null : Number(form.mascota),
      fecha_hora: deInputFecha(form.fecha_hora),
      motivo: form.motivo,
    };
    if (form.costo !== "") cuerpo.costo = form.costo; // decimal como texto
    try {
      const guardada = await api(id ? `/api/citas/${id}/` : "/api/citas/", {
        method: id ? "PUT" : "POST",
        body: cuerpo,
        auth: true,
      });
      navigate(`/citas/${guardada?.id ?? id}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 400 && err.body && typeof err.body === "object") setErrores(err.body);
      else setGeneral(mensajeError(err));
    } finally {
      setEnviando(false);
    }
  }

  const errorDe = (n) => (errores[n] ? [].concat(errores[n]).join(" ") : "");
  // Errores que no son de un campo (non_field_errors, detail...)
  const sueltos = Object.entries(errores)
    .filter(([k]) => !CAMPOS.includes(k))
    .map(([k, v]) => (["non_field_errors", "detail"].includes(k) ? "" : `${k}: `) + [].concat(v).join(" "));

  const campo = (nombre, etiqueta, input, ayuda) => (
    <div className={`campo${errorDe(nombre) ? " con-error" : ""}`}>
      <label>{etiqueta}{input}</label>
      {errorDe(nombre) && <small role="alert" className="mensaje-campo">{errorDe(nombre)}</small>}
      {ayuda && <small className="ayuda">{ayuda}</small>}
    </div>
  );
  const props = (n) => ({ name: n, value: form[n], onChange, "aria-invalid": !!errorDe(n) });

  const bloqueado = id && cita && yo && !esMio(cita, yo);

  const ayudaMascota = (
    <>
      {mascotas.error && (
        <>
          <span role="alert" className="mensaje-campo">{mensajeError(mascotas.error)} </span>
          <button type="button" onClick={mascotas.recargar}>Reintentar</button>{" "}
        </>
      )}
      {mascotas.lista?.length === 0 && <span>Aún no hay mascotas registradas. </span>}
      <Link to="/mascotas/nueva">Registrar una mascota nueva</Link>
    </>
  );

  return (
    <Estado loading={!!id && (loading || yoCargando)} error={error} lento={lento} onReintentar={recargar}>
      {bloqueado ? (
        <div className="estado error" role="alert">
          <p>Esta cita no es tuya: solo su creador puede editarla.</p>
          <Link to={`/citas/${id}`}>Volver al detalle</Link>
        </div>
      ) : (
        <form onSubmit={enviar} noValidate>
          <h1>{id ? "Editar cita" : "Nueva cita"}</h1>

          {campo("mascota", "Mascota",
            <select {...props("mascota")}>
              <option value="">{mascotas.cargando ? "Cargando mascotas..." : "Selecciona una mascota"}</option>
              {(mascotas.lista ?? []).map((m) => (
                <option key={m.id} value={m.id}>{m.nombre} ({m.propietario_nombre})</option>
              ))}
            </select>,
            ayudaMascota
          )}
          {campo("fecha_hora", "Fecha y hora (hora de Bogotá)", <input type="datetime-local" {...props("fecha_hora")} />)}
          {campo("motivo", "Motivo", <input type="text" maxLength={500} {...props("motivo")} />)}
          {campo("costo", "Costo (COP)", <input type="text" inputMode="decimal" placeholder="45000.00" {...props("costo")} />)}

          {sueltos.map((m, i) => <p key={i} role="alert" className="aviso-error">{m}</p>)}
          {general && <p role="alert" className="aviso-error">{general}</p>}

          <div className="acciones">
            <button type="submit" disabled={enviando}>{enviando ? "Guardando..." : "Guardar"}</button>
            <button type="button" onClick={() => navigate(-1)}>Cancelar</button>
          </div>
        </form>
      )}
    </Estado>
  );
}
