import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useApi } from "../hooks/useApi";
import { formatoCOP, formatoFecha, textoEstado } from "../utils";
import Estado from "../components/Estado";
import BotonesCita from "../components/BotonesCita";

// Req. 2: ruta con parámetro, abre directo por enlace y muestra quién la creó
export default function Detalle() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: c, loading, error, lento, recargar } = useApi(`/api/citas/${id}/`);
  const [msg, setMsg] = useState("");

  const hecho = (tipo) => (tipo === "borrada" ? navigate("/") : recargar());

  return (
    <Estado loading={loading} error={error} lento={lento} onReintentar={recargar}>
      {c && (
        <article>
          <Link to="/" className="boton boton-suave">‹ Volver a las citas</Link>
          <h1>Cita de {c.mascota_nombre ?? "mascota no disponible"}</h1>
          <dl>
            <div><dt>Mascota</dt><dd>{c.mascota == null ? "—" : <Link to={`/mascotas/${c.mascota}/historial`} className="chip" title={`Ver historial de ${c.mascota_nombre}`}><span aria-hidden="true">🐾</span><span className="chip-texto">{c.mascota_nombre ?? "—"}</span></Link>}</dd></div>
            <div><dt>Fecha y hora</dt><dd>{formatoFecha(c.fecha_hora)}</dd></div>
            <div><dt>Motivo</dt><dd>{c.motivo}</dd></div>
            <div><dt>Estado</dt><dd><span className={`insignia insignia-${c.estado}`}>{textoEstado(c.estado)}</span></dd></div>
            <div><dt>Costo</dt><dd>{formatoCOP(c.costo)}</dd></div>
            <div><dt>Creada por</dt><dd>{c.creador_nombre}</dd></div>
          </dl>
          <div className="acciones">
            {c.mascota != null && <Link to={`/mascotas/${c.mascota}/historial`} className="boton">Ver historial</Link>}
            <BotonesCita cita={c} onHecho={hecho} onError={setMsg} />
          </div>
          {msg && <p role="alert" className="aviso-error">{msg}</p>}
        </article>
      )}
    </Estado>
  );
}
